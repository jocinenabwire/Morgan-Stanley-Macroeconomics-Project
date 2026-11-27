# POST-TEST DIAGNOSIS. Assembles input_vs_structure.csv from the re-run outputs (02), the Shapley table,
# the NIR path decomposition, and the equity/scale counterfactuals (03). Stdlib only.
# Run: python3 -I 06_make_input_vs_structure.py <repo_root>
import csv, os, sys
ROOT = sys.argv[1]
D = os.path.join(ROOT, "research_diagnosis_20261126")
summ = list(csv.DictReader(open(os.path.join(D, "derived/rerun_all_subsets_summary.csv"))))
shap = {r["Group"]: r for r in csv.DictReader(open(os.path.join(D, "derived/shapley_by_group.csv")))}
dec = list(csv.DictReader(open(os.path.join(D, "derived/nir_path_decomposition_frozen_and_gdp_realized.csv"))))
eqs = {(r["Equity_or_ratio"], r["Ratio"], r["Scenario"]): r for r in csv.DictReader(open(os.path.join(D, "equity_counterfactual_summary.csv")))}
cre_txt = open(os.path.join(D, "derived/cre_robustness.txt")).read()
cre_nie_change = float(cre_txt.split("NIE change vs frozen = ")[1].split(" bn")[0])
frozen = [r for r in summ if r["Realized_groups"] == "0"][0]
full = [r for r in summ if r["Realized_groups"] == "6"][0]
F_NIR = float(frozen["NIR_error_fc_minus_act"]); F_NIE = float(frozen["NIE_error_fc_minus_act"])
F_PPNR = float(frozen["PPNR_error_fc_minus_act"])
NAMES = {"GDP": "GDP (2% gap change and Hamilton specs; realized growth)",
         "Credit": "Credit conditions (NFCI credit, quarterly mean)",
         "Vacancies": "Labor: log vacancies per unemployed",
         "Wages": "Labor: financial wage growth (yoy)",
         "Equity": "Equity return (dlog Fed Dow Jones TSM; frozen model sets future equity to 0)",
         "CPI": "CPI inflation (enters NIE cost bridge only)"}
GROUPS = ["GDP", "Credit", "Vacancies", "Wages", "Equity", "CPI"]
FIELDS = ["Row_type", "Scenario", "Groups_realized", "NIR_error_bn", "NIE_error_bn", "PPNR_error_bn",
          "NIR_change_vs_frozen_bn", "Share_of_frozen_NIR_miss_removed_pct",
          "Shapley_NIR_change_bn", "Shapley_NIE_change_bn", "Shapley_PPNR_change_bn", "Evidence_type", "Note"]
rows = []
def row(**kw):
    base = {k: "" for k in FIELDS}
    base.update({k: v for k, v in kw.items()})
    rows.append(base)
def fmt(x): return f"{x:.4f}"
def removed(nir): return f"{100 * (nir - F_NIR) / (-F_NIR):.1f}"

row(Row_type="frozen", Scenario="Frozen model, all inputs projected (equity=0, CPI projected)", Groups_realized=0,
    NIR_error_bn=fmt(F_NIR), NIE_error_bn=fmt(F_NIE), PPNR_error_bn=fmt(F_PPNR), NIR_change_vs_frozen_bn="0.0000",
    Share_of_frozen_NIR_miss_removed_pct="0.0", Evidence_type="real-time forecast, scored post-test",
    Note="Re-run reproduces frozen_macro_vintage_forecasts_2024Q2.csv to 5e-14")
for g in GROUPS:
    one = [r for r in summ if r["Scenario"] == g][0]
    nir = float(one["NIR_error_fc_minus_act"])
    row(Row_type="one_at_a_time", Scenario=NAMES[g], Groups_realized=1, NIR_error_bn=fmt(nir),
        NIE_error_bn=fmt(float(one["NIE_error_fc_minus_act"])), PPNR_error_bn=fmt(float(one["PPNR_error_fc_minus_act"])),
        NIR_change_vs_frozen_bn=fmt(nir - F_NIR), Share_of_frozen_NIR_miss_removed_pct=removed(nir),
        Evidence_type="hindsight (realized input)", Note="only this input realized; others projected")
for g in GROUPS:
    loo = [r for r in summ if r["Realized_groups"] == "5" and g not in r["Scenario"].split(" + ")][0]
    nir = float(loo["NIR_error_fc_minus_act"])
    row(Row_type="leave_one_out", Scenario="All realized except: " + NAMES[g], Groups_realized=5, NIR_error_bn=fmt(nir),
        NIE_error_bn=fmt(float(loo["NIE_error_fc_minus_act"])), PPNR_error_bn=fmt(float(loo["PPNR_error_fc_minus_act"])),
        NIR_change_vs_frozen_bn=fmt(nir - F_NIR), Share_of_frozen_NIR_miss_removed_pct=removed(nir),
        Evidence_type="hindsight (realized inputs)", Note="")
