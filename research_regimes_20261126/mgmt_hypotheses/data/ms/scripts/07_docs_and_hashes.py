"""D00 step 7: coverage.md, data_dictionary.md, bridge_check.md, read/skip log, F transitive-read audit, checksums.
Re-derives counts from the written snapshots (no new source reads beyond data/ms outputs)."""
import csv, os, hashlib, collections, datetime as dt
ROOT = '/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project'
OUT = os.path.join(ROOT, 'research_regimes_20261126/mgmt_hypotheses/data/ms')
P = lambda n: os.path.join(OUT, n)
def rd(n): return list(csv.DictReader(open(P(n), newline='', encoding='utf-8')))

clock = rd('ms_clock.csv')
sec = rd('ms_sec_training.csv')
lab = rd('ms_y9c_training.csv')
fz = rd('f_train.csv')
nii = rd('nii_controls_train.csv')
brg = rd('bridge_residuals.csv')
computed = [c for c in clock if c['margin_days_deadline_to_eve']]
margins = [int(c['margin_days_deadline_to_eve']) for c in computed]
mn = min(computed, key=lambda c: int(c['margin_days_deadline_to_eve']))
mx = max(computed, key=lambda c: int(c['margin_days_deadline_to_eve']))
flags = [c['target_quarter'] for c in clock if c['margin_flag'] == 'FLAG_MARGIN_LT_30']
unres = [c['target_quarter'] for c in clock if not c['margin_days_deadline_to_eve']]

# ---------- coverage.md ----------
cov = collections.OrderedDict()
for r in sec:
    m = r['metric']; cov.setdefault(m, {'n': 0, 'present': 0, 'missing': [], 'unit': r['native_unit'], 'dtypes': collections.Counter()})
    cov[m]['n'] += 1
    if r['amount_usd_bn'] != '' or (r['native_unit'] not in ('USD million', 'USD billion') and r['native_value'] != ''):
        cov[m]['present'] += 1
    else:
        cov[m]['missing'].append(r['quarter'])
    cov[m]['dtypes'][r['document_type'][:45]] += 1
secrows = []
for m, v in cov.items():
    secrows.append(f"| {m} | {v['unit']} | {v['present']}/{v['n']} | {', '.join(v['missing']) if v['missing'] else 'none'} |")

