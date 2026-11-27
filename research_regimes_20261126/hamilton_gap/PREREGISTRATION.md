# Pre-registration: lagged Hamilton output gap in the PPNR non-interest-income block

Written 2026-11-26, before any candidate gap specification was computed or scored. Development uses training data only (2009 Q1 – 2024 Q2). The only step that touches 2024 Q3 – 2026 Q3 is section 9, which is informational and is run once after all training results are fixed.

## 0. Status and firewall

0.1 **Purpose.** Rebuild, on our own data, the "lagged Hamilton output gap" idea from the other research session (`research_regimes_20261126/reference/other_codex_session_ppnr_text.md`, sections "Driver chartbook" to "How the tests were scored"). Decide whether it belongs in a model built at 2024 Q2. Its code is not available, so this is a reconstruction, not a reproduction.

0.2 **Inputs (allowed).**
- `data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv` (USD thousands; II, IE, NIR, NIE, NII, PPNR).
- `research_drivers_20261126/haiku_episode_angle/data_public/ms_lines_quarterly_2009Q1_2024Q2.csv` (USD thousands; line items `nir_trading` = Y-9C A220, `nir_investment_banking` = C888, `nir_brokerage` = C886; `total_assets`). Mapping confirmed in `research_drivers_20261126/hypothesis_tests/t0_line_mapping.md`.
- Frozen model F and its helpers, read from `research_training_20261122/followup/`: `origin_model.R` (`precompute`), `gdp_revenue_model.R` (`gdp_driver`, `project`, `forecast_nir_from_gdp`), `alfred_control_inputs.R` (`quarterly_controls`), `philadelphia_real_gdp_vintages.csv` (vintages 2017 Q2 – 2022 Q1), `philadelphia_real_gdp_2024Q2.csv`, and the saved outputs `alfred_control_forecasts.csv`, `alfred_control_scores.csv`, `frozen_macro_vintage_forecasts_2024Q2.csv` (used only for validation).
- `2025-Table_1A_Historic_Domestic.csv` (first 194 data rows only, as `origin_model.R` reads it).

0.3 **Inputs (not used in development).** Any 2024 Q3+ row. Also not used: `research_training_20261122/followup/revenue_line_composition.csv` (its latest column is post-2024), `results/*holdout*`, and `Morgan_Stanley_PPNR_Quarterly_2009_2026.csv`.

0.4 **Files written.** Only inside `research_regimes_20261126/hamilton_gap/`. No existing file is modified. Nothing is committed.

## 1. Data, origins and conventions

1.1 **Quarters.** Index q = 1…62 for 2009 Q1 … 2024 Q2 (as in `origin_model.R`). Origin o is the quarter whose Y-9C is known at the origin. The GDP vintage labelled with origin o contains real GDP only through quarter o−1 (publication lag).

1.2 **Origins.** The 20 training origins o = 34…53, i.e. 2017 Q2 … 2022 Q1. Leads h = 1…9 target quarter o+h. Lead 1 is the first quarter after the origin. The last target is 2024 Q2 for the final origin, so no training target lies beyond the sample.

1.3 **Estimation window.** For each origin, the 32 most recent quarterly transitions (rows o−31 … o of the firm series), exactly as `forecast_nir_from_gdp`.

1.4 **Units.** USD bn for dollars. Ratios are quarter-end total assets (`total_assets`): r = 100 × X / TA, in percent of TA per quarter. Basis points of TA = 100 × (percent).

1.5 **Frozen model F.** Precompute as in `prepare_frozen_forecasts.R` with origin-specific as-of controls: `precompute(o, date[o+1:9], origin_controls = quarterly_controls(o))`. This is the model called "GDP, credit and labor vintages" in `alfred_control_scores.csv` (training PPNR MAPE 19.1557%, MAE 0.690386 bn). Its NIR slot is `Forecasts[["GDP gap average"]]`: the average of the "2% gap change" and "Hamilton" equations of `forecast_nir_from_gdp`.

## 2. The gap

2.1 **Definition (Hamilton 2018 regression filter, h = 8, p = 4).** On log real GDP times 100, the gap at quarter t is the residual from an OLS regression of y_t on a constant and y_{t−8}, y_{t−9}, y_{t−10}, y_{t−11}. Coefficients for the gap at t are estimated only on rows 12…t−1 of the same vintage, so the coefficients use no information from quarter t. This is the Hamilton block already in `gdp_driver()`. It is reused, not rewritten.

2.2 **Vintage.** At origin o the GDP history is the vintage labelled o. No later revision is used. Quarters in the vintage (up to o−1) are "vintage" quarters.

