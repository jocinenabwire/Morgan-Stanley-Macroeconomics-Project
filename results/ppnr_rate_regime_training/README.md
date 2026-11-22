# Morgan Stanley PPNR | Prioritizing later training origins

**The direct net-interest model with short rates and the term spread is the strongest challenger across the rate-change checks.** Repeat-last remains the benchmark. The challenger improves total PPNR on the later nine-quarter paths while roughly doubling the net-interest dollar error.

The project previously reported performance on seven later training origins, often after selecting the model using earlier origins. It also tested forecast quarters 7–9 across the common sample. This run specifically ranks the fixed formulas on the seven later full-length forecasts and separately tests forecasts started during the hikes.

## Design

- **Latest full nine-quarter forecasts.** The seven latest complete nine-quarter origins are 2020 Q3–2022 Q1. Their final outcomes are 2022 Q4–2024 Q2. Every path spans a rise of 356–525 bp in the quarterly average effective federal funds rate from origin to horizon 9. Each formula is fitted on the preceding 32 quarters.
- **Fast increases within those paths.** The quarterly average effective rate rose by at least 50 bp in each of 2022 Q2–2023 Q1. These four dates account for 27 forecasts from the seven later origins. Average errors within each target quarter first to weight the four dates equally.
- **Forecasts started during the hikes.** Five origins from 2022 Q2–2023 Q2, with the same four-quarter forecast length ending within training. This checks performance when the higher-rate environment is observable at the forecast date.
- **Rate cuts.** As a sensitivity, score 2019 Q4 and 2020 Q2, when the quarterly average effective rate fell by at least 50 bp.

We average the three published monthly effective rates in each quarter. Realized Fed funds rates label the evaluation dates. Each model keeps its own origin-based Treasury or other predictor path. The FOMC’s 525 bp increase refers to the target range. [Effective federal funds rate](https://fred.stlouisfed.org/series/FEDFUNDS) · [Fed July 2024 Monetary Policy Report](https://www.federalreserve.gov/publications/files/20240705_mprfullreport.pdf)

## PPNR MAPE

| Model | Later seven, full 9Q | Later seven, Q7–9 | Fast-hike outcome quarters | During hikes, 4Q |
|---|---:|---:|---:|---:|
| Repeat last PPNR | 34.20% | 46.67% | 34.84% | 22.84% |
| Direct net interest + short rate and term spread, compact non-interest | 19.48% | **22.15%** | **15.40%** | **20.30%** |
| Direct net interest AR + compact non-interest | 20.61% | 22.52% | 17.39% | 21.17% |
| Anchored NII + compact half | 22.78% | 27.83% | 19.69% | 21.06% |
| Anchored NII + trailing-four averages | 26.38% | 32.18% | 21.57% | 24.28% |
| Focused green mix, selected on all 20 | **18.85%** | 25.26% | 16.23% | 162.74% |
| Focused green mix, fixed using the five early origins | 32.14% | 48.68% | 34.97% | 28.24% |
| Corrected original OLS with AR(1) inputs | 45.90% | 67.34% | 52.69% | 30.94% |

The lowest full-nine-quarter score belongs to the all-20 green mix. Its earlier selection already used the seven later origins, so this score is descriptive. On a newer origin, 2022 Q4, it projected PPNR of −$5.07bn for 2023 Q2 against $2.95bn observed. Its seasonal income rule carried forward $4.11bn of gross interest income from 2022 Q2, while its funding equation projected $9.45bn of interest expense. The two gross lines adjusted to the rate shift at different speeds.

The direct macro model predicts annualized net-interest income as a share of total assets with one lag, the three-month Treasury rate, and the ten-year minus three-month term spread. Its compact non-interest equations use lagged changes and projected stock returns or CRE price changes. Its late 9Q PPNR MAE improves from $1.11bn to $0.69bn, while net interest income MAE rises from $0.30bn to $0.61bn. On the five newer four-quarter paths its PPNR MAPE is lower, with dollar MAE of $0.69bn against the benchmark's $0.68bn. On fast-cut outcomes it scores 30.80% against the benchmark's 25.79%.

The earlier 10% component dollar-error check was retained as a diagnostic, with net interest income checked alongside the four gross components. No challenger beats repeat-last on both late full-horizon and late Q7–9 PPNR MAPE while also passing this check. The early-frozen green mix passes the component check and improves the overall nine-quarter result, but loses at Q7–9 and on the newer four-quarter origins.

Overlapping forecasts reuse observations from one main tightening cycle. These are results for training selection, with no outcome scored after 2024 Q2. The direct macro model is the lead challenger for the later training episode. The interest-component checks temper any broader conclusion about stress performance.

[Ranking and component checks](late_origin_ranking.csv) · [All models and components](scores.csv) · [Rate changes across the seven origins](late_origin_rate_moves.csv) · [Chart](late_training_rate_cycle.png)

## Reproduction

From the project root in RStudio after generating the earlier training artifacts:

```r
source("Run_PPNR_rate_regime_training.R")
source("Plot_PPNR_rate_regime_training.R")
```

The retained FEDFUNDS extract in data_splits/training_macro ends in June 2024. The script reconciles the overlapping trailing-four and corrected OLS forecasts against prior training runs. All result CSVs reproduced with company and historical macro files physically truncated at 2024 Q2 and no held-out outcomes present.
