# Morgan Stanley PPNR | Fed 2026 scenario comparison

Both final domestic macro scenarios were run for the nine-quarter supervisory results window from **2026 Q1 through 2028 Q1**. The Fed also publishes projections through 2029 Q1, beyond this nine-quarter comparison. The two final macro scenarios are baseline and severely adverse. The global market shock and counterparty default are additional elements of the supervisory test for Morgan Stanley, which requires position and counterparty exposures beyond the four-line public-data PPNR model. The Fed reports trading and counterparty losses separately below PPNR. [Final 2026 scenario documentation](https://www.federalreserve.gov/publications/2026-stress-test-scenarios.htm) · [Results, Table A.20](https://www.federalreserve.gov/publications/files/2026-dfast-results-20260624.pdf)

## Nine-quarter results

Amounts are cumulative USD billions. Net interest income is interest income less interest expense. PPNR adds non-interest income and subtracts non-interest expense.

| Model and scenario | Interest income | Interest expense | Net interest income | Non-interest income | Non-interest expense | PPNR |
|---|---:|---:|---:|---:|---:|---:|
| Compact, baseline | 101.14 | 78.34 | 22.80 | 113.68 | 104.84 | 31.64 |
| Compact, severely adverse | 50.71 | 29.67 | 21.04 | 98.34 | 108.45 | 10.93 |
| Split, baseline | 101.14 | 78.34 | 22.80 | 109.75 | 98.72 | 33.84 |
| Split, severely adverse | 50.71 | 29.67 | 21.04 | 103.23 | 95.73 | 28.54 |
| Fed supervisory result, severely adverse | — | — | 44.90 | 111.20 | 114.20 | 41.90 |

For the compact model, the scenario reduces nine-quarter PPNR by **$20.71bn**. It projects $15.34bn less non-interest income and $3.61bn more non-interest expense. For the split model, PPNR falls **$5.30bn**. It projects $12.15bn less in combined advisory, underwriting and brokerage fees, offset by $5.63bn more trading revenue and $2.99bn less compensation. Both models project the same **$1.76bn** decline in net interest income. The positive trading response is sensitive to the equation and should be read alongside the historical drawdown diagnostics for that model. [Previous validation](../ppnr_vintage_rates_noninterest/README.md)

The split model is $13.36bn below the Fed total. Its projected net interest income is $23.86bn below the Fed figure. Its lower non-interest revenue and expense partly offset one another and the net-interest gap. This makes net interest income the first component to discuss with Morgan Stanley. Company balance-sheet exposures are anchored to an earlier date in this exercise, and the Fed uses supervisory data and adjustments. The comparison alone cannot identify what portion of the gap comes from the starting balance sheet versus the modeled response to lower rates.

One useful question for the presentation is *Which asset and funding lines best explain why our model projects $21.0bn of net interest income under severe stress while the public supervisory total is $44.9bn?* A second is whether the split model overstates the trading and compensation offsets when fee income falls. These questions give reviewers a concrete way to respond to the exercise.

[Quarterly and cumulative chart](fed_2026_ppnr_comparison.png) · [Quarterly results for all four components](quarterly_ppnr.csv) · [Nine-quarter totals](nine_quarter_totals.csv) · [Scenario contribution by component](stress_vs_baseline.csv) · [Split-model detail](split_noninterest_detail.csv)

## What went into the projection

- Both scenarios use the same previously estimated rate-responsive net-interest equation and merged wholesale funding expense model. Gross interest income equals forecast net interest income plus interest expense. The compact non-interest equations use equity and CRE changes. The split non-interest equations forecast trading, combined fees, other income, compensation and other costs separately.
- Fitting and firm balance-sheet exposures end in 2024 Q2. Lags are carried forward through a shared six-quarter bridge. The main bridge uses flat 2024 Q3–Q4 macro inputs, the published **2025 Fed baseline scenario** for 2025 Q1–Q3, and the published **2026 scenario's common 2025 Q4 macro jump-off**. These are scenario inputs. The 2025 Q4 row does not update reported company earnings or funding balances.
- The flat-bridge sensitivity freezes the first five bridge quarters at 2024 Q2 and keeps the same official 2025 Q4 macro jump-off and 2026–28 scenario paths. It changes either nine-quarter PPNR by less than $0.04bn. This is a check on the intermediate bridge, with the common jump-off held fixed.
- The 2026 baseline is a published hypothetical macro path. The right-side chart marker gives the Fed's severely adverse nine-quarter total from Table A.20. The public detailed quarterly path file accompanying the report gives an aggregate total across banks. No bank-specific quarterly Fed PPNR line is drawn. [Fed data and reports](https://www.federalreserve.gov/supervisionreg/dfa-stress-tests-2026.htm)

## Reproduction in RStudio

Run from the project root. The first script can be skipped if the previously generated presentation candidate CSVs are available.

```r
source("Run_PPNR_presentation_candidates.R")
source("Run_PPNR_Fed2026_scenarios.R")
source("Plot_PPNR_Fed2026_scenarios.R")
```

The final scenario files are preserved as downloaded in `data_splits/fed_2026_domestic` and are linked from the Fed's scenario index. The jump-off file contains the single 2025 Q4 row from the final historic domestic macro file. The run reproduced the earlier 2025 baseline and severe PPNR paths before applying the 2026 paths and reproduced the 2026 CSVs with all estimation inputs physically truncated at 2024 Q2.

[Final baseline CSV](https://www.federalreserve.gov/supervisionreg/files/2026_Final_Supervisory_Baseline_Domestic.csv) · [Final severe CSV](https://www.federalreserve.gov/supervisionreg/files/2026_Final_Supervisory_Severely_Adverse_Domestic.csv) · [Source of 2025 Q4 macro jump-off](https://www.federalreserve.gov/supervisionreg/files/2026_Final_Historic_Domestic.csv)
