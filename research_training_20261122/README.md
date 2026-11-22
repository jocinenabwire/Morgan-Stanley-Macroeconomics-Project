# Morgan Stanley PPNR | Cycle and repricing research

The strongest new challenger on pooled training error is a **50/50 average of two GDP-gap non-interest revenue forecasts**, paired with carried-forward gross interest lines and the existing compact non-interest expense equation. It scored **20.99%** across all 20 origins versus **28.69%** for last observed PPNR and **28.35%** for the prior repeat-interest hybrid. At leads 7–9, the three scores were **20.62%**, **36.03%** and **32.51%**. Keep it as a training challenger. The presentation uses the previously evaluated models.

[Follow-up experiments](followup/README.md) extend the comparisons to archived macro vintages, a damped margin and a cost bridge. The fixed candidate in that folder scores **19.16%** across the 20 training origins. It has a saved nine-quarter forecast from 2024 Q2 and awaits final holdout evaluation.

## Comparable results

All MAPE values cover horizons 1–9 unless otherwise marked. MAE is the average quarterly dollar error in USD billions.

| PPNR forecast | All 20 MAPE | All 20 MAE | All 20 Q7–9 MAPE | Later seven MAPE | Later seven MAE |
|---|---:|---:|---:|---:|---:|
| Last observed PPNR | 28.69% | $1.018bn | 36.03% | 34.20% | $1.106bn |
| Prior repeat-interest hybrid | 28.35% | $0.984bn | 32.51% | 23.66% | $0.782bn |
| Frozen credit-and-labor revenue | 22.03% | $0.828bn | 21.03% | 22.60% | $0.896bn |
| Published projected 2% GDP-gap change | 22.82% | $0.817bn | 23.39% | 25.86% | $0.990bn |
| Hamilton-style GDP gap | 21.66% | $0.816bn | 21.97% | 20.98% | $0.857bn |
| **Average of the two GDP-gap forecasts** | **20.99%** | **$0.767bn** | **20.62%** | **22.11%** | **$0.881bn** |

The five revenue variants hold both interest lines and the compact expense equation fixed. The forecast average improves on both earlier references across all 20 origins under both MAPE and dollar MAE. On the later seven, it improves on both references by MAPE, while the old hybrid still has lower dollar MAE. Non-interest revenue MAPE is 11.00% across all 20 and 9.57% across the later seven. Its average absolute Q1-to-Q9 movement is $0.45bn across the later seven, up from $0.17bn for the prior hybrid and below $1.20bn for actual revenue. It gets that direction right in three of seven starts. The Hamilton-only forecast moves $0.72bn on average and also gets three of seven right.

The first five complete paths were available by the first of the later seven origins. A retrospective check ranking this fixed shortlist by those five paths favors the Hamilton model with 25% weight on dynamically projected net interest. That candidate scores **21.58%** at the later starts versus **34.20%** for repeat-last. The 50/50 forecast average was motivated by this research on an already explored training window. Overlapping paths share outcomes. These results support a candidate for a future fixed-model evaluation.

[PPNR by horizon](training_ppnr_by_horizon.png) · [Later-origin revenue paths](later_training_revenue_paths.png) · [Chronological check](chronological_selection.csv)

## What each experiment added