fnir = float(full["NIR_error_fc_minus_act"]); fnie = float(full["NIE_error_fc_minus_act"]); fppnr = float(full["PPNR_error_fc_minus_act"])
row(Row_type="all_realized", Scenario="All six input paths realized, frozen coefficients and structure", Groups_realized=6,
    NIR_error_bn=fmt(fnir), NIE_error_bn=fmt(fnie), PPNR_error_bn=fmt(fppnr), NIR_change_vs_frozen_bn=fmt(fnir - F_NIR),
    Share_of_frozen_NIR_miss_removed_pct=removed(fnir), Evidence_type="hindsight (realized inputs)",
    Note="Residual = structure, plus input proxies (2026 Dow Jones via S&P 500 splice; FRED revisions)")
for g in GROUPS:
    s = shap[g]
    row(Row_type="shapley", Scenario="Shapley share: " + NAMES[g], Groups_realized="",
        NIR_change_vs_frozen_bn="", Shapley_NIR_change_bn=fmt(float(s["Shapley_NIR_error_change"])),
        Shapley_NIE_change_bn=fmt(float(s["Shapley_NIE_error_change"])),
        Shapley_PPNR_change_bn=fmt(float(s["Shapley_PPNR_error_change"])),
        Evidence_type="hindsight (realized inputs)",
        Note=f"share of all-realized NIR change: {100 * float(s['Shapley_NIR_share_of_total']):.1f}%; the six Shapley values sum to {fnir - F_NIR:.4f}")
anchor_cum = sum(float(r["Mean_reversion_anchor"]) for r in dec)
row(Row_type="structure", Scenario="Counterfactual: frozen NIR without the 8-quarter-mean anchor (0.5 x (mean8 - origin))",
    Groups_realized="", NIR_error_bn=fmt(F_NIR - anchor_cum), NIR_change_vs_frozen_bn=fmt(-anchor_cum),
    Share_of_frozen_NIR_miss_removed_pct=removed(F_NIR - anchor_cum), Evidence_type="real-time (structure of frozen equation)",
    Note=f"anchor contributes {anchor_cum:.3f} bn over nine quarters; a method feature, not an input error")
sc = eqs[("NASDAQ quarter-end", "NIR/assets", "benchmark: flat equity, training mean ratio x realized assets (hindsight)")]
nir_sc = float(sc["Cum_error_bn"])
row(Row_type="structure", Scenario="Scale benchmark: training-mean NIR/assets x realized quarter-end assets",
    Groups_realized="", NIR_error_bn=fmt(nir_sc), NIR_change_vs_frozen_bn=fmt(nir_sc - F_NIR),
    Share_of_frozen_NIR_miss_removed_pct=removed(nir_sc), Evidence_type="hindsight (realized assets)",
    Note="frozen NIR equation has no balance-sheet scale term; ratio shift remains in this benchmark")
rt = eqs[("NASDAQ quarter-end", "NIR/assets", "flat | trend")]
nir_rt = float(rt["Cum_error_bn"])
row(Row_type="structure", Scenario="NIR/assets with real-time asset trend and flat equity (NASDAQ)",
    Groups_realized="", NIR_error_bn=fmt(nir_rt), NIR_change_vs_frozen_bn=fmt(nir_rt - F_NIR),
    Share_of_frozen_NIR_miss_removed_pct=removed(nir_rt), Evidence_type="real-time-usable method; post-test choice (not validation)",
    Note="inputs known at 2024Q2; the specification was chosen after seeing the test miss")
rte = eqs[("NASDAQ quarter-end", "NIR/assets", "realized | trend")]
nir_rte = float(rte["Cum_error_bn"])
row(Row_type="structure", Scenario="As above, plus realized NASDAQ path (equity hindsight)",
    Groups_realized="", NIR_error_bn=fmt(nir_rte), NIR_change_vs_frozen_bn=fmt(nir_rte - F_NIR),
    Share_of_frozen_NIR_miss_removed_pct=removed(nir_rte), Evidence_type="hindsight (realized equity)",
    Note=f"equity hindsight adds {nir_rte - nir_rt:.3f} bn over flat equity")
row(Row_type="robustness", Scenario="CRE index change in NIE compact term (Fed CRE to 2025Q4; 2026 set to zero)",
    Groups_realized="", NIE_error_bn=fmt(F_NIE + cre_nie_change), NIR_change_vs_frozen_bn="0.0000",
    Evidence_type="hindsight (realized CRE)", Note=f"NIE change {cre_nie_change:+.4f} bn; negligible (coefficient -0.012 per index point)")
with open(os.path.join(D, "input_vs_structure.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
for r in rows:
    print(f"{r['Row_type']:14s} {r['Scenario'][:62]:62s} NIR={r['NIR_error_bn']:>9s} NIE={r['NIE_error_bn']:>9s} "
          f"removed%={r['Share_of_frozen_NIR_miss_removed_pct']:>6s} shapNIR={r['Shapley_NIR_change_bn']:>9s}")
