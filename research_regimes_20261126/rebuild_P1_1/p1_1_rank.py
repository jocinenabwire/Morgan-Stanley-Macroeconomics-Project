#!/usr/bin/env python3
"""P1.1 ranking stage (training data only: targets through 2024Q2).

Implements PREREGISTRATION.md exactly. Writes predictions, scorecards, promotion
table and the frozen 2024Q2 fixed-path forecasts. It never opens the locked
2024Q3-2026Q3 test/informational files.

Run:  python3 p1_1_rank.py
"""
import hashlib
import itertools
import math
import os
import platform
import subprocess

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
TRAIN = os.path.join(REPO, "data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv")
DERIVED = os.path.join(REPO, "research_diagnosis_20261126", "derived", "ms_quarterly_lines_2009Q1_2026Q3.csv")
CELLS = os.path.join(REPO, "research_regimes_20261126", "model_2024Q2", "k_test", "cells_F_K_2017Q3_2024Q2.csv")

MODEL_VERSION = "P1.1-RR-v1.0"
SEED = 20261127
BOOT_B = 10000
N_TRAIN = 62          # 2009Q1 .. 2024Q2 (positions 0..61)
LAST_POS = N_TRAIN - 1
FCST_ORIGIN = 61      # 2024Q2 (fixed path, forecast-only)
LINES = ["II", "IE", "NIR", "NIE"]
TOL_BN = 1.5e-6       # training file in USD thousands, converted to bn

OUT = HERE


def qlabel(p):
    return f"{2009 + p // 4} Q{p % 4 + 1}"


def qpos(label):
    y, q = label.split(" Q")
    return (int(y) - 2009) * 4 + int(q) - 1


def qend(p):
    y = 2009 + p // 4
    m = 3 * (p % 4 + 1)
    return pd.Timestamp(year=y, month=m, day=1) + pd.offsets.MonthEnd(0)


def era(p):
    y = 2009 + p // 4
    if y <= 2019:
        return "E1"
    if y <= 2021:
        return "E2"
    return "E3"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_prefix(path, nlines):
    with open(path, "rb") as f:
        head = b"".join(itertools.islice(f, nlines))
    return hashlib.sha256(head).hexdigest()


# ---------------------------------------------------------------- load training
tr = pd.read_csv(TRAIN)
tr.columns = ["Date", "II", "IE", "NIR", "NIE", "NII", "PPNR"]
assert len(tr) == N_TRAIN, len(tr)
assert tr["Date"].iloc[-1] == "2024-06-30"
for c in ["II", "IE", "NIR", "NIE", "NII", "PPNR"]:
    tr[c] = tr[c] / 1e6  # USD thousands -> USD bn
