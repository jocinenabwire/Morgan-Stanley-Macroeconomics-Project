"""D00 step 7b: data_dictionary.md and read_skip_log.csv (documentation only; no source reads)."""
import csv, os
ROOT = '/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project'
OUT = os.path.join(ROOT, 'research_regimes_20261126/mgmt_hypotheses/data/ms')
dd = """# Data dictionary — mgmt_hypotheses D00 snapshots (data/ms)

Units: USD bn per quarter unless stated. Quarters are calendar quarters, labels like `2017 Q3`. Dates are New York calendar dates.

## ms_y9c_training.csv (62 rows, 2009 Q1–2024 Q2)
| Column | Meaning |
|---|---|
| quarter, date | Quarter label and quarter-end date. |
| II, IE, NIR, NIE, NII, PPNR | Y-9C standalone quarterly levels. PPNR = II − IE + NIR − NIE. Converted from USD thousands (training file) and checked against the lines extract. |
| Comp_salaries | BHCK4135 (salaries and employee benefits), from the lines extract. |
| NIR_trading_A220 | Trading revenue line (A220). Scope includes fair-value effects. |
| NIR_IB_advisory_AM_C888 | FR Y-9C C888 (investment banking + advisory/management services). |
| Total_assets_pit | Total assets, point in time, from the lines extract. |
| label_vintage | Tag: saved-vintage evaluation label; first-public vintage not verified. |
| recon_status | PASS if the training and lines values agree within 0.001 bn. |

## ms_clock.csv (62 quarterly rows)
| Column | Meaning |
|---|---|
| target_quarter, target_quarter_end | Target quarter and its end date. |
| prior_quarter, prior_y9c_quarter_end | Quarter whose Y-9C is needed at the target's EVE. |
| y9c_deadline_rule, y9c_deadline_date | Nominal deadline = prior quarter end + 40 days (45 if prior is Q4). |
| deadline_matches_calendar | yes = matches the calendar's deadline reference column. |
| ms_results_date, ms_results_date_source | Earliest documented MS results / 8-K date and its file and line. Source: calendar (2014Q2+) or register (2014Q1). |
| eve_cutoff_ny | 23:59:59 America/New_York on the day before ms_results_date. |
| margin_days_deadline_to_eve | (EVE day − deadline) in days. Blank = no MS date in repo. |
| margin_flag | FLAG_MARGIN_LT_30 if margin < 30 days; otherwise ok; NA if unresolved. |
| prior_y9c_public_by_assumed | Assumed public-by = deadline 23:59:59 NY (lead decision). Not a verified first-public date. |
| prior_y9c_first_public_date_status | UNVERIFIED. |
| strict_eve_verified | NO for every row. |
| clock_status | ASSUMED (deadline-based) or UNRESOLVED. |

## ms_clock_lines.csv
Same clock per series (10 series × 62 quarters). Columns: target_quarter, series, source_report_quarter, public_by_assumed, public_by_basis, vintage_status, eve_cutoff_ny, margin_days, status.

## y9c_pseudo_realtime_q.csv
Report-quarter table for the Q replay: nominal deadline per report quarter, with F's pseudo-real-time rule. Not a public-by proof.

## ms_sec_training.csv (588 rows = 14 metrics × 42 quarters, 2014 Q1–2024 Q2)
| Column | Meaning |
|---|---|
| metric | Series label (see coverage.md §6). |
| quarter, report_period | Quarter and period end. |
| amount_usd_bn | Value in USD bn (USD mn ÷ 1000). Blank = missing, not zero. Bps series left blank here (see native_value). |
| native_value, native_unit | Source value and unit as printed in the source. |
| document_type | 10-Q, 10-K, or Derived Q4 (10-K annual less Q1–Q3 10-Qs). |
| accession, filing_date | Primary filing accession and SEC filing date. |
| public_by_bound, public_by_status | filing_date used as a late bound (end of NY day). Q4 derived uses the 10-K date. |
| first_public_date_column, restatement_status, restated_value | Carried from source: blank / UNKNOWN / blank. |
| table_reference, source_url_first | Source table reference and first source URL. |
| definition_break_note | WM 2020 Q4 and 2021 Q1 perimeter events. |

## ms_sec_crosscheck.csv
Value-by-value comparison between fee_bridge_inputs_quarterly.csv (primary) and fee_banking_bridge_quarterly.csv. 574 pairs, 0 mismatches.

## f_train.csv (180 rows)
origin, target, h (= lead), II, IE, NII (= II−IE), NIR, NIE, PPNR_F, PPNR_recomputed, Share and Inflation_factor (F's cost-bridge share and cumulative inflation factor), compact, n_NII and other (source columns; compact and other not identified in the source and not used), label_*_vs_ms_y9c (PASS when F's actual columns match the labels), pseudo_real_time_label. F's actual-value columns are not exported.

## f_path_2024q2.csv (9 rows)
Frozen 2024 Q2 origin forecast path. h, target_scheduling_date (metadata), II, IE, NII, NIR, NIE, PPNR_F, n_NII_file and nii_check, compact, other, Share, Inflation_factor, label. Previously used period for scoring.

## nii_controls_train.csv (360 rows: V10 180, ensemble 180)
model, origin, target, lead, prediction (USD bn quarterly NII), assumptions (condition, bridge, root, source line), units, source_file. Forecast-only.

## bridge_residuals.csv (42 rows)
Quarter-level C888 (fee file and lines extract), SEC consolidated IB and AM, residual C888 − consolidated IB, residual/AM ratio, IS IB share of C888, perimeter_event.

## f_transitive_read_audit.csv
Read audit of F's transitive inputs: script, input, read mode, period content, verdict.

## checksums.sha256
SHA-256 for every file under data/ms (outputs, logs and scripts).
"""
open(os.path.join(OUT, 'data_dictionary.md'), 'w', encoding='utf-8').write(dd)

