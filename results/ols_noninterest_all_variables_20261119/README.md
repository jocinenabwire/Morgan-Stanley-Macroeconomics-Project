# All-source training-only non-interest OLS search

This run uses only Y-9C outcomes from 2009 Q1 through 2024 Q2. The final holdout file was not loaded.
The forecast horizon is nine quarters and the rolling estimation window is 32 quarters. Each target has 20 common training-only forecast origins.
Stage 1 exhaustively evaluates every valid 0-3 predictor formula from the full candidate pool. Stage 2 ranks predictors using only Stage 1 training-origin scores, keeps the best 25 terms for each target/response transform, and exhaustively evaluates every valid 0-6 formula from that shortlist.
The maximum of six terms includes the optional own-target transformed lag. There is no minimum; zero predictors is the intercept-only baseline.
The candidate pool is built from all 16 Fed Historic Domestic Actual macro series, all Y-9C balance-sheet series with enough history for W32/H9 evaluation, and six rate x balance-sheet interactions rebuilt from current source files.
All raw source levels are retained as OLS forecasting candidates by user decision. Screened changes are included when the level is non-stationary/inconclusive and the change is stationary/inconclusive. Positive-series log growth is included when supported by the screen and economically appropriate. VIX remains at level; Treasury-rate log growth is not used. Alternative forms of one source series cannot enter the same model.
Held-to-maturity securities has only 38 consecutive training observations and is excluded because W32/H9 requires at least 41. Y-9C outcome fields are not future predictors; the selected target's own transformed lag is optional.
Older selection-panel values are not loaded as independent data vintages. Their variable concepts are rebuilt from current Fed and Y-9C sources. An observed difference in overlapping macro values is documented in candidate_source_exclusions.csv.
Progress is written in batches. Each completed batch is checkpointed to a CSV so an interruption does not erase all prior model fits.
all_ols_model_results.csv contains every Stage 2 candidate result. stage1_0to3_all_model_results.csv contains every full-pool Stage 1 result.
Average_MAPE_pct and Average_MAE_Billions summarize all nine forecast quarters across 20 origins. Mean_Training_R_Squared and Mean_Training_Adjusted_R_Squared describe estimation fit, not forecast accuracy.
VIF is recorded for each model-origin fit as a collinearity review flag; it does not silently remove models. Breusch-Pagan, order-4 Breusch-Godfrey and Shapiro-Wilk checks are reported for the top ten final models per target/response transform and are descriptive post-selection checks.
Realized macro and balance-sheet values inside training validation paths are used, so results are conditional forecast comparisons, not real-time forecasts. The holdout remains reserved for later final evaluation.
NIR means non-interest income; NIE means non-interest expense. NII means net interest income (II minus IE).

Key files: training_candidate_pool.csv, candidate_source_exclusions.csv, candidate_count_preview.csv, stage1_0to3_candidate_specifications.csv, stage1_0to3_all_model_results.csv, stage2_training_only_predictor_shortlists.csv, stage2_0to6_candidate_specifications.csv, all_ols_model_results.csv, top50_by_target_and_transform.csv, balance_sheet_incremental_comparison.csv, residual diagnostics and run_metadata.csv.
