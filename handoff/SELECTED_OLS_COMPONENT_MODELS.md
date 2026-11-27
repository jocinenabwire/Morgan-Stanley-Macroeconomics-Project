# User-selected OLS component models

**Decision recorded:** 2026-11-20  
**Status:** User-selected specifications for the component models. This records the choices; it does not change or refit the R code.

## Selected models

| Component | Target transform | Selected predictors |
|---|---|---|
| Interest income (II) | Level | `II_lag + Rate_3M + Loans + Reverse_Repos + Balances_Growth` |
| Interest expense (IE) | Level | `IE_lag + Repos + Subordinated_Debt + Trading_Liabilities + BBB_Yield + Rate_Borrowing` |
| Non-interest income (NIR; called NII by the user here) | First difference | `Macro_Real_disposable_income_growth_Level + Balance_Reverse_repos_Difference + Macro_Dow_Jones_Total_Stock_Market_Index_Level_LogGrowth + Macro_5_year_Treasury_yield_Difference + Macro_CPI_inflation_rate_Difference + Balance_Interest_bearing_balances_foreign_LogGrowth` |
| Non-interest expense (NIE) | First difference | `Balance_Loans_held_for_investment_Difference + Balance_Trading_assets_Difference + Macro_Commercial_Real_Estate_Price_Index_Level_Difference + Balance_Interest_bearing_balances_foreign_Difference + NIE_Difference_Lag` |

The non-interest-income result files use **NIR** for non-interest income; in the repository, **NII** means net interest income.

## Existing training backtest reference for the newly selected models

The NIR and NIE specifications above match these rows in `results/ols_noninterest_all_variables_20261119/top50_by_target_and_transform.csv`:

| Component | Candidate ID | Training MAPE | Training MAE (billions) | Max rolling VIF |
|---|---|---:|---:|---:|
| NIR (user's NII) | `Stage2_0to6_shortlist25_NIR_Difference_0085795` | 6.846720% | 0.669288 | 1.696809 |
| NIE | `Stage2_0to6_shortlist25_NIE_Difference_0016504` | 4.834905% | 0.435011 | 1.427316 |

These are training-only W32 results averaged over 20 rolling origins and nine forecast horizons. The non-interest OLS validation used realized future macro and balance-sheet predictors within each training-period horizon, so the scores are **conditional backtest results**, not ex-ante forecast scores. The holdout/test set was not used.

Full model scores are in `results/ols_noninterest_all_variables_20261119/all_ols_model_results.csv`; candidate definitions are in `results/ols_noninterest_all_variables_20261119/stage2_0to6_candidate_specifications.csv`.