log = [
 ('data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv', 'full read', 62, 0, 'in-period label file; no later payloads'),
 ('research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv', 'header line; record gate on leading Quarter field; leading field of every row scanned', 62, 9, 'the 9 out-of-period records were not parsed or stored; line text was held only long enough to read the key'),
 ('research_regimes_20261126/ms_issue_dates/issue_date_calendar.csv', 'header line; leading field of every row scanned; in-range rows parsed', 41, 9, 'out-of-period rows not parsed or stored'),
 ('research_regimes_20261126/peer_release_panel/release_register.csv', 'full tokenize; MS rows kept only for fiscal quarters in window; peers ignored', 42, 9, 'DISCLOSED SLIP: the first inspection printed MS filing dates for 2024Q3–2026Q3 (dates only, no financial values). Not persisted, not used.'),
 ('research_regimes_20261126/model_2024Q2/d_fee_bridge/s2_F_cells_180.csv', 'full read; all rows in-period', 180, 0, 'actual columns used for label reconciliation only'),
 ('research_regimes_20261126/model_2024Q2/d_fee_bridge/s2_F_forecast_2024Q2.csv', 'full read', 9, 0, 'forecast values for 2024Q3–2026Q3 target dates displayed once in the transcript; forecasts, not outcomes; target dates used only as scheduling metadata'),
 ('research_regimes_20261126/var_interest/results/rolling_forecasts.csv', 'full tokenize for key survey (origin/target counts only); then key-gated selection of V10/ensemble', 360, 0, 'key survey printed counts and one 2017 sample row; no post-2024Q2 target key was found'),
 ('research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv', 'record gate on leading quarter; header line; a malformed-row check printed lengths and a few continuation-line text fragments', 42, 9, 'post-cutoff records skipped at key gate; continuation fragments were URL/text fragments, no values'),
 ('research_regimes_20261126/ms_issue_dates/fee_banking_bridge_quarterly.csv', 'record gate on leading quarter; header line; wc -l', 41, 9, 'cross-check only'),
 ('research_training_20261122/followup/origin_model.R (grep only)', 'code lines grep', 0, 0, 'code audit; not executed'),
 ('research_training_20261122/followup/alfred_control_inputs.R (head)', 'code lines', 0, 0, 'code audit; not executed'),
 ('model_2024Q2/d_fee_bridge/scripts/s2_reproduce_F.R (sed 1-60, grep)', 'code lines', 0, 0, 'audit; not executed'),
 ('one-line headers of 12 transitive inputs', 'head -n 1', 0, 0, 'structural line only'),
 ('model_2024Q2/SPEC_V2.md, fee_bridge_data/definitions_and_breaks.md, ms_issue_dates/BRIDGE_NOTES.md', 'full read (documentation)', 0, 0, 'documentation, no outcomes'),
]
with open(os.path.join(OUT, 'read_skip_log.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['source', 'read_mode', 'in_period_records_used', 'out_of_period_records_skipped', 'note'])
    w.writerows(log)
print('ok')
