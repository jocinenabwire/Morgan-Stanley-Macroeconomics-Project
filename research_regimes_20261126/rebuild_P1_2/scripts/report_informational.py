#!/usr/bin/env python3
"""Writes the labelled informational summary for the P1.2 informational pass (stdlib only).
Reads only informational/predictions_informational_primary.csv. Zero selection weight.
"""
import csv
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INFO = os.path.join(ROOT, "informational")
SRC = os.path.join(INFO, "predictions_informational_primary.csv")
DST = os.path.join(INFO, "INFORMATIONAL_2024Q3_2026Q3.md")

MODELS = [("A", "pred_A"), ("B", "pred_B"), ("C", "pred_C"), ("RL_same", "pred_RL_same"),
          ("SN", "pred_SN"), ("CTRL", "pred_CTRL"), ("RL_roll (descr.)", "pred_RL_roll")]


def fl(x):
    return None if x in (None, "") else float(x)


def stats(rows, key, base="pred_RL_same"):
    cells = [r for r in rows if fl(r[key]) is not None and fl(r[base]) is not None and fl(r["R_actual_mn"]) is not None]
    if not cells:
        return None
    e = [(fl(r[key]) - fl(r["R_actual_mn"])) / 1000.0 for r in cells]
    eb = [(fl(r[base]) - fl(r["R_actual_mn"])) / 1000.0 for r in cells]
    mae = sum(abs(x) for x in e) / len(e)
    mape = sum(abs(fl(r[key]) - fl(r["R_actual_mn"])) / abs(fl(r["R_actual_mn"])) for r in cells) / len(cells)
    bias = sum(e) / len(e)
    sse_b = sum(x * x for x in eb)
    r2 = 1 - sum(x * x for x in e) / sse_b if sse_b > 0 else None
    return dict(n=len(cells), mae=mae, mape=mape, bias=bias, r2=r2, quarters=len(set(r["target"] for r in cells)))


def fmt(x, nd=3):
    return "—" if x is None else ("%.*f" % (nd, x))


def main():
    rows = list(csv.DictReader(open(SRC, newline="")))
    h1 = [r for r in rows if r["in_H1"] == "1"]
    allr = [r for r in rows if r["in_ALL"] == "1"]
    L = []
    L.append("# Informational — previously used period")
    L.append("")
    L.append("**Zero selection weight.** Period: target quarters 2024 Q3–2026 Q3, origins 2024 Q2–2026 Q2, "
             "frozen script `scripts/wm_fee_engine.py` (hash in `sha256_freeze_before_training.txt`).")
    L.append("")
    L.append("**Exposure caveat.** The 2024 Q3–2026 Q3 fee values were displayed during an early header inspection, before "
             "the training decision (see `PREREGISTRATION.md` §0 and `RUN_LOG.md`). This is not a clean holdout. "
             "The frozen §9 rule is **not re-applied** here. The training decision in `decision.md` stands unchanged.")
    L.append("")
    L.append("Sufficiency is still checked for transparency: the H1 sample has %d target quarters, against the 12 required. "
             "The verdict file therefore reads INCONCLUSIVE for this reason alone." % len(set(r["target"] for r in h1)))
    L.append("")
    L.append("## h1 sample (informational, %d cells)" % len(h1))
    L.append("")
    L.append("| model | n | MAE (USD bn) | MAPE | bias | R² vs repeat-last |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for name, key in MODELS:
        s = stats(h1, key)
        if s:
            L.append("| %s | %d | %s | %s | %s | %s |" % (name, s["n"], fmt(s["mae"]), fmt(s["mape"], 4),
                                                       fmt(s["bias"]), fmt(s["r2"], 3)))
    L.append("")
    L.append("## All cells by lead (informational, %d cells)" % len(allr))
    L.append("")
    L.append("| lead | cells | A | B | C | RL_same | SN | CTRL | RL_roll (descr.) |")
    L.append("|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for lead in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "all"]:
        sub = allr if lead == "all" else [r for r in allr if r["lead"] == lead]
        if not sub:
            continue
        cells = [stats(sub, key) for _, key in MODELS]
        L.append("| %s | %d | %s |" % (lead, len(sub), " | ".join(fmt(c["mae"]) if c else "—" for c in cells)))
    L.append("")
    L.append("Columns are MAE in USD bn per quarter for each model on the same ALL cells, where that model is available. "
             "RL_roll is a descriptive later-information comparator.")
    L.append("")
    L.append("## Per-cell values (h1)")
    L.append("")
    L.append("| origin | target | actual R (mn) | A | RL_same | SN | CTRL | C |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for r in h1:
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["origin"], r["target"], fmt(fl(r["R_actual_mn"]), 1), fmt(fl(r["pred_A"]), 1),
            fmt(fl(r["pred_RL_same"]), 1), fmt(fl(r["pred_SN"]), 1), fmt(fl(r["pred_CTRL"]), 1),
            fmt(fl(r["pred_C"]), 1)))
    L.append("")
    with open(DST, "w") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", DST, "h1 cells", len(h1), "all cells", len(allr))


if __name__ == "__main__":
    main()
