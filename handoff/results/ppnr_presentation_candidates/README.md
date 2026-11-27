# Morgan Stanley PPNR model review

Keep last observed PPNR as the forecasting benchmark. Develop the direct net interest income model further. For the Fed scenario, present faster short-rate repricing as an illustrative sensitivity alongside the one-factor and slower-repricing cases.

## Nine-quarter forecasts on training data

Every model uses the same 20 forecast origins from 2017 Q2 through 2022 Q1 and a 32-quarter estimation window. The later seven origins run from 2020 Q3 through 2022 Q1. Outcomes end in 2024 Q2. At each origin, the model takes subsequent own lags from its forecasts and keeps the balance sheet at its last observed level. Historical forecast paths either keep macro variables flat or move the Treasury and BBB yields by the same anchored short-rate change. The table shows the anchored path. Each horizon and origin has equal weight.

| Model | All 20 origins MAPE | All 20, Q7–9 MAPE | Early five MAPE | Later seven MAPE | Later seven, Q7–9 MAPE |
|---|---:|---:|---:|---:|---:|
| Repeat last PPNR | 28.69% | 36.03% | 19.03% | 34.20% | 46.67% |
| Direct net interest income AR | 26.44% | 30.01% | 23.51% | 20.61% | 22.52% |
| Direct net interest income with rates | 27.77% | 30.78% | 34.19% | 19.48% | 22.15% |
| Split funding, compact non-interest models | 32.43% | 33.42% | 44.37% | 24.53% | 27.01% |
| Previous Fed scenario specification | 75.12% | 107.41% | 49.17% | 105.91% | 175.38% |

The direct models forecast annualized net interest income divided by assets. The AR model uses the ratio's own past value. The macro version adds the three-month Treasury rate and the ten-year minus three-month spread. Gross interest income is implied by net interest income plus projected interest expense. The compact non-interest models forecast quarterly changes using the previous change and either the equity market return for income or the CRE price change for expense.

The selection rule required a candidate to beat last-value PPNR on both nine-quarter and Q7–9 MAPE at the first five origins. It also capped the increase in dollar MAE for interest income, interest expense and net interest income at 10% each. The early outcomes end in 2020 Q3. The later seven origins' forecast outcomes begin in 2020 Q4. Both groups are part of the project's previously explored training sample, and consecutive forecast paths overlap within each group.

The direct AR candidate had the best early overall MAPE among the challengers, but its early net interest income MAE was $0.45bn versus $0.24bn for the benchmark. Even on the later seven origins, net interest income MAE was $0.58bn versus $0.30bn despite its improvement in aggregate PPNR. This is a reason to keep the component errors alongside aggregate MAPE. No challenger passed the early selection rule. The full 20-origin MAPE for the direct AR candidate was above the 25% goal.

[Forecast errors by horizon](training_horizon_mape.png) · [All component scores](training_scores.csv) · [Selection table](early_model_ranking.csv)

## Why the original expense path reaches $0.40bn

The earlier one-factor expense model relates total interest expense to the three-month Treasury rate multiplied by a funding-balance proxy. When the Fed short rate reaches 0.1% and stays there, the model projects approximately $0.40bn per quarter. The aggregate fit has no separate channel for borrowing whose cost persists after the policy rate drops.

A historical quarter can have similarly low total expense for a different reason. In 2021 Q2 total Y-9C interest expense was $0.312bn, including $0.613bn of other borrowing expense and minus $0.580bn in the signed other interest expense line. In 2024 Q2 those three figures were $11.462bn, $3.046bn and positive $2.593bn, respectively. A similar total can therefore hide quite different funding economics.

The new model separates repos, other borrowing, subordinated debt, signed other interest expense and deposits. It converts calendar-year-to-date reports to quarterly flows. Total expense reconciles in all 62 quarters. Deposits are the residual after the four other categories and match the independently reported deposit subcategories in all 30 quarters where all four of those fields are available.

