#!/usr/bin/env python3
"""Post-processing for the P1.2 training pass (stdlib only). Reads the frozen prediction file and
writes direction hit rates, equal-origin / equal-target weighting, seasonal-reference age strata and
a compact markdown scorecard. Does not change any prediction or the verdict.

Usage: python3 -I summarise_training.py <predictions.csv> <tag>
"""
import csv
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "outputs")


def fl(x):
    return None if x in (None, "") else float(x)


def qidx(label):
    y, qn = label.strip().split()
    return int(y) * 4 + int(qn[1]) - 1


def load(path):
    return list(csv.DictReader(open(path, newline="")))


def mae(rows, key):
    e = [abs(fl(r[key]) - fl(r["R_actual_mn"])) / 1000.0 for r in rows if fl(r[key]) is not None]
    return (sum(e) / len(e)) if e else None


def dir_hits(rows, key, up_down=False):
    n = hit = 0
    for r in rows:
        act = fl(r["dir_actual"])
        if act in (None, 0):
            continue
        if up_down:
            f = 1 if r["dir_majority"] == "up" else -1
        else:
            f = fl(r[key])
            if f is None:
                continue
        n += 1
        hit += int(f == act)
    return n, hit


def main():
    pred_path, tag = sys.argv[1], sys.argv[2]
    rows = load(pred_path)
    h1 = [r for r in rows if r["in_H1"] == "1"]
    allr = [r for r in rows if r["in_ALL"] == "1"]
    path = [r for r in rows if r["in_PATH"] == "1"]

    # 1. Directions (sign of quarter-on-quarter move relative to the origin observation)
    dl = []
    for name, sample in [("H1", h1), ("ALL", allr), ("PATH", path)]:
        for label, key, ud in [("A_engine", "dir_A", False), ("seasonal_sign", "dir_SN", False),
                               ("majority_sign", None, True)]:
            n, hit = dir_hits(sample, key, up_down=ud)
            quarters = len(set(r["target"] for r in sample if (fl(r["dir_actual"]) or 0) != 0))
            dl.append(dict(sample=name, rule=label, n_nonzero_actual=n, hits=hit,
                           hit_rate=(hit / n) if n else None, distinct_target_quarters=quarters))
    with open(os.path.join(OUT, "directions_%s.csv" % tag), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dl[0].keys()))
        w.writeheader()
        for r in dl:
            w.writerow({k: ("" if v is None else (round(v, 4) if isinstance(v, float) else v)) for k, v in r.items()})

    # 2. Equal-origin and equal-target weighting on the ALL sample (same cells for all four benchmarks)
    models = {"A": "pred_A", "B": "pred_B", "C": "pred_C", "RL_same": "pred_RL_same",
              "SN": "pred_SN", "CTRL": "pred_CTRL", "RL_roll": "pred_RL_roll"}
    ew = []
    for m, key in models.items():
        cells = [r for r in allr if fl(r[key]) is not None]
        if not cells:
            continue
        by_o, by_t = {}, {}
        for r in cells:
            e = abs(fl(r[key]) - fl(r["R_actual_mn"])) / 1000.0
            by_o.setdefault(r["origin"], []).append(e)
            by_t.setdefault(r["target"], []).append(e)
        eo = statistics.mean(statistics.mean(v) for v in by_o.values())
        et = statistics.mean(statistics.mean(v) for v in by_t.values())
        ew.append(dict(model=m, cells=len(cells), origins=len(by_o), targets=len(by_t),
                       MAE_pooled=statistics.mean(abs(fl(r[key]) - fl(r["R_actual_mn"])) / 1000.0 for r in cells),
                       MAE_equal_origin=eo, MAE_equal_target=et))
    with open(os.path.join(OUT, "equal_weighting_%s.csv" % tag), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(ew[0].keys()))
        w.writeheader()
        for r in ew:
            w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})

    # 3. Seasonal reference age strata (descriptive): the seasonal benchmark may point years back
    strata = []
    for name, sample in [("H1", h1), ("ALL", allr)]:
        for lab, cond in [("ref_age_le_4q", lambda a: a <= 4), ("ref_age_5_to_8q", lambda a: 5 <= a <= 8),
                          ("ref_age_gt_8q", lambda a: a > 8)]:
            sub = []
            for r in sample:
                if not r["sn_source"]:
                    continue
                age = qidx(r["target"]) - qidx(r["sn_source"])
                if cond(age):
                    sub.append(r)
            if not sub:
                continue
            strata.append(dict(sample=name, stratum=lab, cells=len(sub),
                               MAE_A=mae(sub, "pred_A"), MAE_RL_same=mae(sub, "pred_RL_same"),
                               MAE_SN=mae(sub, "pred_SN"), MAE_CTRL=mae(sub, "pred_CTRL")))
    if strata:
        with open(os.path.join(OUT, "seasonal_reference_age_%s.csv" % tag), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(strata[0].keys()))
            w.writeheader()
            for r in strata:
                w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})

    # 4. Compact markdown scorecard
    def fmt(x, nd=4):
        return "—" if x is None else ("%.*f" % (nd, x))
    md = ["# P1.2 scorecard — %s" % tag, ""]
    md.append("MAE in USD bn per quarter. Forecast minus actual; bias positive = over-forecast. "
              "R² vs RL-same on the same cells. Source: %s." % os.path.basename(pred_path))
    md.append("")
    md.append("## H1 complete-case sample (primary)")
    md.append("")
    md.append("| model | n | target quarters | MAE | MAPE | bias | RMSE | R² vs RL-same |")
    md.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for m, key in models.items():
        cells = [r for r in h1 if fl(r[key]) is not None]
        if not cells:
            continue
        e = [(fl(r[key]) - fl(r["R_actual_mn"])) / 1000.0 for r in cells]
        mape = sum(abs(fl(r[key]) - fl(r["R_actual_mn"])) / abs(fl(r["R_actual_mn"])) for r in cells) / len(cells)
        rmse = (sum(x * x for x in e) / len(e)) ** 0.5
        base = [(fl(r["pred_RL_same"]) - fl(r["R_actual_mn"])) / 1000.0 for r in cells]
        sb = sum(x * x for x in base)
        r2 = 1 - sum(x * x for x in e) / sb if sb > 0 else None
        md.append("| %s | %d | %d | %s | %s | %s | %s | %s |" % (
            m, len(cells), len(set(r["target"] for r in cells)), fmt(sum(abs(x) for x in e) / len(e)),
            fmt(mape), fmt(sum(e) / len(e)), fmt(rmse), fmt(r2)))
    md.append("")
    md.append("## ALL cells, MAE by lead (cells where A, RL-same, SN and CTRL are available)")
    md.append("")
    md.append("| lead | n | A | B | C | RL-same | SN | CTRL | RL-roll (descriptive) |")
    md.append("|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for lead in ["1", "4", "9", "all"]:
        sub = allr if lead == "all" else [r for r in allr if r["lead"] == lead]
        if not sub:
            continue
        cols = [mae(sub, models[m]) for m in ["A", "B", "C", "RL_same", "SN", "CTRL", "RL_roll"]]
        md.append("| %s | %d | %s |" % (lead, len(sub), " | ".join(fmt(c) for c in cols)))
    md.append("")
    md.append("## Direction hit rates (sign of move versus origin observation; zero actual moves excluded)")
    md.append("")
    md.append("| sample | rule | nonzero | hits | hit rate |")
    md.append("|---|---|---:|---:|---:|")
    for r in dl:
        md.append("| %s | %s | %d | %d | %s |" % (r["sample"], r["rule"], r["n_nonzero_actual"], r["hits"],
                                                    fmt(r["hit_rate"], 3)))
    with open(os.path.join(OUT, "scorecard_%s.md" % tag), "w") as f:
        f.write("\n".join(md) + "\n")
    print("wrote summaries for", tag, "H1", len(h1), "ALL", len(allr), "PATH", len(path))


if __name__ == "__main__":
    main()
