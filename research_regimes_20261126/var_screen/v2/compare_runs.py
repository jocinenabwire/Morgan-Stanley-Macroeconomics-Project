#!/usr/bin/env python3
"""Compare three screen runs and write the comparison CSVs in var_screen/v2.

Runs compared (all result folders are read-only inputs here):
  a = var_screen/full                    original run, partial database
  b = var_screen/full_v2                 unchanged script, final database
  c = var_screen/v2/lagged_denominator   copied script, final database, previous-quarter denominator
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

VS = Path(__file__).resolve().parents[1]          # var_screen
OUT = Path(__file__).resolve().parent             # var_screen/v2
RUNS = {"a": VS / "full", "b": VS / "full_v2", "c": OUT / "lagged_denominator"}
TARGETS = ["PPNR", "NIR", "NIE", "NNI", "C888"]
SINGLE_COLS = {"rank": "rank", "h1": "oos_r2_h1_common", "h4": "oos_r2_h4_common",
               "bo4": "oos_r2_bank_only_h4_common", "vsbo4": "oos_r2_vs_bank_only_h4_common",
               "fevd4": "fevd_block_h4_level", "p": "granger_block_p", "bh": "granger_bh_q",
               "by": "granger_by_q", "r2in": "r2", "adj": "adj_r2"}
PAIR_COLS = {"rank": "rank", "h4": "oos_r2_h4_common", "bo4": "oos_r2_bank_only_h4_common",
             "fevd4": "fevd_block_h4_level", "p": "granger_block_p"}


def primary(frame):
    return frame[(frame["lags"] == 1) & (frame["bank_form"] == "level")]


def ranks_among_common(wide, x, y):
    """Re-rank candidates present in both runs, to separate true reordering from inserted candidates."""
    both = wide[wide[f"rank_{x}"].notna() & wide[f"rank_{y}"].notna()].copy()
    both[f"common_rank_{x}"] = both.groupby("target")[f"rank_{x}"].rank(method="first")
    both[f"common_rank_{y}"] = both.groupby("target")[f"rank_{y}"].rank(method="first")
    both["common_move"] = both[f"common_rank_{y}"] - both[f"common_rank_{x}"]
    return both, int((both["common_move"] != 0).sum()), len(both)


singles = {k: pd.read_csv(v / "results_single.csv") for k, v in RUNS.items()}
pairs = {k: pd.read_csv(v / "results_pairs.csv") for k, v in RUNS.items()}
info = {k: json.loads((v / "run_info.json").read_text()) for k, v in RUNS.items()}
prim_s = {k: primary(d) for k, d in singles.items()}
prim_p = {k: primary(d) for k, d in pairs.items()}

# ---- singles, wide, primary specification
keys = sorted(set().union(*[set(zip(d.target, d.candidates)) for d in prim_s.values()]))
rows = []
for target, cand in keys:
    row = {"target": target, "candidate": cand}
    for k in RUNS:
        hit = prim_s[k][(prim_s[k].target == target) & (prim_s[k].candidates == cand)]
        for name, col in SINGLE_COLS.items():
            row[f"{name}_{k}"] = hit[col].iloc[0] if len(hit) else np.nan
    rows.append(row)
W = pd.DataFrame(rows)
W["sig5_b"] = W["p_b"] < 0.05
W["sig5_c"] = W["p_c"] < 0.05
W["sig_change_b_to_c"] = np.select([W["sig5_b"] & ~W["sig5_c"], ~W["sig5_b"] & W["sig5_c"]],
                                   ["lost", "gained"], default="")
W["ms_balance_sheet"] = W["candidate"].str.startswith("ms_")
W = W.sort_values(["target", "rank_b"], na_position="last")
W.to_csv(OUT / "comparison_singles.csv", index=False, float_format="%.6g")

# ---- rank order among shared candidates
moves = []
for x, y in (("a", "b"), ("b", "c")):
    both, n_moved, n_both = ranks_among_common(W, x, y)
    both = both.assign(transition=f"{x}->{y}")
    moves.append(both[["transition", "target", "candidate", f"common_rank_{x}", f"common_rank_{y}", "common_move",
                       f"h4_{x}", f"h4_{y}", f"p_{x}", f"p_{y}"]].rename(
        columns={f"common_rank_{x}": "common_rank_from", f"common_rank_{y}": "common_rank_to",
                 f"h4_{x}": "h4_from", f"h4_{y}": "h4_to", f"p_{x}": "p_from", f"p_{y}": "p_to"}))
    print(f"{x}->{y}: {n_both} candidates present in both runs, {n_moved} change relative order")
pd.concat(moves).to_csv(OUT / "comparison_rank_order_shared_candidates.csv", index=False, float_format="%.6g")

# ---- pairs, wide, primary specification
pkeys = sorted(set().union(*[set(zip(d.target, d.candidates)) for d in prim_p.values()]))
prow = []
for target, cand in pkeys:
    row = {"target": target, "pair": cand}
    for k in RUNS:
        hit = prim_p[k][(prim_p[k].target == target) & (prim_p[k].candidates == cand)]
        for name, col in PAIR_COLS.items():
            row[f"{name}_{k}"] = hit[col].iloc[0] if len(hit) else np.nan
        row[f"in_run_{k}"] = len(hit) > 0
    prow.append(row)
PW = pd.DataFrame(prow).sort_values(["target", "rank_b"], na_position="last")
PW.to_csv(OUT / "comparison_pairs.csv", index=False, float_format="%.6g")

# ---- summary counts
desc = {"a": "original full run (partial database)", "b": "re-run, unchanged script, final database",
        "c": "final database, previous-quarter denominator"}
summary = []
for k in RUNS:
    i, s, pp = info[k], singles[k], prim_p[k]
    summary.append({
        "run": k, "description": desc[k], "single_candidates_fitted": i["single_candidates"],
        "bh_family_size": i["tests"], "expected_nominal_below_005_under_null": round(i["expected_nominal_p_under_all_null"], 2),
        "nominal_below_005": i["nominal_p_below_005"],
        "bh_survivors_005": int((s["granger_bh_q"] <= 0.05).sum()),
        "by_survivors_005": int((s["granger_by_q"] <= 0.05).sum()),
        "independent_null_mean_bh_survivors": round(i["independent_null_mean_bh_survivors"], 4),
        "pairs_fitted": i["pairs"], "pair_shortlist": " | ".join(i["pair_shortlist"]),
        "pair_nominal_below_005_primary": int((pp["granger_block_p"] < 0.05).sum()),
        "asset_timing": i.get("asset_timing", "same (original script)"),
    })
pd.DataFrame(summary).to_csv(OUT / "comparison_summary_counts.csv", index=False)

# ---- bank-only baseline range across drivers (primary, h=4, common origins)
bo = []
for k in RUNS:
    for t in TARGETS:
        x = prim_s[k][prim_s[k].target == t]["oos_r2_bank_only_h4_common"].dropna()
        bo.append({"run": k, "target": t, "drivers_with_common_sample": len(x), "bank_only_h4_min": x.min(),
                   "bank_only_h4_median": x.median(), "bank_only_h4_max": x.max()})
pd.DataFrame(bo).to_csv(OUT / "comparison_bank_only_baseline.csv", index=False, float_format="%.6g")

# ---- Morgan Stanley balance-sheet drivers, ranks and p-values across runs
ms = W[W["ms_balance_sheet"] | W["candidate"].eq("ms_total_assets")]
ms = ms[["target", "candidate", "rank_a", "rank_b", "rank_c", "h4_a", "h4_b", "h4_c", "p_a", "p_b", "p_c",
         "bh_b", "bh_c", "sig_change_b_to_c"]]
ms.to_csv(OUT / "comparison_ms_balance_sheet.csv", index=False, float_format="%.6g")

# ---- denominator diagnostic (descriptive only): co-movement of target log-changes with asset growth
lines = pd.read_csv(VS.parents[1] / "research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv")
lines.index = pd.to_datetime(lines["Date"]).dt.to_period("Q")
assets = lines["Total_assets_pit"].reindex(pd.period_range("2009Q1", "2024Q2", freq="Q")).astype(float)
dlog_a0 = np.log(assets).diff()
dlog_a1 = dlog_a0.shift(1)
diag = []
for k, label in (("b", "same quarter"), ("c", "previous quarter")):
    bps = pd.read_csv(RUNS[k] / "bank_ratios_bps.csv", index_col=0)
    bps.index = pd.PeriodIndex(bps.index, freq="Q")
    for t in ["NIR", "NIE", "PPNR", "C888"]:
        d_log = np.log(bps[t].where(bps[t] > 0)).diff()
        diag.append({"run": k, "denominator": label, "target": t,
                     "corr_dlog_ratio_with_dlog_assets_t": d_log.corr(dlog_a0),
                     "corr_dlog_ratio_with_dlog_assets_t_minus_1": d_log.corr(dlog_a1),
                     "sd_dlog_ratio": d_log.std()})
pd.DataFrame(diag).to_csv(OUT / "comparison_denominator_diagnostic.csv", index=False, float_format="%.4f")

# ---- significance changes between runs
sig = W.loc[(W["sig5_b"] != W["sig5_c"]) | (W["sig5_b"] != (W["p_a"] < 0.05)),
            ["target", "candidate", "p_a", "p_b", "p_c", "bh_c", "sig_change_b_to_c"]]
sig.to_csv(OUT / "comparison_significance_changes.csv", index=False, float_format="%.6g")

print("nominal below 0.05 (a, b, c):", [info[k]["nominal_p_below_005"] for k in RUNS])
print("sig changes b->c:", int((W["sig_change_b_to_c"] != "").sum()),
      "gained:", int((W["sig_change_b_to_c"] == "gained").sum()), "lost:", int((W["sig_change_b_to_c"] == "lost").sum()))
print("pairs in both b and c:", int((PW["in_run_b"] & PW["in_run_c"]).sum()) // len(TARGETS),
      "pairs only in b:", int((PW["in_run_b"] & ~PW["in_run_c"]).sum()) // len(TARGETS),
      "pairs only in c:", int((~PW["in_run_b"] & PW["in_run_c"]).sum()) // len(TARGETS))
