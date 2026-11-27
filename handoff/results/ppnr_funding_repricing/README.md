# Morgan Stanley funding-cost repricing and PPNR

The rate-responsive net-interest model is the strongest new challenger for quarters 7–9. It improves pooled PPNR error and late-horizon error in both rate regimes known at the forecast date. It misses the 25% pooled MAPE target and still has higher net interest income dollar error than the last-value benchmark. Keep the benchmark and show the challenger side by side.

## Borrowing repricing

FR Y-9C BHCK4185 covers interest on trading liabilities **and** other borrowed money. The previous split model used other borrowed money alone as the denominator for this line. This follow-up uses the average of beginning- and end-quarter balances for both exposures, as a proxy for an actual quarterly average. The effective annualized cost is four times quarterly interest expense divided by exposure. [FR Y-9C data dictionary](https://www.federalreserve.gov/apps/mdrm/data-dictionary/search/item?date_end=20160912&date_start=20160912&keyword=4185&rep_period=Before&rep_state=Opened&rep_status=All&show_conf=False&show_short_title=False)

The equation relates the effective cost to its prior quarter, the three-month Treasury rate and the BBB yield spread over the 10-year Treasury. The lag is profiled from zero to 0.95 in increments of 0.025. The estimate assumes a common response to hikes and cuts. The reported fractions refer to a sustained rate change holding credit spreads and exposures fixed. They describe a combined reported category and cannot identify the contractual refinancing speed of other borrowed money on its own.

| Estimation sample | First-quarter share of eventual move | First-quarter move for +100 bp | Eventual move for +100 bp | Half-life |
|---|---:|---:|---:|---:|
| All training through 2024 Q2 | 37.5% | 14.4 bp | 38.4 bp | 1.47 quarters |
| Through 2023 Q4 | 37.5% | 14.6 bp | 38.9 bp | 1.47 quarters |
| Through 2022 Q1 | 32.5% | 7.3 bp | 22.5 bp | 1.76 quarters |
| Last 32 quarters through 2024 Q2 | 47.5% | 20.4 bp | 43.0 bp | 1.08 quarters |

The quarterly fit varied considerably with the rolling window, from 15% to 85% immediate adjustment across the 20 origins. The full-sample estimate is a useful center for sensitivity analysis. The rolling results show the uncertainty of treating it as a constant. [Repricing estimates](repricing_estimates.csv) · [Rolling coefficients](rolling_repricing.csv)

## What moves other interest expense

BHCK4398 is the residual interest expense line in Schedule HI. An increase of 100 bp in the short rate was associated with an increase of about 92 bp in the annualized signed expense divided by combined trading and borrowing balances. The short-rate change alone explains 63% of quarterly variation on an adjusted R² basis. Through 2023 Q4 the corresponding estimates are 88 bp and 81%. The full-sample rate coefficient remains near 88 bp after including the 2024 Q1 intervention and controls.

Trading-liability share had a modest association in the model with controls. The lag-free tests provided weaker evidence for changes in credit spread and VIX. Contemporaneous other interest income added some explanatory power after controlling for short rates, but depends on another realized report and is excluded as a forecast input. All coefficient tests are associational. Their reported standard errors allow for serial dependence over up to three lags. The single 2024 Q1 intervention is descriptive.

The signed line fell by $1.40bn in 2024 Q1 while the short rate fell by just 10 bp. Morgan Stanley disclosed a presentation change that affected reported gross interest income and expense and left net interest income unchanged, primarily involving offsets in prime brokerage. That makes a reporting break plausible. The 10-Q does not attribute the full $1.40bn Y-9C movement to it. [FR Y-9C instructions, Schedule HI item 2(e)](https://www.federalreserve.gov/apps/reportingforms/Download/DownloadAttachment?guid=067e5c55-1bb8-4833-9c86-3d2de37c085b) · [Morgan Stanley 2024 Q1 10-Q](https://www.sec.gov/Archives/edgar/data/895421/000089542124000322/ms-20240331.htm)

The Fed groups trading liabilities, other borrowed money and all other interest expense in its 2025 supervisory models. The merged equation in this experiment follows that grouping with publicly available exposures, a short-rate term and VIX. It is a separate exercise from the Fed's supervisory fit. [Fed's 2025 model descriptions](https://www.federalreserve.gov/publications/2025-june-supervisory-stress-test-methodology-descriptions-supervisory-models.htm)

| Wholesale component, all 20 origins | Repeat last value MAE | Fitted MAE, projected macro | Fitted MAE, realized training macro |
|---|---:|---:|---:|
| Trading liabilities and borrowing line | $0.48bn | $0.49bn | $0.31bn |
| Signed other expense | $1.11bn | $1.07bn | $0.39bn |
| Both lines together, one combined equation | $1.58bn | $1.54bn | $0.65bn |

In the realized-rate replays from 2019 Q4 and 2022 Q1, the merged wholesale equation tracked the two lines substantially better than repeating their last value. On **total** interest expense across all 20 origins, however, the earlier one-factor equation had lower conditional MAE than the merged model, $0.82bn versus $0.97bn. The split gives more transparent scenario mechanics. These historical replay results do not show better predictive accuracy for total expense. [Driver tests](signed_expense_driver_tests.csv) · [Funding forecast scores](funding_scores.csv)

## Nine-quarter PPNR forecasts

All models use the same 20 training origins from 2017 Q2 through 2022 Q1 and 32-quarter estimation windows. The new challenger forecasts net interest income divided by assets with one lag, the three-month rate and the term spread. It infers gross interest income by adding projected interest expense. It shrinks the previous compact non-interest forecasts halfway toward the last observed level, using a fixed weight. The blended architecture retains all four accounting lines. Improving projected expense alone leaves its PPNR unchanged because the same amount also enters gross interest income.

The main model uses an available-at-origin anchored Treasury path and freezes balances at the origin. A flat-rate path is a check. The top two regime cuts below use the trailing four-quarter move as known at the origin. The bottom two reclassify the **same forecasts** by the realized next-nine-quarter move, for diagnosis. A move of at least 50 bp defines rising or falling. The counts in each pair do not sum to 20 because stable-rate origins are shown only in the full output. The origins overlap, so results are descriptive and contain fewer independent rate cycles than the counts suggest.

| Group | Origins | Q1–9 benchmark | Q1–9 challenger | Q7–9 benchmark | Q7–9 challenger |
|---|---:|---:|---:|---:|---:|
| All training | 20 | 28.69% | 26.04% | 36.03% | 29.15% |
| Rising at origin | 9 | 22.93% | 25.00% | 26.79% | 25.99% |
| Falling at origin | 6 | 27.88% | 25.96% | 33.84% | 26.75% |
| Realized rising | 10 | 28.26% | 20.80% | 36.54% | 23.27% |
| Realized falling | 8 | 28.80% | 30.98% | 38.16% | 35.37% |

The prior direct AR net-interest candidate was at 26.44% overall and 30.01% in Q7–9. Under a flat Treasury path, the new challenger was at 27.16% and 30.87%, so the improvement versus the last-value benchmark persisted with either path. Total PPNR dollar MAE fell from $1.02bn to $0.92bn, while net interest income MAE increased from $0.37bn to $0.46bn. Replacing the old gross expense forecast with the merged equation reduced the old gross model's PPNR MAPE from 75.12% to 69.37%, which remains far above the benchmark.

Six of nine origins labeled rising subsequently experienced falling rates. Four of six labeled falling subsequently experienced rising rates. The anchored path missed late-horizon short rates by an average 2.26 percentage points. Its late-horizon miss was 3.18 points in realized rising paths and 1.44 points in realized falling paths. This is consistent with the large differences between the projected-macro and realized-macro funding scores. These outcomes support improving the rate path before adding more expense predictors.

[Chart by forecast horizon and rate regime](ppnr_rate_regimes.png) · [Origin-by-origin regime definitions](rate_regimes.csv) · [Full component and aggregate results](model_scores.csv)

## Prescribed Fed paths

The Fed baseline and severely adverse series use a two-quarter bridge with macro and balances held flat through 2024 Q4. The fitted point is 2024 Q2. The nine evaluation quarters are 2025 Q1–2027 Q1. The first three rows swap only interest expense in the prior gross architecture. The row before the challenger uses coefficients fitted through 2023 Q4, with starting costs, balances and the bridge still taken from 2024 Q2. Neither the forecast nor the sensitivity was chosen to match the Fed's $27.0bn published total.

| Model | 2025 Q2 adverse IE | Nine-quarter baseline PPNR | Nine-quarter adverse PPNR |
|---|---:|---:|---:|
| Previous one-factor expense | $0.40bn | $49.79bn | $37.96bn |
| Separate borrowing and signed expense | $5.01bn | $30.94bn | $10.86bn |
| Merged wholesale model | $4.14bn | $32.63bn | $15.14bn |
| Merged wholesale, coefficients through 2023 Q4 | $4.54bn | $28.46bn | $14.45bn |
| Rate-responsive net-interest challenger | $4.14bn | $30.20bn | $12.93bn |

The challenger loses $17.27bn from baseline to stress. Net interest income accounts for $1.73bn of that difference and the net non-interest contribution for $15.54bn. This identifies the next stress-sensitive block to validate. On the funding side the higher estimated expense even after the short rate hits 0.1% reflects persistent costs and other drivers in the equations. The levels are model estimates based on fixed exposures. [Quarterly scenario paths](stress_funding_paths.csv) · [Fed's published result, Table A.13](https://www.federalreserve.gov/publications/2025-june-dodd-frank-act-stress-test-appendix-a.htm)

## What to do next

1. Keep one benchmark and one challenger for the presentation. Show both pooled and late-horizon historical performance. Use the funding equations to explain the stress sensitivity, and retain dollar error for net interest income as a criterion for promoting a candidate.
2. Bring in a vintage short-rate path available at each origin, such as a dated survey forecast or a futures-implied curve where full coverage can be verified. Repeat the same origin-by-origin comparison against flat and anchored paths. Use the prescribed Fed path for the exercise that already supplies it.
3. Validate the non-interest block separately. The challenger concentrates roughly 90% of its adverse-versus-baseline decline in non-interest. Test pre-specified income drivers and expense stickiness on training-era drawdowns, preserve the four-component identity, and require improvements in both the component and PPNR errors.

## Reproduction

From the project root in RStudio:

```r
source("Run_PPNR_presentation_candidates.R")
source("Run_PPNR_funding_repricing.R")
source("Plot_PPNR_funding_repricing.R")
```

The follow-up ran 5,648 fits, including the lag-profile grid. The output was reproduced using historical inputs physically truncated through 2024 Q2 and the two published Fed scenario inputs.