2.3 **Quarters beyond the vintage.** Quarters o, o+1, … are not in the vintage. Their GDP is projected with the frozen model's own AR(2) projection of GDP growth (`project()` in `gdp_driver`), and the gap is computed from that projected path with the coefficients estimated through o−1. **Realized GDP for any quarter after o−1 is never used**, at any lead.

2.4 **Lag convention.** For a target quarter t, the lag-k gap is the gap at quarter t−k, k = 1…4. The distributed-lag average DL is the mean of the lag-1 to lag-4 gaps at t−1…t−4. Lag 1 is exactly the GDP driver that the frozen model already uses for its "Hamilton" equation. The other session's "lag 0" (newest value at the origin) corresponds to a different timing and is handled in section 8.

## 3. Equations and specifications (fixed set, no other specification is run)

3.1 **Target equation (the frozen NIR equation with the GDP term replaced).** For each target series y (income or ratio) and each window row r:

  Δy_r = β0 + βE · Equity_r + βL · Δy_{r−1} + βC · Controls_{r−1} + βG · Gap_r^{(k)} + u_r

- Equity_r = 100 × Δlog(Dow Jones Total Stock Market index), as in `origin_model.R`.
- Controls = Credit, Vacancies, Wages from `quarterly_controls(o)` (as-of vintage).
- Gap_r^{(k)} = gap at quarter r−k for the specification's k (for DL, the mean of k = 1…4).
- The specification S0 drops the gap term. Nothing else changes.

3.2 **Forecast recursion.** Future equity return = 0 for all leads (as in the frozen model). Future controls are the frozen AR(2) projections. The future gap uses section 2.3. The recursion and level formula are copied from `forecast_nir_from_gdp`: last increment = βL·last + forecast force; ŷ_h = (y_o + Σ increments + mean of last 8 values of y)/2.

