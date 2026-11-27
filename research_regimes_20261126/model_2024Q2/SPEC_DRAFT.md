# 2024 Q2 model — draft specification for review (2026-11-27)

Status: DRAFT, to be reviewed before any result is computed. All decisions must be justified by data through 2024 Q2 only. The 2024 Q3–2026 Q3 period is spent (the frozen model F failed there: `final_test_protocol/FINAL_primary/report.md`); it may only be scored once at the end, labelled informational.

## Base model F
Frozen "GDP, credit and labor vintages" model (`research_training_20261122/followup/`, Checkpoint 13; code `origin_model.R`, `gdp_revenue_model.R`, `alfred_control_inputs.R`, `prepare_frozen_forecasts.R`). Training (20 origins 2017 Q2–2022 Q1, 32-quarter windows, 9 leads): PPNR MAPE 19.16%, MAE 0.690 bn. NIE currently = 75% compact AR-type equation + 25% operating-cost bridge (compensation share of forecast revenue + other costs with inflation drift), Checkpoint 3.

## Evidence used (training only)
- `research_regimes_20261126/training_diagnosis/TRAINING_DIAGNOSIS.md` (20 origins) and `research_regimes_20261126/extended_regimes/EXTENDED_REGIMES.md` (32 origins, W=20 diagnostic replay): compensation/(NIR+NII) within ±0.05 of its origin value in 30/32 origins; the AR path dominates NIE error in 30/32; bridge-only NIE (weight 1, frozen revenue) improved 13/20 origins and −16% NIE error at W=32 (rising rates 6/8, little change 5/6, falling 2/6). Balance-sheet scale not forecastable at the origin (trailing vs realized growth Spearman −0.01 on 32 origins); GDP sign unstable across eras.
- `research_regimes_20261126/hamilton_gap/` and `hamilton_gap_direct/`: Hamilton gap rejected twice.
- `research_drivers_20261126/nii_swap_test/`: NII ensemble swap rejected; F's NII stays.
- `research_drivers_20261126/hypothesis_tests/t0_line_mapping.md`: Y-9C C888 is mostly asset-management fees (C888 − SEC IB ≈ 80–82% of SEC asset-management revenue in three quarters).
- `research_regimes_20261126/fee_assets_data/`: WM fee-based client assets continuous from 2014 Q2; fee rate and flows partly available; breaks documented.

## Candidate modifications (fixed set; no searches beyond it)
**K — cost side.** Compensation_t+h = c × forecast revenue_t+h (revenue = NIR + NII forecasts of the same model), c = median of compensation/(NIR+NII) over the last 4 quarters at the origin. Non-compensation NIE unchanged from F (its own component). Replaces F's 75/25 blend for the compensation part. (Compensation = Y-9C salaries and employee benefits line.)

**D — fee line.** C888_t+h = r × FBA_t+h, r = mean of C888 / average fee-based assets over the last 4 quarters (quarterly, not annualized); FBA path flat at the origin level (primary). NIR_ex_C888 forecast by F's NIR equation re-estimated on NIR minus C888 with the same window and inputs. NIR = C888 forecast + NIR_ex_C888 forecast. Sensitivity only (not eligible for selection): FBA grows at the trailing 4-quarter median net-flow rate.

**K+D** — both.

## Balance sheet
Flat assets at origin in all candidates (as in F). Pre-named sensitivity, not eligible for selection: 4-quarter median asset growth halved (rule R1-halved). Separate scenario table at 2024 Q2: assets +10%, +20%, +40% by 2026 Q3, ratios fixed.

## Evaluation and decision rule (fixed in advance)
Same 20 origins, 32-quarter windows, 9 leads, as F. A candidate replaces F only if ALL hold on training: (1) PPNR MAE < F's 0.690386 bn; (2) PPNR MAPE < 19.1557%; (3) better than F at ≥ 11 of 20 origins (origin-level PPNR MAE); (4) not worse than F in at least two of the origin-observable regime groups defined in `training_diagnosis/REGIMES.md` (rate and equity groups with ≥ 4 origins). If several pass, the lowest PPNR MAE wins. If none passes, F stays. Also reported, not used for selection: the W=20 extended 32-origin replay for each candidate, NIE and NIR MAE, bias, leads 1–4 vs 5–9.

## Final step
Winner's 2024 Q2 forecast frozen with SHA-256, then scored once on 2024 Q3–2026 Q3 with `final_test_protocol/score_final_test.py`-equivalent metrics, labelled informational (spent period). No change after seeing it.