**GDP gap.** The Hamilton-style filter estimates log real GDP from its eighth through eleventh quarterly lags. Each historical residual uses an expanding regression ending before that observation. At a forecast origin, GDP observations end one quarter earlier and an AR(2) on real GDP growth nowcasts and projects the levels. The model then derives the future gap with the origin's frozen detrending coefficients. The published comparison projects the year-on-year change in its gap around a 2% long-run growth path. Both enter the credit, vacancies and financial-wages NIR equation and retain the forecast's 50/50 blend with its eight-quarter mean. An asymmetric regressor that adds a separate slope when GDP growth falls below 2% performed poorly. Its PPNR MAPE was 44.29%. This comparison uses revised GDP observations. One-sided filtering deals with the timing of calculation, while a full real-time check would need original data vintages. [Hamilton detrending paper](https://www.nber.org/papers/w23429) · [Orphanides and van Norden on real-time gaps](https://www.federalreserve.gov/econres/feds/the-reliability-of-output-gap-estimates-in-real-time.htm)

**Interest expense and rate regimes.** The two gross equations fit annualized interest income over assets and interest expense over liabilities. They predict ratios from a lag, the three-month Treasury rate and the 10-year minus three-month spread. The regime variant also uses the trailing four-quarter short-rate move scaled to saturate at ±50 bp. Regime values beyond the origin are derived from the projected path. This is an observed-state specification. The tested short rate moves toward 2.5% at a fixed speed, as a historical sensitivity. Its all-origin MAE is 1.36 percentage points versus 1.56 for the flat rate. With the same GDP-revenue and CRE blocks, adding either gross-interest model raises PPNR MAPE by about 0.9 points from 22.82%. Gross quarterly II and IE MAE both fall, while net interest MAE rises from $0.368bn to about $0.456bn. With a +100 bp scenario shift and unchanged curve slope and balances, the common-response model raises mean Q1 interest income by $0.99bn and expense by $0.59bn. At Q9 the increases are $1.37bn and $1.69bn. This is a model sensitivity with projected rates and exposures held to the stated assumptions. It is useful for scenario diagnostics while repeat-last remains the historical net-interest challenger. [Dias and Scott on bank funding betas](https://www.federalreserve.gov/econres/feds/monetary-policy-and-bank-funding-costs.htm)

**Commercial real estate.** We forecast the Fed's commercial property price index using flat, historical drift, autoregressive growth, projected nominal-GDP growth, and a lagged nominal-GDP/term-spread-change model. In the nominal-GDP version CRE grows with projected nominal GDP. This adapts the benchmark relation in the Fed's later macro documentation. The simpler AR(1) in CRE growth gives 4.74% index MAPE versus 6.26% for a flat index. Replacing flat CRE with the AR path in the compact expense equation reduces expense MAPE from 10.01% to 8.98%. Total PPNR MAPE shifts from 22.82% to 22.79% and dollar MAE rises from $0.817bn to $0.832bn. A better CRE path adds useful expense information with little aggregate forecasting gain in this specification. [Federal Reserve macro documentation, §M](https://www.federalreserve.gov/supervisionreg/files/fall-2026-macroeconomic-model-description.pdf#page=46) · [CRE and rate sensitivity chart](cre_and_rate_sensitivity.png)

**Trading, fees and compensation.** The Fed approach motivates scaling trading revenue by trading assets and estimating separate fee and compensation channels. The trading model improves all-origin dollar MAE from $0.86bn for carry-forward trading to $0.65bn. Projected fees using GDP and equities and the related compensation model both lose to their carry-forward benchmarks. The combined split model scores 49.76% PPNR MAPE. The next data improvement would be a consistent deal-volume or AUM measure for the fee grouping. This experiment used the two reported Y-9C lines as a proxy. [Fed 2025 PPNR methodology](https://www.federalreserve.gov/publications/2025-june-supervisory-stress-test-methodology-descriptions-supervisory-models.htm)

## Reproduce

Run from the repository root. The checked-in inputs are the same training data used in the original replay.

```sh
Rscript --vanilla research_training_20261122/run_cycle_and_repricing.R
Rscript --vanilla research_training_20261122/plot_training_results.R
```

The run includes 793 regression fits, counting auxiliary, repeated shock and forecasting fits. Both scripts use base R. The run asserts 62 quarterly observations ending 2024 Q2 and exactly 20 common origins. It also reproduces the archived frozen NIR path and the compact expense path before comparing new forecasts. [All model scores](scores.csv) · [Horizon scores](scores_by_horizon.csv) · [Origin forecasts](forecasts.csv) · [Model rate sensitivities](interest_rate_sensitivities.csv)

A clean copy containing only the 11 required training input files reproduced six CSVs byte for byte. Perturbing the firm outcomes, balance sheet and macro observations after 2022 Q1 changed scoring outcomes and left all 31,680 forecast rows unchanged. The accounting identity reconciled across the combined paths.