3.3 **Specifications.** Six per target: S0 (no gap); S1, S2, S3, S4 (lag k); S5 (DL). Five targets:
- T1: total non-interest income NIR, USD bn (the frozen model's NIR slot).
- T2: NIR / TA, % of TA.
- T3: A220 / TA (`nir_trading`).
- T4: C888 / TA (`nir_investment_banking`).
- T5: C886 / TA (`nir_brokerage`).

3.4 **Ratio targets.** Forecast ratios are converted to dollars with the realized TA at the target quarter. This is an assets oracle. It isolates the ratio equation from the assets forecast and is labelled as such everywhere. Ratio results are also reported on the ratio scale (bp of TA).

## 4. Benchmarks and the PPNR plug-in

4.1 **Benchmarks.** (a) S0, the same equation without the gap, for every target. (b) Repeat-last: T1 uses the last observed NIR; T2–T5 use the last ratio × realized TA. (c) The project's GDP-gap NIR (the frozen NIR slot), only for T1. (d) The frozen F PPNR.

4.2 **PPNR plug-in.** Let NIR_F be the frozen NIR slot, and share_h the frozen `Compensation_share` from `precompute`. The frozen NIE is `.75·compact + .25·(share·(NIR+n) + other·inflation)`, so replacing NIR with a candidate NIR_c changes only the cost term. The exact PPNR effect is

  PPNR_c,h = PPNR_F,h + (1 − 0.25 · share_h) · (NIR_c,h − NIR_F,h),

where PPNR = II − IE + NIR − NIE and II, IE, n and the compensation share are unchanged. This algebra is checked by re-deriving the frozen PPNR (validation, section 10).

## 5. Metrics and paired comparison

5.1 **Dollar MAE by lead** for T1 (USD bn) and for T3–T5 (dollars with the TA oracle), and ratio MAE in bp for T2–T5. Lead groups: 1–4 and 5–9, and all 9 leads.

5.2 **PPNR.** PPNR MAE (bn) and PPNR MAPE (%), by lead group, for F and for each candidate T1 spec plugged into the NIR slot.

5.3 **Pairing.** Each candidate is compared with S0 and with the benchmarks. For each origin, the error is averaged over the leads in the group. Report: mean paired difference in MAE; number of origins improved (candidate MAE < benchmark MAE in that origin); and a 95% percentile interval from a paired bootstrap over origins (2,000 resamples, seed 20261126).

## 6. Regimes (defined at the origin, not from outcomes)

6.1 **Rate.** Trailing 4-quarter change in the 3-month Treasury (pp), from the origin quarter back four quarters: "rising" if > +0.50, "falling" if < −0.50, else "stable".

6.2 **Equity.** Trailing 4-quarter log return of the Dow Jones Total Stock Market index (100 × log change): "up" if ≥ 0, "down" if < 0.

6.3 **Cycle.** Sign of the lag-1 Hamilton gap at the origin's newest vintage quarter (o−1): "positive" or "negative".

6.4 **Use.** Each regime group is scored with the same paired metrics. A group with fewer than 4 origins is reported but has no verdict.

## 7. Decision rule for "belongs in a model" (training data only, fixed in advance)

Let X be the best-by-rule specification: the S1–S5 spec with the lowest all-origin mean absolute T1 NIR error over leads 1–9. X "belongs in a model built at 2024 Q2" only if all five hold:

- R1: X's all-origin T1 MAE over leads 1–9 is lower than S0's.
- R2: X improves on S0 in ≥ 13 of 20 origins (paired, averaged over leads 1–9).
- R3: X's PPNR MAE over leads 1–9, plugged into the NIR slot, is lower than F's.
- R4: X improves on S0 in ≥ 2 regime groups with ≥ 4 origins each, and is worse in at most one such group.
- R5: X improves on S0 in both lead blocks 1–4 and 5–9 (all-origin means).

"Helps in more than one regime" means R4. Failing any rule means the gap does not enter the model on training evidence.

## 8. Reconciliation with the other session's claims

8.1 The claims to check, with the nearest reproducible design:
- C1: lagged Hamilton gap cut four-quarter NIR MAE by 35% (vs benchmark).
- C2: distributed gap cut four-quarter investment-banking MAE by 33% (C888 → T4).
- C3: adding the gap lowered recent MAPE 9.27% → 8.84% over 36 forecasts from 8 quarters.
- C4: the standalone gap reduced four-quarter NIR error in both target eras and on the recent origins.

8.2 **Mapping of "lag".** The other session's "lag 0" (newest value at the origin) is, for a fixed lead h, the gap at o−1, i.e. lag h+1 in our convention. Their "four quarters ahead" could mean either a fixed origin-known gap or a lag relative to the target. Our S1–S5 use the target-relative convention (section 2.4). Where the two differ, the difference is stated, not forced.

8.3 **Contamination checks** (done after results are fixed). (a) Whether any claim relies on the 2024 Q3 – 2026 Q3 window (C3 explicitly does: 36 forecasts, 8 quarters). (b) Whether a lagged gap at long leads needs GDP after the origin (under our definition it is projected, not realized; any claim that matches only with realized GDP is flagged as contaminated).

## 9. Informational test (test period already spent)

9.1 Run X once from origin 2024 Q2 (o = 62), with as-of controls and the 2024 Q2 vintage. Score T1 NIR (USD bn) and PPNR for leads 1–9 against `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv` (USD thousands → bn). Also report S0 and F on the same quarters for context.

9.2 Labelling. Every output of this step is labelled **INFORMATIONAL — test period already spent**. The test was consumed by the 2026-11-26 final test (memory note `morgan-stanley-vegso-teszt-2026-11`). Nothing here is a clean out-of-sample test or a basis for selection. The file `informational_test.csv` must not be used to change X, its lags or any rule.

9.3 The test file has no line items, so T2–T5 cannot be scored there. This is a limitation, not a result.

## 10. Validation (code checks, not results)

10.1 Recompute F's NIR and PPNR at all 20 training origins and compare with `alfred_control_forecasts.csv` (model "As-of credit and labor"). Tolerance 1e-6 bn.

10.2 Recompute the S1 (lag-1) equation for T1 and compare with `forecast_nir_from_gdp(...)$Forecasts[["Hamilton"]]` at each origin. Tolerance 1e-8.

10.3 Check the PPNR plug-in identity (section 4.2) by comparing a candidate's PPNR with a direct recomputation from `precompute` using that candidate's NIR, if feasible; otherwise verify the cost formula term by term.

10.4 Check that PPNR identity II − IE + NIR − NIE holds in the training file.

Any failed validation stops the run. The fix is recorded in `HAMILTON_GAP.md`, not patched silently.

## 11. Known limitations, stated before results

- 20 origins overlap heavily (28 distinct target quarters). Counts of origins improved are not independent.
- Equity future returns are zero (the frozen convention). The equity channel is therefore not forecast, which affects the equity regime and NIR bias.
- Lead-1 and later gaps are projections from an AR(2) on GDP growth. Their information content may be mostly the trend extrapolation, not new data.
- The gap is a single regressor in a 32-quarter window; estimated effects are uncertain.
- The ratio targets use realized assets (section 3.4); their dollar results are optimistic.
