# OLS predictor timing and the selected training backtest

## What changed

The fitting panel for the four-component OLS search already lags each explanatory variable by one quarter. The old forecast builder read the same panel as if it contained source-quarter observations. At origin (t), the first forecast then received the level from (t-1), and its difference and log-growth predictors were zero because the starting value was used twice.

The shared path builder now reads unlagged source values separately. It anchors the path at (t-1) and (t), then projects future values using the last 32 available source observations. For a predictor lagged by one quarter, the forecast for (t+1) uses the level at (t) or the change from (t-1) to (t). For a same-quarter predictor it uses a projected (t+1) value or its change from (t). Interactions are built from their constituent level paths. An outcome lag uses the actual transformed response at the origin and the model's own forecast after that.

Example: at origin 2017 Q2, the forecast for 2017 Q3 uses the 2017 Q2 10-year Treasury yield of 2.3% for a lagged yield term. Its lagged quarterly change is −0.2 percentage points, from 2.5% to 2.3%.

## Reproduce the selected comparison

From the project root, run `Rscript --vanilla Run_selected_OLS_training.R`, or source the script from RStudio. It uses base R and the committed FR Y-9C and Fed historical inputs.

The four formulas are fixed below. The predictor timing preserves the specification of each original fit. The broad search uses lagged inputs for all components and is a separate exercise.

| Component | Response | Timing of external inputs | Fixed formula terms |
|---|---|---|---|
| II | Level | One-quarter lag | `II_lag + Rate_3M + Loans + Reverse_Repos + Balances_Growth` |
| IE | Level | Same quarter | `IE_lag + Repos + Subordinated_Debt + Trading_Liabilities + BBB_Yield + Rate_Borrowing` |
| NIR | First difference | Same quarter | `Macro_Real_disposable_income_growth_Level + Balance_Reverse_repos_Difference + Macro_Dow_Jones_Total_Stock_Market_Index_Level_LogGrowth + Macro_5_year_Treasury_yield_Difference + Macro_CPI_inflation_rate_Difference + Balance_Interest_bearing_balances_foreign_LogGrowth` |
| NIE | First difference | Same quarter | `Balance_Loans_held_for_investment_Difference + Balance_Trading_assets_Difference + Macro_Commercial_Real_Estate_Price_Index_Level_Difference + Balance_Interest_bearing_balances_foreign_Difference + NIE_Difference_Lag` |

`Balances_Growth` is 100 times the log difference of U.S. interest-bearing balances. `Rate_Borrowing` is the 3-month Treasury rate multiplied by other borrowed money. NIR means non-interest income. Net interest income is II minus IE.

Each fit uses 32 quarters. The same 20 rolling origins (2017 Q2–2022 Q1) each forecast the next nine quarters. Each origin-horizon error has equal weight. Outcomes and source inputs are limited to the training period ending 2024 Q2. Forecasts are reconstructed in dollar levels before computing PPNR as II − IE + NIR − NIE. The benchmark repeats the PPNR observed at the origin for all nine horizons.

| Method | PPNR MAPE across H1–H9 | PPNR MAPE at H9 | PPNR MAE |
|---|---:|---:|---:|
| Selected OLS, AR(1) predictor paths | 37.90% | 48.15% | $1.194bn |
| Selected OLS, last-value predictor paths | 71.16% | 122.43% | $2.550bn |
| Repeat last observed PPNR | 28.69% | 33.68% | $1.018bn |

The benchmark has lower training PPNR error than both OLS path variants. This comparison uses overlapping training origins. It does not score the holdout or apply a Fed scenario. AR(1) and last-value paths are separate fixed comparisons, with the same method applied across the four components within each comparison.

Outputs: [overall and component scores](results/selected_ols_training_timing_v2/scores.csv), [scores by horizon](results/selected_ols_training_timing_v2/scores_by_horizon.csv), and [forecast paths](results/selected_ols_training_timing_v2/rolling_forecasts.csv). Forecast level columns are in thousands of USD. The MAE score columns are in billions of USD.

## Scope of the fix

`Modeling_OLS_origin_only_all_components.R` now uses the shared path builder. The full search and its expanded second stage write to directories ending in `timing_v2`. For a future full rerun, run the corrected first stage before the expanded stage and summarizer, so the expanded shortlist is based on corrected forecasts. This commit reran the four fixed formulas only. The earlier search rankings remain historical results from the original timing.

The timing check matched every first-horizon feature to the corresponding lagged fitting-panel row across 75 features, 20 origins, and both predictor methods. Changing observations after an origin produced identical input forecasts at that origin.
