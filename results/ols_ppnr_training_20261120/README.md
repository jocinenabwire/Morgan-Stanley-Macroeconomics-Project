# Training-only four-component OLS PPNR assembly

This review output combines the selected OLS forecasts for II, IE, NIR and NIE, then computes PPNR as II - IE + NIR - NIE.

## Scope and method

- Y-9C outcome inputs are limited to 2009 Q1–2024 Q2. The holdout period was not loaded or used.
- Forecast window: 32 quarters; horizon: 9 quarters; shared origins: 2017 Q2–2022 Q1 (20 origins).
- Each origin contributes nine overlapping forecast errors with equal weight.
- The component MAPE champions are selected from their prior training-only searches. The alternative scenario replaces II and IE with their best candidates whose maximum rolling VIF is at most 5; NIR and NIE are unchanged.
- Non-interest OLS candidate formulas and forecasts were rebuilt from current Fed Actual and Y-9C balance sources; reproduced component MAPE/MAE match the saved search scores.
- IE stored search scores included 21 origins; the composite uses only the shared 20 origins. Its common-origin scores are recomputed in the forecast file.
- The saved `selection_expense.csv` panel does not contain the derived `Rate_Repos_Change` field used by the VIF-screened IE candidate. For this calculation only, that field was rebuilt from training-period 3-month Treasury rates and Y-9C repos, including the Q1-to-Q2 difference. The source panel and model scripts were not changed.
- The `selection_data.csv` predictor rows used by II match the preceding quarter's macro and balance-sheet values in all checked 61 quarters. IE uses same-quarter predictors; the NIR/NIE search also used same-quarter realized future paths. These conditional inputs differ across components and are not a consistent ex-ante information set.
- Therefore these PPNR scores are a training-only conditional backtest summary, not independent test performance or a live forecast evaluation. Component selection and scoring use overlapping training origins, so results are optimistic after selection.
- Full-training residual diagnostics are post-selection diagnostics. Significant Breusch-Godfrey/Breusch-Pagan findings are warnings for inference/specification; they do not mechanically invalidate the rolling point-error calculation.
- `noninterest_ols_vs_var_training.csv` compares NIR/NIE component scores on the same 20 origins, but conditional OLS has realized future predictors while VAR forecasts its system; treat this as a descriptive comparison, not a fair information-set contest.
- This output does not compare complete VAR PPNR against OLS PPNR; that comparison remains deferred.

## Files

- `ols_ppnr_component_forecasts_training_only.csv`: all 180 origin-horizon cells under both OLS scenarios.
- `ols_ppnr_training_summary.csv`: overall and horizon-specific MAPE, MAE, RMSE and share of forecasts within 25%.
- `selected_component_models.csv`: selected formulas, saved search scores, shared-origin scores and VIF.
- `full_training_residual_diagnostics.csv`: descriptive full-training checks for selected specifications.
- `noninterest_ols_vs_var_training.csv`: training-only component comparison of non-interest OLS and feasible VAR forecasts.

Actual PPNR was verified against the accounting identity with maximum floating-point difference below 1e-10 billion.