pos_from_date = [(int(d[:4]) - 2009) * 4 + (int(d[5:7]) - 1) // 3 for d in tr["Date"]]
assert pos_from_date == list(range(N_TRAIN)), "row order is not contiguous quarters"
Y = {L: tr[L].to_numpy(dtype=float) for L in LINES}
PPNR = tr["PPNR"].to_numpy(dtype=float)
DATES = tr["Date"].tolist()
identity_err = np.abs(Y["II"] - Y["IE"] + Y["NIR"] - Y["NIE"] - PPNR).max()
assert identity_err < 1e-9, identity_err
assert np.abs(tr["NII"].to_numpy() - (Y["II"] - Y["IE"])).max() < 1e-9

# ----------------------------------------- cross-check: derived file, first 63 lines
d = pd.read_csv(DERIVED, nrows=N_TRAIN)
assert d["Date"].iloc[-1] == "2024-06-30"
derived_max_diff = 0.0
for L in LINES + ["PPNR"]:
    diff = np.abs(d[L].to_numpy(dtype=float) - (Y[L] if L != "PPNR" else PPNR)).max()
    derived_max_diff = max(derived_max_diff, diff)
    assert diff < TOL_BN, (L, diff)
derived_prefix_sha = sha256_prefix(DERIVED, N_TRAIN + 1)

# ----------------------------------------------------- frozen F cells (ranking)
cells = pd.read_csv(CELLS)
cells["o"] = cells["Origin"].map(qpos)
cells["t"] = cells["Target"].map(qpos)
assert ((cells["t"] - cells["o"]) == cells["Lead"]).all()
assert cells["t"].max() <= LAST_POS
for L in LINES:
    assert np.abs(cells[L + "_A"].to_numpy() - Y[L][cells["t"].to_numpy()]).max() < TOL_BN, L
assert np.abs(cells["PPNR_A"].to_numpy() - PPNR[cells["t"].to_numpy()]).max() < TOL_BN
cells["f_II"] = cells["II"]
cells["f_IE"] = cells["IE"]
cells["f_NIR"] = cells["NIR"]
cells["f_NIE"] = cells["NIE_F"]
cells["f_PPNR"] = cells["PPNR_F"]
assert np.abs(cells["f_II"] - cells["f_IE"] + cells["f_NIR"] - cells["f_NIE"] - cells["f_PPNR"]).max() < 1e-8
F_LOOKUP = {(r.o, r.Lead): r for r in cells.itertuples(index=False)}


# ------------------------------------------------------------ P1.1 formulas
def seasonal_sources(o, h):
    s1 = o + h - 4 * math.ceil(h / 4)  # latest quarter <= o with target's calendar quarter
    assert o - 4 < s1 <= o
    return s1, s1 - 4


def phi(h):
    return 0.5 if h <= 4 else 0.0


def p11_line(L, o, h):
    y = Y[L]
    s1, s2 = seasonal_sources(o, h)
    sm = 0.5 * (y[s1] + y[s2])
    shift = y[o - 3:o + 1].mean() - y[o - 7:o - 3].mean()
    return sm + phi(h) * shift, sm, shift, s1, s2


def majsign(o):
    ch = np.diff(PPNR[:o + 1])
    pos, neg = int((ch > 0).sum()), int((ch < 0).sum())
    return 1 if pos >= neg else -1


# ------------------------------------------------------------- design sets
D1_ORIGINS = set(range(qpos("2017 Q2"), qpos("2022 Q1") + 1))   # 33..52, 20 origins
D2_ORIGINS = set(range(qpos("2018 Q3"), qpos("2024 Q1") + 1))   # 38..60, 23 origins

rows = []
for o in range(qpos("2017 Q2"), FCST_ORIGIN + 1):
    for h in range(1, 10):
        t = o + h
        d1 = o in D1_ORIGINS
        d2 = (h == 1) and (o in D2_ORIGINS)
        fcst_only = o == FCST_ORIGIN
        if not (d1 or d2 or fcst_only):
            continue
        if (d1 or d2) and t > LAST_POS:
            continue
        stage = "ranking" if not fcst_only else "forecast_only_frozen"
        r = {
            "stage": stage,
            "design_D1": bool(d1),
            "design_D2": bool(d2),
            "origin": o, "origin_label": qlabel(o), "lead": h,
            "target": t, "target_label": qlabel(t),
            "target_calendar_quarter": (t % 4) + 1,
            "target_qend": qend(t).date().isoformat(),
            "era": era(t),
            "origin_qend": DATES[o],
            "cutoff": DATES[o],
            "available_date": DATES[o],
            "available_date_label": "RQPRT_origin_quarter_end (not an issue date)",
            "issue_date_calendar": "NA",
            "model_version": MODEL_VERSION,
            "phi": phi(h),
            "fallback_reason": "none",
        }
        line_fc = {}
        for L in LINES:
            fc, sm, shift, s1, s2 = p11_line(L, o, h)
            line_fc[L] = fc
            r[f"pred_{L}"] = fc
            r[f"seas_mean_{L}"] = sm
            r[f"shift_{L}"] = shift
            r[f"rl_{L}"] = Y[L][o]
            r[f"sr_{L}"] = Y[L][s1]
        r["s1_label"] = qlabel(seasonal_sources(o, h)[0])
        r["s2_label"] = qlabel(seasonal_sources(o, h)[1])
        r["level_shift_window"] = f"{qlabel(o - 7)}..{qlabel(o)} (last4 vs prior4)"
        r["source_ids"] = (f"train_y9c_outcomes_2009Q1_2024Q2.csv#rows1-{o + 1};"
                           f"seasonal:{r['s1_label']},{r['s2_label']}")
        r["pred_PPNR"] = line_fc["II"] - line_fc["IE"] + line_fc["NIR"] - line_fc["NIE"]
        r["rl_PPNR"] = PPNR[o]
        r["sr_PPNR"] = PPNR[seasonal_sources(o, h)[0]]
        r["rlroll_PPNR"] = PPNR[t - 1] if (t - 1) <= LAST_POS else np.nan
        r["majsign_PPNR"] = majsign(o)
        if (o, h) in F_LOOKUP:
            fr = F_LOOKUP[(o, h)]
            r["f_available"] = True
            r["f_II"], r["f_IE"], r["f_NIR"], r["f_NIE"], r["f_PPNR"] = fr.f_II, fr.f_IE, fr.f_NIR, fr.f_NIE, fr.f_PPNR
        else:
            r["f_available"] = False
            for k in ["f_II", "f_IE", "f_NIR", "f_NIE", "f_PPNR"]:
                r[k] = np.nan
        for L in LINES:
            r[f"act_{L}"] = Y[L][t] if t <= LAST_POS else np.nan
        r["act_PPNR"] = PPNR[t] if t <= LAST_POS else np.nan
        r["base_PPNR_origin"] = PPNR[o]
        rows.append(r)

df = pd.DataFrame(rows)
df["c2_PPNR"] = 0.5 * df["f_PPNR"] + 0.5 * df["rl_PPNR"]
df["c2s25_PPNR"] = 0.25 * df["f_PPNR"] + 0.75 * df["rl_PPNR"]
df["c2s75_PPNR"] = 0.75 * df["f_PPNR"] + 0.25 * df["rl_PPNR"]

rank = df[df["stage"] == "ranking"].copy()
frozen = df[df["stage"] == "forecast_only_frozen"].copy()
assert len(rank[rank.design_D1]) == 180, len(rank[rank.design_D1])
assert rank[rank.design_D1].target.nunique() == 28
assert rank[rank.design_D2].shape[0] == 23
assert rank[rank.design_D2 & rank.f_available].shape[0] == 15
assert frozen.shape[0] == 9
assert (frozen["target"] > LAST_POS).all()
assert rank["act_PPNR"].notna().all()

# Every F/C2 cell has F; D1 rows must all have F.
assert rank[rank.design_D1].f_available.all()

# ------------------------------------------------------------ metrics helpers
DESIGNS = {
    "D1_fixed_path_180": rank[rank.design_D1].copy(),
    "D2_h1_rolling_23": rank[rank.design_D2].copy(),
    "D2_h1_F_matched_15": rank[rank.design_D2 & rank.f_available].copy(),
}


def mae(pred, act):
    return float(np.mean(np.abs(pred - act)))


def score_block(sub, pred, act, bench):
    e = sub[pred].to_numpy() - sub[act].to_numpy()
    ae = np.abs(e)
    eb = sub[bench].to_numpy() - sub[act].to_numpy()
    tmp = pd.DataFrame({"origin": sub["origin"].to_numpy(), "target": sub["target"].to_numpy(), "ae": ae, "e": e})
    eq_o = tmp.groupby("origin")["ae"].mean().mean()
    eq_t = tmp.groupby("target")["ae"].mean().mean()
    act_v = sub[act].to_numpy()
    return {
        "n_cells": len(sub),
        "n_origins": sub["origin"].nunique(),
        "n_target_quarters": sub["target"].nunique(),
        "MAE_bn": ae.mean(),
        "MAPE_pct": 100 * np.mean(ae / np.abs(act_v)),
        "bias_bn": e.mean(),
        "RMSE_bn": math.sqrt(np.mean(e ** 2)),
        "R2_vs_RL": 1 - np.sum(e ** 2) / np.sum(eb ** 2) if np.sum(eb ** 2) > 0 else np.nan,
        "MAE_equal_origin_bn": eq_o,
        "MAE_equal_target_bn": eq_t,
        "bias_equal_origin_bn": tmp.groupby("origin")["e"].mean().mean(),
        "bias_equal_target_bn": tmp.groupby("target")["e"].mean().mean(),
    }


def dir_hits(sub, pred_col, act_col="act_PPNR", base_col="base_PPNR_origin"):
    pc = np.sign(sub[pred_col].to_numpy() - sub[base_col].to_numpy())
    ac = np.sign(sub[act_col].to_numpy() - sub[base_col].to_numpy())
    hit = (pc == ac) & (pc != 0)
    return int(hit.sum()), len(sub), sub["target"].nunique()


# --------------------------------------------------------------- scorecard
score_rows = []


def add_scores(design_name, sub, cand, line, pred_col, bench_col, cut, cut_value):
    s = score_block(sub, pred_col, f"act_{line}", bench_col)
    s.update({"design": design_name, "candidate": cand, "line": line,
              "cut": cut, "cut_value": cut_value,
              "bench": bench_col})
    score_rows.append(s)


CANDIDATES_LINE = {
    "P1.1": lambda L: f"pred_{L}",
    "F": lambda L: f"f_{L}",
    "RL": lambda L: f"rl_{L}",
    "SR": lambda L: f"sr_{L}",
}
CANDIDATES_PPNR = {
    "P1.1": "pred_PPNR",
    "C2": "c2_PPNR",
    "C2-sens-25F/75RL": "c2s25_PPNR",
    "C2-sens-75F/25RL": "c2s75_PPNR",
    "F": "f_PPNR",
    "RL": "rl_PPNR",
    "SR": "sr_PPNR",
    "RL-rolling-descriptive": "rlroll_PPNR",
}
F_NEEDED = {"F", "C2", "C2-sens-25F/75RL", "C2-sens-75F/25RL"}

for dname, sub in DESIGNS.items():
    if sub.empty:
        continue
    # line-level and PPNR candidates
    for cand, ppcol in CANDIDATES_PPNR.items():
        if cand in F_NEEDED and not sub.f_available.all():
            continue
        if cand == "RL-rolling-descriptive" and dname != "D1_fixed_path_180":
            continue
        add_scores(dname, sub, cand, "PPNR", ppcol, "rl_PPNR", "overall", "pooled")
    for L in LINES:
        for cand, fn in CANDIDATES_LINE.items():
            if cand == "F" and not sub.f_available.all():
                continue
            add_scores(dname, sub, cand, L, fn(L), f"rl_{L}", "overall", "pooled")
    # by lead (D1 only has multi-lead)
    if dname == "D1_fixed_path_180":
        for h in range(1, 10):
            ss = sub[sub.lead == h]
            for cand, ppcol in CANDIDATES_PPNR.items():
                if cand in F_NEEDED and not ss.f_available.all():
                    continue
                add_scores(dname, ss, cand, "PPNR", ppcol, "rl_PPNR", "lead", h)
            for L in LINES:
                for cand, fn in CANDIDATES_LINE.items():
                    if cand == "F" and not ss.f_available.all():
                        continue
                    add_scores(dname, ss, cand, L, fn(L), f"rl_{L}", "lead", h)
    # by era
    for ev in ["E1", "E2", "E3"]:
        ss = sub[sub.era == ev]
        if ss.empty:
            continue
        for cand, ppcol in CANDIDATES_PPNR.items():
            if cand in F_NEEDED and not ss.f_available.all():
                continue
            add_scores(dname, ss, cand, "PPNR", ppcol, "rl_PPNR", "era", ev)
        for L in LINES:
            for cand, fn in CANDIDATES_LINE.items():
                if cand == "F" and not ss.f_available.all():
                    continue
                add_scores(dname, ss, cand, L, fn(L), f"rl_{L}", "era", ev)

scorecard = pd.DataFrame(score_rows)
scorecard.to_csv(os.path.join(OUT, "scorecard_long.csv"), index=False, float_format="%.6f")

# -------------------------------------------------------------- direction
dir_rows = []
for dname, sub in DESIGNS.items():
    tmp = sub.copy()
    # Predicted PPNR level for each direction candidate. MajSign predicts a level one unit
    # in the majority direction from the origin value, so only its sign is used.
    tmp["_dir_P1.1"] = tmp["pred_PPNR"]
    tmp["_dir_RL (zero change; miss by construction)"] = tmp["rl_PPNR"]
    tmp["_dir_SR"] = tmp["sr_PPNR"]
    tmp["_dir_MajSign (causal training majority)"] = tmp["base_PPNR_origin"] + tmp["majsign_PPNR"]
    for name in ["P1.1", "RL (zero change; miss by construction)", "SR", "MajSign (causal training majority)"]:
        col = f"_dir_{name}"
        hits, n, nt = dir_hits(tmp, col)
        dir_rows.append({"design": dname, "candidate": name, "lead": "all", "hits": hits,
                         "n": n, "hit_rate": hits / n, "n_target_quarters": nt})
        if dname == "D1_fixed_path_180":
            for h in range(1, 10):
                ss = tmp[tmp.lead == h]
                hh, nn, ntt = dir_hits(ss, col)
                dir_rows.append({"design": dname, "candidate": name, "lead": h, "hits": hh,
                                 "n": nn, "hit_rate": hh / nn, "n_target_quarters": ntt})
direction = pd.DataFrame(dir_rows)
direction.to_csv(os.path.join(OUT, "direction.csv"), index=False, float_format="%.6f")


# -------------------------------------------- paired target-block intervals
def block_interval(d, blocks, base_mae_val, seed=SEED, B=BOOT_B):
    """d: per-cell paired abs-error difference (cand - bench). blocks: block label per cell."""
    uniq = sorted(set(blocks))
    idx = {b: i for i, b in enumerate(uniq)}
    bi = np.array([idx[b] for b in blocks])
    S = np.bincount(bi, weights=d, minlength=len(uniq))
    N = np.bincount(bi, minlength=len(uniq)).astype(float)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(uniq), size=(B, len(uniq)))
    stat = S[draws].sum(axis=1) / N[draws].sum(axis=1)
    full = d.mean()
    lo, hi = np.percentile(stat, [2.5, 97.5])
    return {"diff_bn": full, "ci95_lo_bn": lo, "ci95_hi_bn": hi,
            "diff_pct_of_bench": 100 * full / base_mae_val,
            "n_blocks": len(uniq)}


