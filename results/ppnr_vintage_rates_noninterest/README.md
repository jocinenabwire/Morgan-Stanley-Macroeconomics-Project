# Morgan Stanley PPNR | Vintage rates and the non-interest block

For the historical forecast, keep the anchored rate path and carry forward the preceding four-quarter averages of non-interest income and expense. That candidate delivered 24.64% pooled nine-quarter MAPE, compared with 28.69% for last observed PPNR. The strongest late-horizon result in this experiment was 27.07%, still above 25%. For the stress presentation, show the separate trading, fee and compensation equations as a sensitivity to the way non-interest losses were modeled.

## 1. Interest rates available at each forecast origin

The Federal Reserve Bank of Philadelphia's Survey of Professional Forecasters (SPF) provides median quarterly forecasts of both the three-month Treasury bill rate and the ten-year bond rate. The preserved extract has the 20 surveys corresponding to 2017 Q2–2022 Q1. The release date of each was checked against its quarter-end. The survey gives direct future quarterly forecasts for horizons 1–4. For horizons 5–9 the annual extension uses the median for the target calendar year from the same release. The splice instead continues the short-rate forecast from the fourth survey quarter toward the origin's trailing eight-quarter mean, using the previous model's autoregressive estimate. [SPF Treasury bill data](https://www.philadelphiafed.org/surveys-and-data/tbill) · [SPF Treasury bond data](https://www.philadelphiafed.org/surveys-and-data/tbond) · [SPF documentation](https://www.philadelphiafed.org/-/media/frbp/assets/surveys-and-data/survey-of-professional-forecasters/spf-documentation.pdf?la=en)

The PPNR comparison changes only the rate path. It holds fixed the non-interest block from the previous experiment and keeps the same financing equations and balance-sheet assumptions. In the short-only variants the yield curve moves in parallel. The joint SPF variant takes the term spread from the two published Treasury medians. The credit spread and VIX remain at the origin for these survey variants. The SPF is genuinely dated. The company and other historical macro inputs continue to follow the project's quarter-end convention, so the entire backtest is pseudo-real-time rather than reconstructed from all as-published company statements.

| Rate path | Short-rate MAE Q1–4, pp | Short-rate MAE Q7–9, pp | PPNR MAPE Q1–9 | PPNR MAPE Q7–9 |
|---|---:|---:|---:|---:|
| Flat | 0.751 | 2.487 | 27.16% | 30.87% |
| Anchored | 0.877 | 2.265 | **26.04%** | **29.15%** |
| SPF bills, annual extension | 0.685 | 2.512 | 28.83% | 33.71% |
| SPF bills and bonds, annual extension | 0.685 | 2.512 | 29.07% | 33.55% |
| SPF bills first four quarters, anchored tail | 0.685 | 2.324 | 27.89% | 31.25% |

The splice had the lowest pooled short-rate MAE (1.465 pp versus 1.554 pp for anchored). Both the short-bill-only annual extension and the joint survey path slightly improved the mean dollar error of total interest expense ($2.46bn versus $2.48bn). They also raised the dollar error of net interest income and PPNR. A better short-rate path is insufficient on its own to deliver a better PPNR forecast with these equations.

[Release-by-release forecasts and realized rates](rate_path_predictions.csv) · [Full rate and PPNR scores](rate_path_scores.csv)

## 2. Non-interest income and expense

All comparisons use the same 20 trained net interest paths based on the anchored Treasury rate, so the changes below isolate non-interest. Forecasts are nine quarters from each origin. Each regression uses up to 32 quarters with 30 and 31 observations for the first two trading fits because the rolling baseline requires an initial four observations.

- **Four-quarter mean.** Keep income and expense at their own trailing averages through all nine quarters. This removes single-quarter jumps from the starting point.
- **Split model.** Trading revenue (A220) moves around its recent four-quarter mean with equity returns and the log VIX relative to recent history. Combined reported advisory, underwriting and brokerage fees (C888 and C886) move with the equity index level. Their equity elasticity is fitted to changes and constrained between zero and one. Remaining income uses its own four-quarter mean.
- **Split expense.** Compensation (4135) starts from its recent mean and responds to the model's own projected revenue relative to recent average revenue. The payout response is estimated on quarterly changes and constrained between zero and one. Non-compensation expense is total reported expense less compensation and is held at its trailing mean. This includes reported charges outside the named premises and other-operating-expense lines. The model uses no future observed company values.

