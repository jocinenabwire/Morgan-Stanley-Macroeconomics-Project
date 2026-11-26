# Pre-registration: NII-only swap test (Variant S) on the frozen four-component PPNR candidate

Written 2026-11-26, before any Variant S model was fitted or scored. Training data only: 2009 Q1 to 2024 Q2.

## 0. Scope and firewall

0.1 **One test, one variant.** Variant S is the only specification. It replaces the net-interest-income (NII) block of the frozen four-component candidate with the pre-registered NII ensemble D from `research_drivers_20261126/hypothesis_tests/PREREGISTRATION.md` (section 2). The NIR and NIE blocks are unchanged. No other NII model (A, B, C, V10) is swapped in alone, and nothing is tuned.

0.2 **Firewall (strict).** Only data through 2024 Q2 are used. Not opened: `Morgan_Stanley_PPNR_Quarterly_2009_2026.csv`, any `results/*holdout*` folder, any file with realised values after 2024 Q2, any Morgan Stanley material covering periods after 2024 Q2, and any post-2024 column (for example `Latest_USD_bn`). `research_training_20261122/followup/stability_forecasts.csv` is not opened; the Checkpoint 21 range is rebuilt from `alfred_control_forecasts.csv`, restricted to targets up to 2024 Q2.

0.3 **Origins and windows.** The 20 origins are 2017 Q2 ... 2022 Q1 (sample indices 34 to 53), as in the prior test. Each origin uses a 32-transition window (transitions o-31 ... o, lag row o-32), exactly as in the prior test. The final origin is 2024 Q2 (index 62), used only for the frozen-candidate forecast in step 3.

0.4 **Frozen candidate naming.** The candidate is called "As-of credit and labor" in `research_training_20261122/followup/alfred_control_forecasts.csv` and `alfred_control_scores.csv`, and "GDP, credit and labor vintages" in `frozen_macro_vintage_forecasts_2024Q2.csv`. These are the same specification (`alfred_control_forecasts.csv` maps them the same way in `estimate_error_bands.R`).

## 1. Definitions

1.1 **Frozen components.** At each origin o and lead h, the frozen candidate gives II_frozen, IE_frozen, NIR_frozen, NIE_frozen from `precompute()` in `research_training_20261122/followup/origin_model.R` with `origin_controls = quarterly_controls(o)`. NII_frozen = II_frozen - IE_frozen. PPNR_frozen = II_frozen - IE_frozen + NIR_frozen - NIE_frozen.

1.2 **Ensemble D (NII_S).** NII_S = NII from ensemble D exactly as defined and estimated in the prior test: an equal-weight average, in dollars, of
- A: VAR(1) on [Δr3, Δ(annualised NII/average assets)], dollars via the origin's average assets A_o;
- C: VAR(1) on [Δr3, Δslope, Δ(annualised NII/average assets)], dollars via A_o;
- V10: VAR(1) on [Δr10, Δ(annualised NII/average assets)], dollars via A_o.

