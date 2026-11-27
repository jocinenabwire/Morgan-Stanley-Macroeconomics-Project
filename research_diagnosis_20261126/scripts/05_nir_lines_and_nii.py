# POST-TEST DIAGNOSIS. Q1: which Y-9C NIR lines missed, relative to the flat 2024 Q2 level that the frozen
# NIR path sits on (the frozen NIR is ~flat at 11.6bn/qtr; its carry-forward benchmark is 2024Q2 at 11.748bn/qtr).
# Q6: net interest check. Stdlib only. Run: python3 -I 05_nir_lines_and_nii.py <repo_root>
import csv, os, sys
ROOT = sys.argv[1]
DER = os.path.join(ROOT, "research_diagnosis_20261126/derived")
OUT = os.path.join(ROOT, "research_diagnosis_20261126")
ms = {r["Quarter"]: r for r in csv.DictReader(open(os.path.join(DER, "ms_quarterly_lines_2009Q1_2026Q3.csv")))}
TEST = [f"{y} Q{k}" for y in (2024, 2025, 2026) for k in range(1, 5) if "2024 Q3" <= f"{y} Q{k}" <= "2026 Q3"]
assert len(TEST) == 9
BASE = "2024 Q2"
fr = [r for r in csv.DictReader(open(os.path.join(ROOT, "research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv")))
      if r["Model"] == "GDP, credit and labor vintages"]
frozen = {r["Date"]: r for r in fr}
test_dates = ["2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30", "2026-09-30"]
fz_nir = sum(float(frozen[d]["NIR"]) for d in test_dates)
fz_nie = sum(float(frozen[d]["NIE"]) for d in test_dates)
fz_ii = sum(float(frozen[d]["II"]) for d in test_dates)
fz_ie = sum(float(frozen[d]["IE"]) for d in test_dates)

LINES = [
    ("NIR_trading_A220", "A220", "Trading revenue"),
    ("NIR_IB_advisory_AM_C888", "C888", "Investment banking, advisory and underwriting fees (includes investment advisory/management fees; ~80% asset-management per t0_line_mapping.md, approximate)"),
    ("NIR_brokerage_C886", "C886", "Fees and commissions from securities brokerage"),
    ("NIR_servicing_B492", "B492", "Servicing fees (per Y-9C mnemonic; not verified here)"),
    ("NIR_service_charges_4483", "4483", "Service charges on deposit accounts (per Y-9C mnemonic)"),
    ("NIR_fiduciary_4070", "4070", "Fiduciary income (zero in every quarter, per t0_line_mapping.md)"),
    ("NIR_annuity_C887", "C887", "Annuity-type income (per Y-9C mnemonic; not verified here)"),
    ("NIR_insurance_uw_C386", "C386", "Insurance underwriting income (per Y-9C mnemonic)"),
    ("NIR_insurance_other_C387", "C387", "Other insurance income (per Y-9C mnemonic)"),
    ("NIR_venture_B491", "B491", "Venture capital revenue (per Y-9C mnemonic)"),
    ("NIR_securitization_B493", "B493", "Securitization income (per Y-9C mnemonic)"),
    ("NIR_other_B497", "B497", "Other noninterest income (per Y-9C mnemonic)"),
    ("NIR_gain_loans_8560", "8560", "Net gains on loan sales (per Y-9C mnemonic)"),
    ("NIR_gain_oreo_8561", "8561", "Net gains on OREO sales (per Y-9C mnemonic)"),
    ("NIR_gain_other_B496", "B496", "Net gains on other assets (per Y-9C mnemonic)"),
]
def val(q, k): return float(ms[q][k])
rows = []
total_growth = 0.0
lvl_total = sum(val(BASE, k) for k, _, _ in LINES)
act_total = sum(val(q, "NIR") for q in TEST)
for k, code, desc in LINES:
    lvl = val(BASE, k)
    act = sum(val(q, k) for q in TEST)
    base = 9 * lvl
    rows.append(dict(Line=code, Y9C_field=k, Description=desc, Level_2024Q2_bn=lvl, Avg_quarter_2024Q3_2026Q3_bn=act / 9,
                     Actual_sum_9q_bn=act, Carry_forward_baseline_9q_bn=base, Actual_minus_baseline_bn=act - base,
                     Growth_pct_vs_2024Q2=100 * (act / base - 1) if base else float('nan')))
    total_growth += act - base
for r in rows:
    r["Share_of_total_line_growth_pct"] = 100 * r["Actual_minus_baseline_bn"] / total_growth
    r["Contribution_to_frozen_NIR_error_bn"] = -r["Actual_minus_baseline_bn"]
    r["Share_of_frozen_NIR_error_pct"] = 100 * (-r["Actual_minus_baseline_bn"]) / (fz_nir - act_total)
