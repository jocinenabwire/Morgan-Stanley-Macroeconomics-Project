# D00 coverage — MS training snapshots (2009Q1–2024Q2 labels; 2014Q1–2024Q2 release clock; F 2017Q2–2022Q1 origins)

Status: **built** for steps 1–5 and the step-6 bridge check. **Not run**: F replay (see §4), D02 balance-stock reconciliation (D02 snapshot not in the repo), D01 peer-panel cross-check (D01 not built). Coordinator hash of the training decision is **not** computed here; §7 gives checksums of the outputs for that freeze.

## 1. Per-source status
| Source | Read mode | In-period rows used | Out-of-period records skipped | Status |
|---|---|---|---|---|
| data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv | full read (label file, in-period by design) | 62 | 0 | used; USD thousands /1e6 |
| research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv | record-gated on leading `Quarter` | 62 | 9 (2024Q3–2026Q3) | used for Comp_salaries, A220, C888, Total_assets_pit and cross-check |
| research_regimes_20261126/ms_issue_dates/issue_date_calendar.csv | record-gated on `target_quarter` | 41 (2014Q2–2024Q2) | 9 | used for EVE/release dates; Y-9C publication = UNKNOWN in source |
| research_regimes_20261126/peer_release_panel/release_register.csv | row read; MS rows gated on `fiscal_quarter` | 42 MS rows (2014Q1–2024Q2) | 9 MS rows (out-of-period, not persisted) | used for 2014Q1 date and cross-check; peers not used |
| model_2024Q2/d_fee_bridge/s2_F_cells_180.csv | full read (all rows in-period) | 180 | 0 | used (forecast fields; _A columns reconciled) |
| model_2024Q2/d_fee_bridge/s2_F_forecast_2024Q2.csv | full read | 9 (forecast path) | — | used as frozen forecast path; target dates are scheduling metadata |
| var_interest/results/rolling_forecasts.csv | key-gate on origin/target (cols 4, 6) before values | 360 selected V10/ensemble rows (of 33,120; all keys in-window in this file) | 0 | used for V10/ensemble comparators |
| fee_bridge_data/fee_bridge_inputs_quarterly.csv | record-gated on `quarter` | 42 (2014Q1–2024Q2) | 9 | used (SEC/fee); amounts USD mn → USD bn |
| ms_issue_dates/fee_banking_bridge_quarterly.csv | record-gated on `quarter` | 41 (2014Q2–2024Q2) | 9 | cross-check only: 574 value pairs, 0 mismatches |
| research_training_20261122/followup/* and results/* (F transitive inputs) | header line only | — | — | audited, not executed (§4) |

## 2. Label reconciliation (step 1)
- 62 consecutive quarters 2009 Q1–2024 Q2; II, IE, NIR, NIE, NII and PPNR agree between the training file and the lines extract to 0.000000 USD bn; II−IE=NII and II−IE+NIR−NIE=PPNR hold within 1e-9 on the training file. Log: `logs/01_reconcile.txt`.
- Labels are a saved outcome snapshot. Their first-public vintage is **not verified**; they are tagged `saved_vintage_evaluation_label` in `ms_y9c_training.csv`.
- No blanks in the label columns (Comp_salaries, NIR_trading_A220, NIR_IB_advisory_AM_C888, Total_assets_pit).

## 3. Release clock (step 2) — lead decision applied
- Target quarters with a documented MS results date: **42** (2014 Q1 from the register; 2014 Q2–2024 Q2 from the calendar, 0 date mismatches between the two sources). **20** target quarters (2009 Q1–2013 Q4) have **no MS results date in the repo → EVE clock unresolved**.
- Prior-quarter Y-9C availability at EVE: **ASSUMED, deadline-based availability, unverified first-public date** (lead decision 2026-11-27). Deadline = quarter-end + 40 days (+45 for a Q4 prior quarter), nominal, not rolled to the next business day (conservative). `strict_eve_verified = NO` for all rows.
- Margin (EVE day − Y-9C deadline): min **58 days** (2022 Q1), max **71 days** (2014 Q4), n=42. Quarters with margin < 30 days: **none**.
- Every quarter's deadline, MS date, EVE cutoff and margin are in `ms_clock.csv`; line-level rows in `ms_clock_lines.csv`; Q pseudo-real-time table in `y9c_pseudo_realtime_q.csv`.
- **Conflict to note:** PROGRAM §5 says "a filing deadline supplies no historical public-by proof", and `ms_issue_dates/BRIDGE_NOTES.md` says the nominal deadline "is not used as an availability date". The lead's decision overrides this for the earnings-eve setting only. Regulatory EVE cells that use this assumption must be reported as assumption-based, not strict. The coordinator should decide whether they can enter the registry.
- The 40/45-day convention is taken from the lead and matches the calendar's stated convention (FR Y-9C instructions, per BRIDGE_NOTES). Filer-size or other deadline variants, if they apply, would shorten the deadline and widen the margin; they were not checked here.

## 4. F: frozen training cells and replay (step 3)
- `f_train.csv`: 180 cells, 20 origins 2017 Q2–2022 Q1, 28 targets 2017 Q3–2024 Q2, leads 1–9; key (origin,target,h) unique. II−IE = n_NII and II−IE+NIR−NIE = PPNR_F to < 1e-13 USD bn. Actual II/IE/NIR/NIE/PPNR agree with `ms_y9c_training.csv` exactly. F's `C_A` equals Comp_salaries exactly (not exported as a forecast).
- `f_path_2024q2.csv`: 9 leads from the frozen 2024 Q2 forecast file; NII=II−IE reconciled (|n_NII−(II−IE)| ≤ 1e-13). Label: previously used period; no outcome columns in source.
- **Exact F replay: UNAVAILABLE.** `s2_reproduce_F.R` was not executed (brief: no execution without controlled inputs and outputs). The transitive audit (`f_transitive_read_audit.csv`) found reads that cannot be shown to stay in-period: `alfred_control_forecasts.csv` carries `NIR_actual`/`PPNR_actual` and is read in full, the 2025 Table 1A and Y-9C source files are read with row-count bounds only, and several macro files are read in full. The pre-cutoff F formula/coefficients for historical rolling-origin comparisons are **not supplied** (needs coordinator authorization). No other model substitutes for F. Benchmark coverage gap: F's historical rolling-origin forecasts exist only as the saved 180-cell export, with no replayable pre-cutoff fit.

## 5. V10 and ensemble NII comparators (step 4)
- `nii_controls_train.csv`: 360 forecast-only rows (V10 180, ensemble 180; 20×9 grid). Source combos: condition='published', bridge='frozen'. Own-column check (prediction = V10 or ensemble column) and lead-vs-calendar check: 0 mismatches. Outcome columns were used only to check alignment against the label file (0 mismatches) and are not exported. Meaning of the source `root` column is unknown; it is recorded in `assumptions`.

## 6. SEC / fee inputs (step 5) — per-series coverage
Amounts are normalized to USD bn; USD mn ÷ 1000. Derived Q4 values (10-K annual less Q1–Q3) carry 10-K filing date as the public-by bound. `first_public_date` is blank in the source for all rows, so every SEC public-by is a **late bound** (10-Q/10-K filing date), not a verified first public date. This is conservative but can make a value look unavailable for a few weeks.

| Series | Unit (native) | Present / rows | Missing quarters |
|---|---|---|---|
| IS_IB_revenue | USD million | 42/42 | none |
| IS_advisory_revenue | USD million | 42/42 | none |
| IS_equity_underwriting_revenue | USD million | 42/42 | none |
| IS_fixed_income_underwriting_revenue | USD million | 42/42 | none |
| WM_asset_management_revenue | USD million | 30/42 | 2015 Q4, 2016 Q1, 2016 Q2, 2016 Q3, 2016 Q4, 2017 Q1, 2017 Q2, 2017 Q3, 2017 Q4, 2018 Q4, 2019 Q4, 2020 Q4 |
| WM_transactional_revenue | USD million | 21/42 | 2015 Q4, 2016 Q1, 2016 Q2, 2016 Q3, 2016 Q4, 2017 Q1, 2017 Q2, 2017 Q3, 2017 Q4, 2018 Q1, 2018 Q2, 2018 Q3, 2018 Q4, 2019 Q1, 2019 Q2, 2019 Q3, 2019 Q4, 2020 Q1, 2020 Q2, 2020 Q3, 2020 Q4 |
| WM_fee_based_client_assets | USD billion | 41/42 | 2014 Q1 |
| IM_asset_management_related_fees | USD million | 14/42 | 2014 Q1, 2014 Q2, 2014 Q3, 2014 Q4, 2015 Q1, 2015 Q2, 2015 Q3, 2015 Q4, 2016 Q1, 2016 Q2, 2016 Q3, 2016 Q4, 2017 Q1, 2017 Q2, 2017 Q3, 2017 Q4, 2018 Q1, 2018 Q2, 2018 Q3, 2018 Q4, 2019 Q1, 2019 Q2, 2019 Q3, 2019 Q4, 2020 Q1, 2020 Q2, 2020 Q3, 2020 Q4 |
| IM_AUM_period_end | USD billion | 28/42 | 2014 Q1, 2014 Q2, 2014 Q3, 2014 Q4, 2015 Q1, 2015 Q2, 2015 Q3, 2015 Q4, 2016 Q1, 2016 Q2, 2016 Q3, 2016 Q4, 2017 Q1, 2017 Q2 |
| consol_IB_revenue_SEC | USD million | 42/42 | none |
| consol_AM_revenue_SEC | USD million | 42/42 | none |
| consol_commissions_fees_SEC | USD million | 42/42 | none |
| FR_Y9C_BHCKC888 | USD million | 42/42 | none |
| C888_less_SEC_consol_IB_residual | USD million | 42/42 | none |

- Definition/perimeter notes carried into rows: WM 2020 Q4 (E*TRADE closed 2 Oct 2020) and 2021 Q1 (Eaton Vance closed 1 Mar 2021) are documented perimeter events; pre-close WM values are not restated on the acquired perimeter (`definitions_and_breaks.md`).
- Restatements: `restated_value` is blank and `restatement_status` is UNKNOWN for most rows; not checked systematically.
- Q4 derivation: the annual 10-K values are not in the snapshot, so the Q4 standalone values are not re-derived here; only the source's derivation note is carried.
- Blank values are missing, not zero.

## 7. Checksums and freeze
SHA-256 of each output and script is in `checksums.sha256`. The coordinator's SHA-256 freeze of the training decision and manifest has not been run.

## 8. Missing gates and affected families
| # | Gate | Status | Affected families |
|---|---|---|---|
| G1 | Strict first-public date of prior-quarter Y-9C (all 62) | assumption-based only (lead decision) | H-NII (Y-9C balance inputs at EVE), H-COMP (EVE), H-TRD (A220 Y-9C target at EVE), H-IND (NIR/PPNR Y-9C target at EVE) |
| G2 | MS results dates before 2014Q1 | 20 target quarters unresolved (2009Q1–2013Q4) | all EVE families: those quarters cannot be EVE-clocked; EVE training starts 2014 Q1 |
| G3 | SEC first-public dates | blank; late bound = filing date | H-IB, H-FEE (EVE SEC inputs) |
| G4 | WM asset-management revenue series | 12 missing quarters (2015 Q4–2020 Q4 incl. 2016–2018 gap) | H-FEE (fee dollars); WM transactional 21 missing |
| G5 | IS IB / WM fee → C888 or NIR bridge | UNBRIDGED (see bridge_check.md) | H-IB and H-FEE aggregate translation → subline-only |
| G6 | F exact replay and pre-cutoff F fit | UNAVAILABLE | all Q-scored aggregate comparisons, and the F comparator for NII/NIR/PPNR |
| G7 | D02 balance stocks reconciliation | not run (no D02 snapshot in repo) | H-NII (balance inputs), H-TRD/H-FEE (market inputs, if any) |
| G8 | D01 peer-release panel cross-check | not run (D01 not built) | H-IB, H-IND |
| G9 | Restatement checks and Q4 derivation re-verification | not done | H-IB, H-FEE, H-COMP (revenue denominators) |

## 9. Margin flags
- Margin < 30 days: none. Unresolved (no MS date in repo): 2009 Q1, 2009 Q2, 2009 Q3, 2009 Q4, 2010 Q1, 2010 Q2, 2010 Q3, 2010 Q4, 2011 Q1, 2011 Q2, 2011 Q3, 2011 Q4, 2012 Q1, 2012 Q2, 2012 Q3, 2012 Q4, 2013 Q1, 2013 Q2, 2013 Q3, 2013 Q4.