def rule_checks(sub, cand_col, line, F_col, naive_cols):
    act = f"act_{line}"
    e_c = np.abs(sub[cand_col] - sub[act])
    mae_c = e_c.mean()
    naive_mae = {nm: np.abs(sub[nc] - sub[act]).mean() for nm, nc in naive_cols.items()}
    strong_name = min(naive_mae, key=naive_mae.get)
    mae_strong = naive_mae[strong_name]
    mae_F = np.abs(sub[F_col] - sub[act]).mean() if F_col else np.nan
    eb = sub[naive_cols["RL"]] - sub[act]
    r2 = 1 - np.sum((sub[cand_col] - sub[act]) ** 2) / np.sum(eb ** 2)
    r1 = mae_c <= 0.95 * mae_strong
    r2_ok = (mae_c <= 0.95 * mae_F) if F_col else False
    r3 = r2 > 0
    return {"mae_cand": mae_c, "mae_strong_naive": mae_strong, "strong_naive": strong_name,
            "mae_RL": naive_mae["RL"], "mae_SR": naive_mae["SR"], "mae_F": mae_F,
            "R1_ratio_vs_strong": mae_c / mae_strong, "R1_pass": bool(r1),
            "R2_ratio_vs_F": mae_c / mae_F if F_col else np.nan, "R2_pass": bool(r2_ok),
            "R2_RL": r2, "R3_pass": bool(r3)}


