# Morgan Stanley PPNR forecasts for quarters 7–9

## What we tested

We kept the same 20 rolling training origins (2017 Q2–2022 Q1) and 32-quarter estimation windows. All scored quarters end by 2024 Q2. The main score gives equal weight to the forecasts at horizons 7, 8 and 9. We also report horizon 9 on its own.

- **Rates:** flat, anchored AR(1), damped recent trend, a five-year yield curve anchor, and the average of the curve and trend paths. The previous unbounded AR(1) is a rate-only reference. The curve anchor projects the 3-month rate toward the observed five-year yield minus its typical spread over the 3-month rate in the same estimation window. This is a forecasting rule, not an observed market forward rate.
- **Banks:** eight interest expense and five interest income formulas. The funding exposure is the 3-month rate times repos, other borrowed money and interest-bearing deposits. The lending exposure uses loans, reverse repos and U.S. interest-bearing balances. Projected balance-sheet volumes are flat throughout, and BBB uses its origin spread to the projected 3-month rate.
- **Controlled comparisons:** first change interest expense alone. Then change both interest components using the same rate path. Non-interest components repeat their last observed values in both comparisons.
- **Selection:** rank by PPNR MAPE at horizons 7–9, requiring interest expense dollar MAE no worse than repeating its last value and interest income MAE no more than 10% higher. Fits with explosive outcome lags, invalid gross forecast levels or negative slopes in the origin-anchored change models are ineligible. Estimation took 280 fits per run (20 rate, 160 expense, 100 income), with 240 assemblies scored per selection sample from the existing fits.

## Results

| Forecast comparison | H7–H9 PPNR MAPE | H9 PPNR MAPE | H7–H9 interest expense MAE |
|---|---:|---:|---:|
| All origins: repeat last PPNR | 36.03% | 33.68% | $4.26bn |
| All origins: best expense-only candidate | 24.85% | 23.46% | $3.77bn |
| All origins: best paired candidate | 26.83% | 23.84% | $4.02bn |
| Later origins: repeat last PPNR | 46.67% | 42.87% | $8.61bn |
| Later origins: expense-only model fixed early | 46.67% | 42.87% | $8.61bn |
| Later origins: paired model fixed early | 46.79% | 43.01% | $8.64bn |

The all-origin expense-only winner uses the curve-anchor rate path and the level regression of interest expense on funding exposure. Its apparent improvement comes from the same training origins used to choose it. The stricter comparison chose the formulas from five early origins with complete nine-quarter outcomes by 2020 Q3, then froze the choices for the seven later origins. Coefficients were still refit at each origin using only its history. The early expense-only winner uses changes in funding exposure and a flat rate path. Since projected funding volumes are also flat, the exposure is unchanged and the forecast stays exactly at the last observed interest expense. The paired challenger is slightly worse than the PPNR benchmark on those later origins.

For the 3-month rate at horizons 7–9, anchored AR(1) had **2.26 percentage points** of rate MAE, followed by the curve anchor at **2.30**, flat rates at **2.49**, and the unbounded AR(1) at **4.36**. The curve anchor gave the lowest PPNR error among expense-only candidates even though anchored AR(1) had slightly lower rate error. None of these paths anticipated the magnitude of the rate hikes. From 2022 Q1, the curve anchor gave 0.91% for 2024 Q2 versus 5.20% observed. Actual interest expense in that quarter was $11.46bn, versus $2.05bn from the all-origin expense challenger.

A sensitivity also screened out assemblies whose net interest income dollar MAE was more than 10% above its last-value benchmark. It did not change either early-fixed choice. Forecasting gross interest lines better does not automatically improve their difference, so track net interest income alongside total PPNR in future experiments.

## What carries forward

Keep last observed PPNR as the benchmark and keep the simple rate-times-funding model as a challenger. The controlled check did not show a repeatable gain at quarters 7–9. In a future Fed scenario run, supply the common official rates rather than asking a univariate model to predict the stress path. Disclose assumptions about the balance-sheet volumes and monitor both gross and net interest lines. This run did not read, score, or change the historical holdout.

## Reproduce

Run `Rscript --vanilla Run_PPNR_late_horizons.R` from the project root. Source `Plot_PPNR_late_horizons.R` in RStudio to reproduce the figure. See the [rate scores](rate_scores.csv), [quarter-by-quarter scores](scores_by_horizon.csv), [formulas](model_formulas.csv), [selected models](selected_models.csv) and [net interest sensitivity](net_interest_guard_sensitivity.csv).