lines = []
A = lines.append
A("# D00 coverage — MS training snapshots (2009Q1–2024Q2 labels; 2014Q1–2024Q2 release clock; F 2017Q2–2022Q1 origins)")
A("")
A("Status: **built** for steps 1–5 and the step-6 bridge check. **Not run**: F replay (see §4), D02 balance-stock reconciliation (D02 snapshot not in the repo), D01 peer-panel cross-check (D01 not built). Coordinator hash of the training decision is **not** computed here; §7 gives checksums of the outputs for that freeze.")
A("")
A("## 1. Per-source status")
A("| Source | Read mode | In-period rows used | Out-of-period records skipped | Status |")
A("|---|---|---|---|---|")
A("| data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv | full read (label file, in-period by design) | 62 | 0 | used; USD thousands /1e6 |")
A("| research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv | record-gated on leading `Quarter` | 62 | 9 (2024Q3–2026Q3) | used for Comp_salaries, A220, C888, Total_assets_pit and cross-check |")
A("| research_regimes_20261126/ms_issue_dates/issue_date_calendar.csv | record-gated on `target_quarter` | 41 (2014Q2–2024Q2) | 9 | used for EVE/release dates; Y-9C publication = UNKNOWN in source |")
A("| research_regimes_20261126/peer_release_panel/release_register.csv | row read; MS rows gated on `fiscal_quarter` | 42 MS rows (2014Q1–2024Q2) | 9 MS rows (out-of-period, not persisted) | used for 2014Q1 date and cross-check; peers not used |")
A("| model_2024Q2/d_fee_bridge/s2_F_cells_180.csv | full read (all rows in-period) | 180 | 0 | used (forecast fields; _A columns reconciled) |")
A("| model_2024Q2/d_fee_bridge/s2_F_forecast_2024Q2.csv | full read | 9 (forecast path) | — | used as frozen forecast path; target dates are scheduling metadata |")
A("| var_interest/results/rolling_forecasts.csv | key-gate on origin/target (cols 4, 6) before values | 360 selected V10/ensemble rows (of 33,120; all keys in-window in this file) | 0 | used for V10/ensemble comparators |")
A("| fee_bridge_data/fee_bridge_inputs_quarterly.csv | record-gated on `quarter` | 42 (2014Q1–2024Q2) | 9 | used (SEC/fee); amounts USD mn → USD bn |")
A("| ms_issue_dates/fee_banking_bridge_quarterly.csv | record-gated on `quarter` | 41 (2014Q2–2024Q2) | 9 | cross-check only: 574 value pairs, 0 mismatches |")
A("| research_training_20261122/followup/* and results/* (F transitive inputs) | header line only | — | — | audited, not executed (§4) |")
A("")
A("## 2. Label reconciliation (step 1)")
A(f"- 62 consecutive quarters 2009 Q1–2024 Q2; II, IE, NIR, NIE, NII and PPNR agree between the training file and the lines extract to 0.000000 USD bn; II−IE=NII and II−IE+NIR−NIE=PPNR hold within 1e-9 on the training file. Log: `logs/01_reconcile.txt`.")
A("- Labels are a saved outcome snapshot. Their first-public vintage is **not verified**; they are tagged `saved_vintage_evaluation_label` in `ms_y9c_training.csv`.")
A("- No blanks in the label columns (Comp_salaries, NIR_trading_A220, NIR_IB_advisory_AM_C888, Total_assets_pit).")
A("")
A("## 3. Release clock (step 2) — lead decision applied")
A(f"- Target quarters with a documented MS results date: **42** (2014 Q1 from the register; 2014 Q2–2024 Q2 from the calendar, 0 date mismatches between the two sources). **20** target quarters (2009 Q1–2013 Q4) have **no MS results date in the repo → EVE clock unresolved**.")
A(f"- Prior-quarter Y-9C availability at EVE: **ASSUMED, deadline-based availability, unverified first-public date** (lead decision 2026-11-27). Deadline = quarter-end + 40 days (+45 for a Q4 prior quarter), nominal, not rolled to the next business day (conservative). `strict_eve_verified = NO` for all rows.")
A(f"- Margin (EVE day − Y-9C deadline): min **{mn['margin_days_deadline_to_eve']} days** ({mn['target_quarter']}), max **{mx['margin_days_deadline_to_eve']} days** ({mx['target_quarter']}), n={len(computed)}. Quarters with margin < 30 days: **{flags if flags else 'none'}**.")
A("- Every quarter's deadline, MS date, EVE cutoff and margin are in `ms_clock.csv`; line-level rows in `ms_clock_lines.csv`; Q pseudo-real-time table in `y9c_pseudo_realtime_q.csv`.")
A("- **Conflict to note:** PROGRAM §5 says \"a filing deadline supplies no historical public-by proof\", and `ms_issue_dates/BRIDGE_NOTES.md` says the nominal deadline \"is not used as an availability date\". The lead's decision overrides this for the earnings-eve setting only. Regulatory EVE cells that use this assumption must be reported as assumption-based, not strict. The coordinator should decide whether they can enter the registry.")
A("- The 40/45-day convention is taken from the lead and matches the calendar's stated convention (FR Y-9C instructions, per BRIDGE_NOTES). Filer-size or other deadline variants, if they apply, would shorten the deadline and widen the margin; they were not checked here.")
A("")
A("## 4. F: frozen training cells and replay (step 3)")
A(f"- `f_train.csv`: 180 cells, 20 origins 2017 Q2–2022 Q1, 28 targets 2017 Q3–2024 Q2, leads 1–9; key (origin,target,h) unique. II−IE = n_NII and II−IE+NIR−NIE = PPNR_F to < 1e-13 USD bn. Actual II/IE/NIR/NIE/PPNR agree with `ms_y9c_training.csv` exactly. F's `C_A` equals Comp_salaries exactly (not exported as a forecast).")
A("- `f_path_2024q2.csv`: 9 leads from the frozen 2024 Q2 forecast file; NII=II−IE reconciled (|n_NII−(II−IE)| ≤ 1e-13). Label: previously used period; no outcome columns in source.")
A("- **Exact F replay: UNAVAILABLE.** `s2_reproduce_F.R` was not executed (brief: no execution without controlled inputs and outputs). The transitive audit (`f_transitive_read_audit.csv`) found reads that cannot be shown to stay in-period: `alfred_control_forecasts.csv` carries `NIR_actual`/`PPNR_actual` and is read in full, the 2025 Table 1A and Y-9C source files are read with row-count bounds only, and several macro files are read in full. The pre-cutoff F formula/coefficients for historical rolling-origin comparisons are **not supplied** (needs coordinator authorization). No other model substitutes for F. Benchmark coverage gap: F's historical rolling-origin forecasts exist only as the saved 180-cell export, with no replayable pre-cutoff fit.")
A("")
A("## 5. V10 and ensemble NII comparators (step 4)")
A(f"- `nii_controls_train.csv`: {len(nii)} forecast-only rows (V10 180, ensemble 180; 20×9 grid). Source combos: condition='published', bridge='frozen'. Own-column check (prediction = V10 or ensemble column) and lead-vs-calendar check: 0 mismatches. Outcome columns were used only to check alignment against the label file (0 mismatches) and are not exported. Meaning of the source `root` column is unknown; it is recorded in `assumptions`.")
A("")
A("## 6. SEC / fee inputs (step 5) — per-series coverage")
A("Amounts are normalized to USD bn; USD mn ÷ 1000. Derived Q4 values (10-K annual less Q1–Q3) carry 10-K filing date as the public-by bound. `first_public_date` is blank in the source for all rows, so every SEC public-by is a **late bound** (10-Q/10-K filing date), not a verified first public date. This is conservative but can make a value look unavailable for a few weeks.")
A("")
A("| Series | Unit (native) | Present / rows | Missing quarters |")
A("|---|---|---|---|")
A("\n".join(secrows))
A("")
A("- Definition/perimeter notes carried into rows: WM 2020 Q4 (E*TRADE closed 2 Oct 2020) and 2021 Q1 (Eaton Vance closed 1 Mar 2021) are documented perimeter events; pre-close WM values are not restated on the acquired perimeter (`definitions_and_breaks.md`).")
A("- Restatements: `restated_value` is blank and `restatement_status` is UNKNOWN for most rows; not checked systematically.")
A("- Q4 derivation: the annual 10-K values are not in the snapshot, so the Q4 standalone values are not re-derived here; only the source's derivation note is carried.")
A("- Blank values are missing, not zero.")
A("")
A("## 7. Checksums and freeze")
A("SHA-256 of each output and script is in `checksums.sha256`. The coordinator's SHA-256 freeze of the training decision and manifest has not been run.")
A("")
A("## 8. Missing gates and affected families")
A("| # | Gate | Status | Affected families |")
A("|---|---|---|---|")
A("| G1 | Strict first-public date of prior-quarter Y-9C (all 62) | assumption-based only (lead decision) | H-NII (Y-9C balance inputs at EVE), H-COMP (EVE), H-TRD (A220 Y-9C target at EVE), H-IND (NIR/PPNR Y-9C target at EVE) |")
A(f"| G2 | MS results dates before 2014Q1 | 20 target quarters unresolved (2009Q1–2013Q4) | all EVE families: those quarters cannot be EVE-clocked; EVE training starts 2014 Q1 |")
A("| G3 | SEC first-public dates | blank; late bound = filing date | H-IB, H-FEE (EVE SEC inputs) |")
A("| G4 | WM asset-management revenue series | 12 missing quarters (2015 Q4–2020 Q4 incl. 2016–2018 gap) | H-FEE (fee dollars); WM transactional 21 missing |")
A("| G5 | IS IB / WM fee → C888 or NIR bridge | UNBRIDGED (see bridge_check.md) | H-IB and H-FEE aggregate translation → subline-only |")
A("| G6 | F exact replay and pre-cutoff F fit | UNAVAILABLE | all Q-scored aggregate comparisons, and the F comparator for NII/NIR/PPNR |")
A("| G7 | D02 balance stocks reconciliation | not run (no D02 snapshot in repo) | H-NII (balance inputs), H-TRD/H-FEE (market inputs, if any) |")
A("| G8 | D01 peer-release panel cross-check | not run (D01 not built) | H-IB, H-IND |")
A("| G9 | Restatement checks and Q4 derivation re-verification | not done | H-IB, H-FEE, H-COMP (revenue denominators) |")
A("")
A("## 9. Margin flags")
A(f"- Margin < 30 days: {('none' if not flags else ', '.join(flags))}. Unresolved (no MS date in repo): {', '.join(unres)}.")
open(P('coverage.md'), 'w', encoding='utf-8').write("\n".join(lines) + "\n")