The fee line follows the Y-9C labels. These data cannot identify pure deal fees or assets-under-management fees within the line. The estimated signs are associations. [FR Y-9C form and instructions](https://www.federalreserve.gov/apps/reportingforms/Report/Index/FR_Y-9C) · [Fed models by PPNR component](https://www.federalreserve.gov/publications/2025-june-supervisory-stress-test-methodology-descriptions-supervisory-models.htm)

| Forecast | Q1–9 PPNR MAPE | Q7–9 PPNR MAPE | Early five origins | Later seven origins |
|---|---:|---:|---:|---:|
| Repeat last PPNR | 28.69% | 36.03% | 19.03% | 34.20% |
| Previous half-size non-interest changes | 26.04% | 29.15% | 24.63% | **22.78%** |
| Four-quarter non-interest averages | **24.64%** | 27.69% | **15.73%** | 26.38% |
| Separate trading, fees and compensation | 24.77% | **27.07%** | 16.28% | 26.65% |

Neither of the new non-interest approaches dominated the prior model on component accuracy. Pooled non-interest income and expense MAE were $1.55bn and $0.91bn for the prior model, $1.55bn and $1.04bn for the trailing average, and $1.55bn and $1.04bn for the split model. Aggregate improvement can reflect offsetting component errors. Stable-quarter predictions use flat historical market inputs for the historical predictive comparison.

For the historical drawdown check, the eight distinct target quarters are those with reported scenario-file VIX at or above 35 or a quarterly equity drop of at least 10%. There are 63 overlapping forecasts on those dates. With projected inputs, PPNR MAPE was 31.39% for last PPNR, 30.52% for four-quarter averages, and 29.76% for the split. Giving the split model realized training market inputs increased drawdown PPNR MAPE to 49.72%, with net interest paths still held fixed. The trading coefficient on equity returns changed sign across origins, which argues against reading the stress trading response as a stable estimate.

[Training chart](training_rates_and_ppnr.png) · [Non-interest component and PPNR scores](noninterest_scores.csv) · [Rolling coefficients](noninterest_coefficients.csv)

## 3. What changed in the Fed adverse projection

The test holds the gross and net interest paths fixed and swaps only the two non-interest equations. Both models use the same official scenario, its baseline and the existing flat 2024 Q3–Q4 bridge. The baseline and severely adverse figures are nine-quarter totals in USD billions.

| Model | Baseline PPNR | Severe adverse PPNR | Baseline to adverse change |
|---|---:|---:|---:|
| Previous compact model | 30.20 | 12.93 | −17.27 |
| Separate trading, fees and compensation | 33.04 | 27.48 | −5.56 |

The compact model lost $13.14bn of non-interest revenue and added $2.40bn in expense. The split model instead projects $10.05bn less in fees, partly offset by $2.98bn more in trading revenue and $3.24bn lower compensation. Net interest income falls by $1.73bn in either model. Fixed non-compensation expense and the model's positive trading response under this particular path are material assumptions.

The resulting $27.48bn is close to the Fed's published $27.0bn. It was produced with no fit to that total. The split model's poor performance with realized inputs in past drawdowns and the Fed's different data and components make this a scenario sensitivity, with the historical forecast judged separately. [Scenario chart](scenario_noninterest_comparison.png) · [Exact attribution](scenario_attribution.csv) · [Fed Morgan Stanley result, Table A.13](https://www.federalreserve.gov/publications/2025-june-dodd-frank-act-stress-test-appendix-a.htm)

## Reproduction

From the project root in RStudio:

```r
source("Run_PPNR_presentation_candidates.R")
source("Run_PPNR_vintage_rates_noninterest.R")
source("Plot_PPNR_vintage_rates_noninterest.R")
```

The SPF source extract in `data_splits/spf_training/spf_treasury_vintages.csv` includes only the twenty relevant vintage rows. To rebuild it, save the [bill workbook](https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/survey-of-professional-forecasters/data-files/files/Median_TBILL_Level.xlsx), [bond workbook](https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/survey-of-professional-forecasters/data-files/files/Median_TBOND_Level.xlsx) and [release calendar](https://www.philadelphiafed.org/-/media/frbp/assets/surveys-and-data/survey-of-professional-forecasters/spf-release-dates.txt) in one directory as `TBILL.xlsx`, `TBOND.xlsx` and `release_dates.txt`. Run `Rscript --vanilla Prepare_PPNR_spf_training.R <directory>` with `readxl` installed.

The forecast script ran 9,734 fits, of which 9,651 were shared repricing, 20 were rate splice estimates, and 63 were non-interest estimates. All CSV outputs were independently reproduced with historical files physically truncated at 2024 Q2. The 2025 Fed inputs are prescribed paths.
