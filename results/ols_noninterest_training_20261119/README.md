# Preliminary restricted-pool non-interest OLS search

This was a preliminary run on a restricted, hand-selected predictor pool. It is not an exhaustive search of all available macroeconomic and Y-9C balance-sheet variables. The broad training-only stationarity screen is now complete, but this model ranking remains preliminary until the full-series candidate pool is reviewed and re-evaluated.

The search uses the approved Y-9C training outcomes through 2024 Q2.
The final holdout was not loaded. Forecast horizon is nine quarters and the fixed rolling window is 32 quarters.
Each response is searched in first-difference and percent log-difference form; forecasts are reconstructed to component levels.
Candidate formulas contain 0–6 predictors including an optional transformed target lag. Zero predictors is the intercept-only baseline.
The balance-sheet pool is intentionally narrow: NIR uses changes/growth rates of total assets and trading assets plus the change in loans; NIE uses changes/growth rates of total assets, total liabilities and trading liabilities. Non-stationary balance-sheet levels are excluded. When both the first difference and log growth passed the ADF/KPSS screen, they are separate, mutually exclusive candidate forms.
Macro candidates include the 3-month, 10-year and BBB yield levels and their screened quarterly changes. Non-stationary/inconclusive macro levels are retained as OLS forecasting candidates by user decision; this does not establish cointegration and limits coefficient inference.
balance_sheet_incremental_comparison.csv pairs each model containing balance-sheet information with the same formula after those terms are removed.
Mean_Training_R_Squared and Mean_Training_Adjusted_R_Squared summarize in-sample fit within the rolling 32-quarter estimation windows; they are not forecast-accuracy measures.
progress.log reports candidate-model completion percentages within each target and response transformation.
For the ten best models per target and response transform, top10_full_training_diagnostics.csv records coefficients and fit statistics; top10_full_training_residual_tests.csv reports Breusch-Pagan heteroskedasticity, order-4 Breusch-Godfrey serial-correlation and Shapiro-Wilk residual checks.
Residual-test p-values are descriptive and post-selection. They should inform review of the selected specifications, not be interpreted as causal evidence or as a predictor-level screening test.
VIF is flagged for review, not used to silently remove candidates.
Future macro and balance-sheet predictors inside the training validation paths are realized values; scores are conditional, not real-time forecasts.
NIR means non-interest income; NIE means non-interest expense. NII means net interest income (II minus IE).

Files: candidate_specifications.csv, all_ols_model_results.csv, top50_by_target_and_transform.csv, balance_sheet_incremental_comparison.csv, top10_full_training_diagnostics.csv, top10_full_training_residual_tests.csv, run_metadata.csv and progress.log.