below = fz_nir - 9 * lvl_total
memo = [
    dict(Line="memo_C888_x0.80", Y9C_field="C888 x 0.80", Description="APPROXIMATE asset-management share of C888 (t0_line_mapping.md: 80-82% in 3 checked quarters)",
         Level_2024Q2_bn=0.8 * val(BASE, "NIR_IB_advisory_AM_C888"), Avg_quarter_2024Q3_2026Q3_bn=0.8 * sum(val(q, "NIR_IB_advisory_AM_C888") for q in TEST) / 9,
         Actual_sum_9q_bn=0.8 * sum(val(q, "NIR_IB_advisory_AM_C888") for q in TEST),
         Carry_forward_baseline_9q_bn=0.8 * 9 * val(BASE, "NIR_IB_advisory_AM_C888"),
         Actual_minus_baseline_bn=0.8 * (sum(val(q, "NIR_IB_advisory_AM_C888") for q in TEST) - 9 * val(BASE, "NIR_IB_advisory_AM_C888")),
         Growth_pct_vs_2024Q2=100 * (sum(val(q, "NIR_IB_advisory_AM_C888") for q in TEST) / (9 * val(BASE, "NIR_IB_advisory_AM_C888")) - 1)),
]
memo[0]["Share_of_total_line_growth_pct"] = 100 * memo[0]["Actual_minus_baseline_bn"] / total_growth
memo[0]["Contribution_to_frozen_NIR_error_bn"] = float("nan")
memo[0]["Share_of_frozen_NIR_error_pct"] = float("nan")
tot = dict(Line="TOTAL_lines", Y9C_field="sum", Description="All NIR lines (= BHCK4079, checked to 1e-14)",
           Level_2024Q2_bn=lvl_total, Avg_quarter_2024Q3_2026Q3_bn=act_total / 9, Actual_sum_9q_bn=act_total,
           Carry_forward_baseline_9q_bn=9 * lvl_total, Actual_minus_baseline_bn=total_growth,
           Growth_pct_vs_2024Q2=100 * (act_total / (9 * lvl_total) - 1), Share_of_total_line_growth_pct=100.0,
           Contribution_to_frozen_NIR_error_bn=-total_growth, Share_of_frozen_NIR_error_pct=100 * (-total_growth) / (fz_nir - act_total))
below_row = dict(Line="frozen_below_flat", Y9C_field="model", Description="Frozen NIR sum minus 9 x 2024Q2 level (model path sits below the flat baseline)",
                 Level_2024Q2_bn=lvl_total, Avg_quarter_2024Q3_2026Q3_bn=fz_nir / 9, Actual_sum_9q_bn=fz_nir,
                 Carry_forward_baseline_9q_bn=9 * lvl_total, Actual_minus_baseline_bn=below,
                 Contribution_to_frozen_NIR_error_bn=fz_nir - 9 * lvl_total, Share_of_frozen_NIR_error_pct=100 * (fz_nir - 9 * lvl_total) / (fz_nir - act_total))
frozen_row = dict(Line="frozen_NIR_error", Y9C_field="error", Description="Frozen NIR error (forecast minus actual) = line growth + below-flat term",
                  Level_2024Q2_bn=float('nan'), Actual_sum_9q_bn=act_total, Carry_forward_baseline_9q_bn=fz_nir,
                  Actual_minus_baseline_bn=fz_nir - act_total, Contribution_to_frozen_NIR_error_bn=fz_nir - act_total,
                  Share_of_frozen_NIR_error_pct=100.0)
allrows = rows + [tot, below_row, frozen_row] + memo
fields = ["Line", "Y9C_field", "Description", "Level_2024Q2_bn", "Avg_quarter_2024Q3_2026Q3_bn", "Actual_sum_9q_bn",
          "Carry_forward_baseline_9q_bn", "Actual_minus_baseline_bn", "Growth_pct_vs_2024Q2", "Share_of_total_line_growth_pct",
          "Contribution_to_frozen_NIR_error_bn", "Share_of_frozen_NIR_error_pct"]
with open(os.path.join(OUT, "nir_line_errors.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    for r in allrows:
        w.writerow({k: (f"{r[k]:.4f}" if isinstance(r.get(k), float) else r.get(k, "")) for k in fields})
for r in allrows:
    print(f"{r['Line']:20s} lvl={r.get('Level_2024Q2_bn', float('nan')):7.3f} actual9q={r.get('Actual_sum_9q_bn', float('nan')):8.3f} "
          f"growth={r.get('Actual_minus_baseline_bn', float('nan')):8.3f} "
          f"growth%={r.get('Growth_pct_vs_2024Q2', float('nan')):8.1f} share_of_frozen_err%={r.get('Share_of_frozen_NIR_error_pct', float('nan')):7.1f}")
print(f"frozen NIR 9q={fz_nir:.4f}, actual NIR 9q={act_total:.4f}, error={fz_nir-act_total:.4f}; below-flat={below:.4f}; line growth={total_growth:.4f}")

# Q6: net interest check
act_ii = sum(val(q, "II") for q in TEST); act_ie = sum(val(q, "IE") for q in TEST)
act_nii = act_ii - act_ie
nii_rows = [
    ("Interest income (II)", fz_ii, act_ii),
    ("Interest expense (IE)", fz_ie, act_ie),
    ("Net interest income (II - IE)", fz_ii - fz_ie, act_nii),
]
with open(os.path.join(OUT, "derived/nii_check.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Series", "Frozen_forecast_9q_bn", "Actual_9q_bn", "Error_fc_minus_act_bn", "Error_pct_of_actual"])
    for name, fc, ac in nii_rows:
        w.writerow([name, f"{fc:.4f}", f"{ac:.4f}", f"{fc-ac:.4f}", f"{100*(fc-ac)/ac:.2f}"])
for name, fc, ac in nii_rows:
    print(f"{name:30s} fc={fc:8.3f} act={ac:8.3f} err={fc-ac:8.3f} ({100*(fc-ac)/ac:6.2f}%)")
