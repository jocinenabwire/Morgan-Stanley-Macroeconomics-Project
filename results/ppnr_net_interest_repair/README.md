# Morgan Stanley PPNR | Diagnosing the direct net-interest forecast

The rate-responsive model improved aggregate PPNR on the seven later training origins while understating net interest income in all 63 origin-by-horizon forecasts. The low net-interest forecast partly offset the high non-interest-income forecast. Carrying forward net interest and smoothing the non-interest-income forecast recovered the original late-horizon MAPE while restoring net-interest accuracy to the benchmark's level. The alternatives involve trade-offs on forecasts started during the hikes.

## Model specification

Let (m_t = 400(II_t-IE_t)/A_t), where (A_t) is reported quarter-end total assets and interest amounts are quarterly. The factor 400 annualizes the ratio and expresses it in percentage points. The OLS equation contains an intercept, one lag of this ratio, the **three-month Treasury rate**, and the **ten-year Treasury yield minus the three-month Treasury rate**. The explanatory variables are forecast as of the origin. They are Treasury rates, while effective Fed funds identified the rate regime in the previous experiment.

The coefficients are estimated on the preceding **32 quarters** at each origin. For example, at 2022 Q1 the fitted equation is:

```text
m[t] = 0.6562 + 0.2962 m[t−1] − 0.0388 r3m[t] − 0.0995 (r10y[t] − r3m[t])
```

Coefficients depend on the origin. Starting with observed NII, the model feeds the predicted ratio back into the next quarter, and scales it to dollars using total assets frozen at the origin. Interest expense is projected separately in the existing funding model. Gross interest income equals that expense forecast plus projected NII. The compact non-interest income regression predicts the change using its own lag and the equity return. The compact expense regression predicts the change using its own lag and the CRE price index change. The historical experiment holds equity and CRE levels flat after the origin.

## Why the PPNR error and NII error diverged

Seven complete paths from 2020 Q3–2022 Q1, with 63 overlapping origin-horizon forecasts. Errors are in USD billions, per quarter. Bias is forecast minus actual.

| Component | Repeat-last MAE | Direct model MAE | Repeat-last bias | Direct model bias |
|---|---:|---:|---:|---:|
| Gross interest income | 4.766 | 4.659 | −4.749 | −4.535 |
| Gross interest expense | 4.540 | 4.337 | −4.486 | −3.924 |
| **Net interest income** | **0.298** | **0.611** | **−0.263** | **−0.611** |
| Non-interest income | 1.390 | 1.306 | +0.614 | +0.645 |
| Non-interest expense | 0.673 | 0.635 | −0.400 | +0.057 |
| **PPNR** | **1.106** | **0.690** | **+0.751** | **−0.023** |

Both gross interest lines underforecast the later regime. Subtracting their errors removes most of each miss. In the direct model, gross interest income inherits most of its error from the funding expense forecast because income is constructed from expense plus NII. For total PPNR, the direct model combines a **−$0.611bn** average net-interest bias with a **+$0.589bn** net non-interest bias. The two signed errors have opposite signs in 41 of 63 cells. The compact expense model also improves the mean expense bias from −$0.400bn to +$0.057bn. Keeping repeat-last NII and changing only the non-interest block improves PPNR MAPE from 34.20% to 23.66%, so part of the gain remains without the lower net-interest forecast.

The net-interest equation pulls forecasts back toward older, lower income levels. At lead 9 the model averages **$1.99bn**, from an average last observed value of **$2.38bn**, while actual NII averages **$2.69bn**. With flat Treasury inputs the original equation still has $0.592bn NII MAE across the seven late forecasts. With the observed Treasury paths, used only for diagnosis, MAE is $0.567bn over all nine leads and $0.420bn in leads 7–9. Projected rates worsen the result, but they explain little of the overall gap to the $0.298bn repeat-last error.