# ---------- F transitive audit ----------
audit = [
 ('research_training_20261122/followup/origin_model.R', 'data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv', 'read.csv full', 'labels 2009Q1–2024Q2', 'SAFE by design (label file)'),
 ('origin_model.R', '2025-Table_1A_Historic_Domestic.csv', 'read.csv nrows=194', 'Scenario table with Date column; 2025 macro levels lack as-published vintages (PROGRAM §6)', 'UNSAFE: row-count bound on unverified order; gate by Date column'),
 ('origin_model.R', 'Morgan_Stanley_Balance_Sheet.csv', 'read.csv nrows=length(q)', 'Date column; period coverage not verified', 'UNSAFE: row-count bound; gate by Date'),
 ('origin_model.R', 'y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv', 'read.csv nrows=length(q)', 'Mixed-period 2009Q1–2026Q3 source (name)', 'UNSAFE: mixed period read by row count; gate by ReportDate'),
 ('origin_model.R', 'results/ppnr_component_output_gaps_training/indicators.csv', 'read.csv full', 'Quarter column; period not verified', 'UNRESOLVED: check Quarter range'),
 ('origin_model.R', 'data_splits/training_macro/cycle_indicators/NFCICREDIT.csv', 'read.csv full', 'observation_date; likely extends past 2024Q2', 'UNSAFE: full read of mixed-period file'),
 ('origin_model.R', 'research_training_20261122/followup/philadelphia_real_gdp_vintages.csv', 'read.csv full', 'Vintage/Quarter; later vintages likely present (program: later comparative restatements)', 'UNSAFE: full read; gate by Vintage ≤2024Q2'),
 ('origin_model.R', 'research_training_20261122/followup/philadelphia_real_gdp_2024Q2.csv', 'read.csv full', '2024Q2 vintage', 'SAFE (single vintage)'),
 ('origin_model.R', 'data_splits/spf_training/spf_treasury_vintages.csv', 'read.csv full', 'Released column; later releases likely present', 'UNSAFE: full read; gate by Released'),
 ('origin_model.R', 'research_training_20261122/followup/spf_2024Q2.csv', 'read.csv full', '2024Q2 release', 'SAFE (single release)'),
 ('alfred_control_inputs.R', 'research_training_20261122/followup/alfred_controls_vintages.csv', 'read.csv full', 'asserts max Vintage_date = 2024-06-30 and Observation < Vintage', 'SAFE by in-script assertion (asserted after read)'),
 ('s2_reproduce_F.R', 'research_training_20261122/followup/alfred_control_forecasts.csv', 'read.csv full (line 85)', 'Model, Origin, Target, Lead, NIR, NIR_actual, PPNR, PPNR_actual: outcome columns for all targets in file', 'UNSAFE: outcome payload read; do not use for model agents'),
 ('s2_reproduce_F.R', 'research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv', 'read.csv full (line 101)', 'Model, Date, II, IE, NIR, NIE: 2024Q2 forecast path (Dates to 2026Q3)', 'SAFE for forecast fields; scheduling dates only'),
 ('s2_reproduce_F.R', 'writes model_2024Q2/d_fee_bridge/s2_F_cells_180.csv, s2_F_forecast_2024Q2.csv, s2_reproduction_checks.txt', 'write.csv / writeLines', 'Overwrites the saved F exports if run', 'Do not run without redirected output paths'),
]
with open(P('f_transitive_read_audit.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['script', 'input_or_output', 'read_mode', 'period_content', 'verdict'])
    w.writerows(audit)

# ---------- bridge_check.md ----------
ratios = [float(b['residual_to_consolAM_ratio']) for b in brg if b['residual_to_consolAM_ratio']]
bl = []
B = bl.append
B("# Step 6 bridge check: IS IB / WM fee → C888 or another Y-9C NIR line")
B("")
B("**Verdict: `unbridged`** for IS investment-banking revenue and for WM fee revenue (asset-management, transactional or fee-based assets). The arithmetic residual does not establish a mapping.")
B("")
B("## Evidence")
B("- Y-9C C888 is \"investment banking plus investment advisory/management services\" (`fee_bridge_data/definitions_and_breaks.md`). The SEC lines that could carry a revision (IS IB, SEC consolidated IB and asset management) are different perimeters, and no source document in the repo maps C888 line items to SEC segment or consolidated lines.")
B("- IS IB is only part of C888: its share ranges from 18% to 43% (`bridge_residuals.csv`). The rest is advisory/management fees and deal-fee detail that the SEC segment lines do not isolate.")
B(f"- The residual C888 − SEC consolidated IB, divided by SEC consolidated asset management, has median {sorted(ratios)[len(ratios)//2]:.3f} over 42 quarters (range {min(ratios):.3f}–{max(ratios):.3f}). SPEC_V2's \"approximately 80–82%\" describes the 2021 Q1+ subperiod, not the full window.")
B("- That ratio shifts with documented perimeter changes (median ~0.71 before 2020 Q4 vs ~0.81 from 2021 Q1), so the residual has a level break at E*TRADE and Eaton Vance, not a stable pass-through.")
B("- The residual also mixes deal fees, IM fees and advisory with no line-level Y-9C breakdown, so it cannot isolate a WM advisory numerator (definitions note).")
B("- The C888 values in the fee file match the lines extract exactly for all 42 quarters (max |diff| 0.0000 bn), so the Y-9C source side is consistent; the bridge problem is the mapping, not the data copy.")
B("")
B("## Consequence")
B("- H-IB and H-FEE may report SEC sublines (`subline-only`). They may not add a bridged revision to NIR without a documented mapping. SPEC_V2 (Sol 4) keeps the fee line deferred for the same reason.")
B("- Reopening needs an origin-available advisory numerator mapped into C888 and a separate residual for the remaining deal/IM revenue, with predeclared E*TRADE and Eaton Vance treatment.")
open(P('bridge_check.md'), 'w', encoding='utf-8').write("\n".join(bl) + "\n")

# ---------- checksums ----------
files = []
for root, _, fs in os.walk(OUT):
    for fn in fs:
        if fn in ('checksums.sha256',):
            continue
        files.append(os.path.join(root, fn))
with open(P('checksums.sha256'), 'w', encoding='utf-8') as f:
    for fp in sorted(files):
        h = hashlib.sha256(open(fp, 'rb').read()).hexdigest()
        f.write(f"{h}  {os.path.relpath(fp, OUT)}\n")
print('wrote coverage.md, bridge_check.md, f_transitive_read_audit.csv, checksums.sha256 for', len(files), 'files')
print('margin min/max', mn['target_quarter'], mn['margin_days_deadline_to_eve'], mx['target_quarter'], mx['margin_days_deadline_to_eve'], 'flags', flags, 'unresolved n', len(unres))