promo_rows = []
for dname in ["D1_fixed_path_180", "D2_h1_F_matched_15"]:
    sub = DESIGNS[dname]
    line_specs = [("PPNR", "P1.1", "pred_PPNR", "f_PPNR", {"RL": "rl_PPNR", "SR": "sr_PPNR"}),
                  ("PPNR", "C2", "c2_PPNR", "f_PPNR", {"RL": "rl_PPNR", "SR": "sr_PPNR"})]
    for L in LINES:
        line_specs.append((L, "P1.1", f"pred_{L}", f"f_{L}", {"RL": f"rl_{L}", "SR": f"sr_{L}"}))
    for line, cand, ccol, fcol, naive in line_specs:
        full = rule_checks(sub, ccol, line, fcol, naive)
        # R4: omit each target year, rerun R1-R3
        omit_fail = []
        years = sorted(set(2009 + (sub["target"] // 4)))
        for yr in years:
            ss = sub[(2009 + sub["target"] // 4) != yr]
            rc = rule_checks(ss, ccol, line, fcol, naive)
            if not (rc["R1_pass"] and rc["R2_pass"] and rc["R3_pass"]):
                omit_fail.append(str(yr))
        R4 = len(omit_fail) == 0
        # paired target-block intervals with the full-sample stronger naive
        act = f"act_{line}"
        strong = full["strong_naive"]
        d_strong = np.abs(sub[ccol] - sub[act]).to_numpy() - np.abs(sub[naive[strong]] - sub[act]).to_numpy()
        iv_s = block_interval(d_strong, sub["target"].to_numpy(), full["mae_strong_naive"])
        d_F = np.abs(sub[ccol] - sub[act]).to_numpy() - np.abs(sub[fcol] - sub[act]).to_numpy()
        iv_F = block_interval(d_F, sub["target"].to_numpy(), full["mae_F"])
        passes = full["R1_pass"] and full["R2_pass"] and full["R3_pass"] and R4
        promo_rows.append({
            "design": dname, "line": line, "candidate": cand, **full,
            "R4_omit_year_failures": ";".join(omit_fail) if omit_fail else "none",
            "R4_pass": R4,
            "PASS_historical_screen": bool(passes),
            "interval_vs_strong_naive_diff_bn": iv_s["diff_bn"],
            "interval_vs_strong_naive_ci95_bn": f"[{iv_s['ci95_lo_bn']:.4f}, {iv_s['ci95_hi_bn']:.4f}]",
            "interval_vs_strong_naive_pct": iv_s["diff_pct_of_bench"],
            "interval_vs_F_diff_bn": iv_F["diff_bn"],
            "interval_vs_F_ci95_bn": f"[{iv_F['ci95_lo_bn']:.4f}, {iv_F['ci95_hi_bn']:.4f}]",
            "interval_vs_F_pct": iv_F["diff_pct_of_bench"],
            "n_blocks_target_quarters": iv_s["n_blocks"],
            "descriptive_only": dname != "D1_fixed_path_180",
        })
promo = pd.DataFrame(promo_rows)
promo.to_csv(os.path.join(OUT, "promotion_table.csv"), index=False, float_format="%.6f")

# ---------------------------------------------------------- write prediction files
keep_cols = ["stage", "design_D1", "design_D2", "f_available", "origin", "origin_label", "lead",
             "target", "target_label", "target_calendar_quarter", "target_qend", "era",
             "origin_qend", "cutoff", "available_date", "available_date_label", "issue_date_calendar",
             "model_version", "phi", "s1_label", "s2_label", "level_shift_window", "source_ids",
             "fallback_reason"]
pred_cols = [f"pred_{L}" for L in LINES] + ["pred_PPNR"]
bench_cols = [f"rl_{L}" for L in LINES] + [f"sr_{L}" for L in LINES] + ["rl_PPNR", "sr_PPNR", "rlroll_PPNR"]
shift_cols = [f"shift_{L}" for L in LINES] + [f"seas_mean_{L}" for L in LINES]
fcols = [f"f_{L}" for L in LINES] + ["f_PPNR"]
c2_cols = ["c2_PPNR", "c2s25_PPNR", "c2s75_PPNR", "majsign_PPNR", "base_PPNR_origin"]
act_cols = [f"act_{L}" for L in LINES] + ["act_PPNR"]

rank_out = rank[keep_cols + pred_cols + shift_cols + bench_cols + fcols + c2_cols + act_cols].copy()
rank_out.to_csv(os.path.join(OUT, "predictions_train_long.csv"), index=False, float_format="%.9f")

frozen_out = frozen[keep_cols + pred_cols + shift_cols + bench_cols + ["majsign_PPNR", "base_PPNR_origin"]].copy()
frozen_out.to_csv(os.path.join(OUT, "forecasts_2024Q2_origin_frozen.csv"), index=False, float_format="%.9f")

# -------------------------------------------------------- run provenance
try:
    git_head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
except Exception:  # noqa: BLE001
    git_head = "unavailable"

prov = [
    f"model_version: {MODEL_VERSION}",
    f"python: {platform.python_version()}  pandas: {pd.__version__}  numpy: {np.__version__}",
    f"git_HEAD_at_run: {git_head}",
    f"train_sha256: {sha256_file(TRAIN)}",
    f"cells_sha256: {sha256_file(CELLS)}",
    f"derived_first63_sha256: {derived_prefix_sha}",
    f"derived_max_abs_diff_vs_training_bn: {derived_max_diff:.3e}",
    f"identity_max_abs_err_bn: {identity_err:.3e}",
    f"rows_ranking: {len(rank_out)}  D1: {int(rank_out.design_D1.sum())}  D2: {int(rank_out.design_D2.sum())}  "
    f"D2_F_matched: {int((rank_out.design_D2 & rank_out.f_available).sum())}",
    f"rows_forecast_only_frozen: {len(frozen_out)}",
    f"bootstrap: B={BOOT_B} seed={SEED} blocks=target_quarter",
]
with open(os.path.join(OUT, "run_provenance.txt"), "w") as f:
    f.write("\n".join(prov) + "\n")
print("\n".join(prov))
print("ranking done; locked test files were not opened")