The same 32-transition window, the same average-asset convention (A_1 = TA_1, as in the prior test's amendment), and the same rate treatment apply (each VAR forecasts its own rate path recursively; no archived SPF path). Every equation has an intercept.

1.3 **Variant S adjustment.** Δ = NII_S - NII_frozen, per origin and lead. Then
- II_S = II_frozen + Δ/2
- IE_S = IE_frozen - Δ/2
- NIR_S = NIR_frozen, NIE_S = NIE_frozen
- PPNR_S = PPNR_frozen + Δ

The accounting identity PPNR_S = II_S - IE_S + NIR_S - NIE_S must hold to floating-point precision, and NII_S = II_S - IE_S = NII_frozen + Δ.

## 2. Benchmarks and metrics

2.1 **Benchmarks.** PPNR_frozen (main benchmark, the frozen candidate). Repeat-last PPNR: PPNR_o, held constant over the nine leads. NII benchmarks: the damped margin inside the frozen candidate (NII_frozen) and repeat-last NII.

2.2 **Metrics.** For PPNR_S, PPNR_frozen and repeat-last PPNR, over origin x lead cells in each scope:
- pooled MAE and RMSE (USD bn);
- PPNR MAPE (percent);
- bias = mean(forecast - actual).

Scopes: all 20 origins with h1-9 (180 cells); all 20 with h1-4 (80); all 20 with h5-9 (100); all 20 with Q7-9 (60); later seven origins with h1-9 (63), where later seven = origins 2020 Q3 ... 2022 Q1 (indices 47 to 53); later seven with Q7-9 (21).

For NII (variant S's NII = ensemble D; benchmark = damped NII_frozen; plus repeat-last NII): pooled NII MAE, RMSE and bias on the same scopes.

2.3 **Paired by-origin comparisons.** For each origin, the origin-level MAE over the nine leads is computed for each model. Reported: wins (origins where S's origin-level MAE is strictly lower), the mean paired difference in origin-level MAE (S minus benchmark, USD bn), and the paired t-statistic on the 20 differences (df 19; |t| > 2.093 is "significant at 5%", uncorrected and descriptive because overlapping horizons make origins dependent). The same is reported for origin-level PPNR MAPE.

## 3. Procedure (in order)

1. Reproduce the frozen candidate's scores (MAPE 19.1557144742%, MAE 0.690385708155218 bn, from `alfred_control_scores.csv`) and the prior test's D NII forecasts (`forecasts_long.csv`, model NII_D). Report the maximum differences.
2. Build Variant S on the 20 origins. Score it. Apply the decision rule in section 4. Write `scores_pooled.csv`, `scores_by_origin.csv`, `scores_by_horizon.csv` and `decision.md`.
3. Final-origin frozen forecast (written whichever way the decision goes). Estimate D on the 32-transition window ending 2024 Q2, with data available at that origin. Take the "GDP, credit and labor vintages" rows of `frozen_macro_vintage_forecasts_2024Q2.csv`. Apply the same Δ adjustment, with NII_frozen = II - IE from that file. Write `frozen_variant_S_forecasts_2024Q2.csv` (Model, Date, II, IE, NIR, NIE, NII, PPNR; 9 rows, 2024 Q3 to 2026 Q3) and its cumulative totals. Write SHA-256 hashes of this file and of the original frozen file to `frozen_sha256.txt`. Verify that the original file's hash equals 0ef10b368c0bdb50338814c4880571d7fb581b89610861111d00b1f6dcdc63fd. Outcomes are not used in this step.
4. Empirical 80% range for Variant S's cumulative 9-quarter PPNR at 2024 Q2, by the Checkpoint 21 method (`estimate_error_bands.R`): half-width = the ceiling((n+1) x 0.8) order statistic of absolute residuals, with n = 20. The quarterly bands use per-lead residual sets; the cumulative band uses the 20 origin-level path-sum residuals. Also rebuild the frozen candidate's range with the same code as a check, against the archived $22.13bn to $38.34bn.

## 4. Decision rule (fixed now; applied mechanically)

Variant S replaces the frozen candidate for the final test **only if all three hold** on the training origins:

1. All-20 PPNR MAE (h1-9) lower than the frozen candidate's: 0.690385708 bn (saved value; the rounded value is 0.690 bn).
2. All-20 PPNR MAPE (h1-9) lower than the frozen candidate's: 19.1557144742% (saved value; the rounded value is 19.16%).
3. Later-seven Q7-9 PPNR MAPE not higher than the frozen candidate's: 20.4861337350553% (saved value; the rounded value is 20.49%).

Otherwise the frozen candidate stays. Where the saved and rounded thresholds give different outcomes, the saved (unrounded) values govern; the rounded outcome is also reported.

## 5. Explicit limitations declared in advance

- The rate treatment differs: the VARs forecast rates themselves, the frozen candidate uses the archived SPF path. This is inherited from the prior test and not corrected.
- Variant S is one pre-registered swap. Its training score is not a tuned optimum.
- The Δ split between II and IE (half each) is a presentation convention. It does not affect PPNR or any PPNR metric.
- The empirical range uses 20 overlapping calibration paths and is descriptive, not guaranteed coverage.
