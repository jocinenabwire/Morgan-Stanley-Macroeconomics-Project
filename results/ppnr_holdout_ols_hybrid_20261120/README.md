# OLS, VAR, and mixed-component PPNR holdout comparison

Test period: 2024 Q3–2026 Q3 (one nine-quarter origin at 2024 Q2). The earlier holdout script ran the selected VAR systems only; it did not fit or forecast OLS.

For OLS, future same-quarter macro and balance-sheet predictors are unknown at the 2024 Q2 origin. This run forecasts each selected OLS input path using either an AR(1) fitted to the last 32 training observations or a last-value path. OLS outcome lags are forecast recursively. The existing II origin-only models retain their approved lagged-input timing: the latest known source values are used at horizon 1 and projected paths thereafter.

The VAR forecasts are unchanged from the previously saved test run. No test-period predictor or outcome is used to generate OLS forecasts. Test outcomes are used only after forecasting for evaluation.

All 16 component-level choices (OLS or VAR for each of II, IE, NIR, and NIE) were scored for three II model sets and two predictor-path methods. The lowest-MAPE mixture is selected on these same nine holdout outcomes. It is an exploratory winner and must not be reported as an independent validated forecast. Once model/path selection uses this holdout, it is no longer untouched for further claims.

The OLS component models for IE, NIR, and NIE were selected in prior training searches that used realized future predictors within their rolling validation. Their saved training MAPE scores therefore do not represent ex-ante accuracy. This run addresses test-time information availability by projecting predictors, but does not retroactively remove that training-selection optimism.

Saved VAR-only PPNR MAPE reproduced: 40.827%.
Lowest holdout-ranked mixture: Conditional_Champion__AR1__OLS_VAR_OLS_OLS; PPNR MAPE 7.231%; MAE $0.426bn; quarters within 25%: 9/9.
Best mixture with an II OLS candidate whose training rolling VIF is at most 5: VIF5_Alternative__AR1__OLS_VAR_OLS_VAR; PPNR MAPE 17.799%; MAE $1.126bn; quarters within 25%: 7/9.
The unconstrained II training winner is NEAR_0233 (W32 rolling MAPE 8.664%; max rolling VIF 611.9). The lower-VIF alternative is NEAR_0242 (W32 rolling MAPE 12.194%; max rolling VIF 4.59).

Files: component_ols_var_holdout_forecasts.csv; component_model_holdout_mape.csv; all_ols_var_ppnr_component_mixes.csv; all_ols_var_ppnr_mix_forecasts_by_quarter.csv; key_ppnr_comparisons.csv; lowest_holdout_mape_mix_by_quarter.csv; ppnr_ols_var_hybrid_holdout.png.