The bucket model uses quarter-end exposures, rate slopes fitted on 32 quarters, and rate intercepts anchored to recent data. Repo reprices immediately and uses the short Treasury rate as a floor. Subordinated debt keeps its recent effective cost. Deposit, borrowing and signed-other costs partially adjust each quarter. The faster case adjusts deposits by 65% and borrowing and signed other by 45% of the gap to their target rate. The slower case uses 40% and 25%. These speeds are assumptions. The BBB sensitivity replaces the short rate with the prescribed BBB yield for other borrowed money only. The signed line can be negative.

For two checks, each model received exactly the same realized **training** macro path. In the 2019 Q4 rate-cut replay, one-factor expense MAE was $0.49bn, faster short-rate split funding was $0.72bn, and slower was $0.86bn. In the 2022 Q1 tightening replay the corresponding MAEs were $1.36bn, $2.74bn and $3.61bn. Faster repricing helped the split model in both episodes, and one-factor expense had the lowest MAE in both. These conditional replays were diagnostics only.

[Historical funding components](training_funding_expense.csv) · [Rate-cut and tightening replays](historical_rate_transition_replays.csv)

## Fed scenario comparison

The fit stops at 2024 Q2. A flat two-quarter bridge seeds the lags for the nine prescribed Fed quarters from 2025 Q1 through 2027 Q1. Balance-sheet exposures stay flat because the scenario does not prescribe company balances. Each row below keeps forecast interest income, non-interest income and non-interest expense fixed, and changes only the funding expense equation. Amounts are in USD billions.

| Funding model | IE, 2025 Q2 | IE, 2027 Q1 | Total IE | Cumulative PPNR |
|---|---:|---:|---:|---:|
| One-factor expense | 0.40 | 0.40 | 7.11 | 37.96 |
| Split funding, faster short rate | 3.55 | 0.83 | 18.98 | 26.09 |
| Split funding, slower short rate | 5.37 | 1.30 | 29.50 | 15.58 |
| Split funding, faster BBB borrowing | 4.60 | 2.39 | 32.52 | 12.55 |
| Split funding, slower BBB borrowing | 5.99 | 2.84 | 40.28 | 4.80 |

The Fed reports $27.0bn cumulative PPNR. Switching from one-factor to faster short-rate funding raises cumulative expense by $11.87bn and reduces PPNR by the same amount. The proximity to $27bn is a comparison point. The Fed methodologies cover more detailed exposures and additional PPNR adjustments. Table A.13 gives net interest income and cumulative PPNR, so a separate supervisory interest expense path cannot be inferred from that table.

The full direct-net-interest-income models with compact non-interest equations gave stressed PPNR of −$2.90bn (AR) and −$4.01bn (with rates). In the AR system, cumulative forecast net interest income is $22.46bn in both baseline and stress because that equation has no macro terms. Net non-interest income moves from $5.72bn in the baseline to −$25.36bn in stress. The AR system therefore assigns the entire stress deterioration to the non-interest lines. These full-system results do not support promoting either direct model to the final scenario model.

[Fed scenario chart](fed_funding_sensitivity.png) · [All scenario paths](fed_scenario_forecasts.csv) · [Fed Morgan Stanley result, Table A.13](https://www.federalreserve.gov/publications/2025-june-dodd-frank-act-stress-test-appendix-a.htm) · [Fed modeling methodology](https://www.federalreserve.gov/publications/2025-june-supervisory-stress-test-methodology-descriptions-supervisory-models.htm)

## Next test

Estimate and check repricing by funding bucket against training-era disclosures on short-term borrowing and fixed versus floating debt. Focus first on other borrowing and signed other interest expense. Evaluate candidates on both rising-rate and cutting-rate origins. Keep dollar errors for gross and net interest lines in the promotion criteria so aggregate PPNR improvements have a defensible explanation.

## Reproduction

Run from the project root in RStudio.

```r
source("Run_PPNR_presentation_candidates.R")
source("Plot_PPNR_presentation_candidates.R")
```

The model ran 356 fits. A separate copy with every historical input physically truncated at 2024 Q2 produced identical result CSVs.