| Lead | Repeat-last NII MAE | Direct NII MAE | Direct net non-interest bias | Direct PPNR bias |
|---:|---:|---:|---:|---:|
| 1 | 0.184 | 0.347 | +0.040 | −0.307 |
| 2 | 0.295 | 0.528 | +0.162 | −0.366 |
| 3 | 0.307 | 0.601 | +0.440 | −0.161 |
| 4 | 0.273 | 0.635 | +0.447 | −0.189 |
| 5 | 0.293 | 0.665 | +0.669 | +0.004 |
| 6 | 0.323 | 0.700 | +0.840 | +0.140 |
| 7 | 0.344 | 0.683 | +1.108 | +0.424 |
| 8 | 0.296 | 0.645 | +0.866 | +0.221 |
| 9 | 0.370 | 0.697 | +0.726 | +0.030 |

The direct NII bias at every lead is the negative of the MAE because all 63 NII forecasts were below actual. A very small average PPNR bias can coexist with material individual errors. [Chart](net_interest_and_error_offsets.png) · [All components at each horizon](later_component_scores_by_horizon.csv)

## Repair experiments

USD billions for NII MAE. PPNR columns show MAPE.

| Model | Later 9Q NII MAE | Later 9Q PPNR | Later Q7–9 PPNR | Newer hike-era 4Q PPNR |
|---|---:|---:|---:|---:|
| Repeat last PPNR | 0.298 | 34.20% | 46.67% | 22.84% |
| Original direct NII + compact | 0.611 | 19.48% | 22.15% | 20.30% |
| Repeat last NII + original compact non-interest | 0.298 | 23.66% | 27.81% | 20.47% |
| Average direct and repeat-last NII + original compact | 0.437 | 21.28% | 24.37% | 19.72% |
| Anchor NII to observed value and add incremental rate effects | 0.313 | 23.27% | 27.00% | 20.48% |
| Anchor rates and add a damped recent NII trend | 0.237 | 27.74% | 35.10% | 21.02% |
| Repeat last NII + blend NIR with its eight-quarter average | 0.298 | 23.39% | 22.12% | 25.08% |

The **repeat-NII plus compact** version isolates the NII change and keeps most of the full-horizon improvement against repeat-last. The **eight-quarter revenue blend** takes a 50/50 average of the original compact revenue forecast and the recent eight-quarter revenue mean, keeps the compact expense path, and repeats last NII. It reduces later non-interest income MAE from $1.31bn to $1.20bn. It also scores 24.57% over all 20 origins and 15.85% on the earliest five, but it loses to the benchmark on the newer four-quarter paths. Its Q7–9 MAPE is practically tied with the original, while its Q7–9 dollar MAE is $0.663bn versus $0.622bn for the original. It is a long-horizon training candidate.

The **origin-anchored rate** candidate retains the difference between the original forecast with projected rates and its forecast with flat rates. It adds this difference to last observed NII. This preserves a modeled rate response without forcing the model toward its old unconditional level. It nearly fixes the later NII error and keeps a PPNR improvement over the benchmark. The alternative with a damped recent net-interest trend has the lowest later NII MAE among the tested candidates, with higher long-horizon PPNR error. The adaptive revenue smoothing experiment chose from fixed weights using only earlier completed forecasts, but performed worse on the seven later full paths.

The repair comparison is training selection. The seven later paths mostly cover one hiking cycle and share target quarters. The smoothing rules here were tested on historical forecasts. A historical model with constant NII has no rate response in that block, so the Fed scenario exercise needs its own evaluation.

[Complete scores](component_scores.csv) · [Repair comparison](repair_summary.csv) · [Rate-path decomposition and fitted coefficients](net_interest_path_decomposition.csv)

## Reproduce

After the earlier rate-regime training run, source the two scripts from the project root in RStudio:

```r
source("Run_PPNR_net_interest_repair_training.R")
source("Plot_PPNR_net_interest_repair_training.R")
```

The outputs reconcile to the accounting identity and to the original forecast. A separate run reproduced all CSVs from historical inputs physically truncated after 2024 Q2, with no holdout outcomes present.
