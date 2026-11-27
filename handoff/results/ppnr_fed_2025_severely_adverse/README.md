# Morgan Stanley PPNR under the Fed 2025 severely adverse scenario

## Result

| Nine-quarter measure, 2025 Q1–2027 Q1 | Severely adverse | Fed baseline reference |
|---|---:|---:|
| Interest income | $64.89bn | $115.21bn |
| Interest expense | $7.11bn | $72.18bn |
| Non-interest income | $85.21bn | $105.86bn |
| Non-interest expense | $105.02bn | $99.11bn |
| **Cumulative PPNR** | **$37.96bn** | **$49.79bn** |
| Lowest quarterly PPNR | $1.61bn in 2026 Q3 | $4.92bn in 2026 Q3 |

The stressed total is **$11.83bn (23.8%) below** the modeled Fed baseline. The stress line starts above the baseline because interest expense responds to lower rates in the same quarter while the selected interest income equation uses a one-quarter lag. The expense model predicts just **$0.40bn per quarter** once the prescribed 3-month rate reaches 0.10% and stays there. With the previously selected interest expense equation in place of the simple one, cumulative stressed PPNR is **$30.68bn**. This sensitivity illustrates the importance of how funding expenses are modeled in a near-zero rate environment.

## How the model runs

- We fit the equations on the last 32 FR Y-9C training quarters (2016 Q3–2024 Q2). The last training observation provides the starting company levels and outcome lags. No company or macro actuals after 2024 Q2 enter the run.
- The Fed path starts at 2025 Q1. To initialize the company equations for that start, we forecast 2024 Q3 and Q4 while holding macro variables at their 2024 Q2 levels. These two bridge forecasts are excluded from the cumulative figure. This is a bridge from the project cutoff, rather than a model initialized with year-end actuals.
- From 2025 Q1 to 2027 Q1 we use the published Fed values directly. Each component draws the inputs it needs from one common macro path, with the same model coefficients and balance-sheet assumptions in the stress and baseline runs. The model’s timing governs when each input enters its equation.
- The main interest expense model uses one regressor: the 3-month Treasury rate in decimal form multiplied by repos, other borrowed money and interest-bearing deposits. Balances are held at their 2024 Q2 levels. The selected interest income level equation uses lagged inputs. The selected non-interest income and expense equations predict first differences and are reconstructed into levels. Non-interest income uses the Fed changes in equity prices, five-year yields and CPI inflation, plus real disposable income growth. Non-interest expense uses the Fed change in commercial real estate prices. Other terms use the same fixed balance-sheet path.
- **PPNR = II − IE + NIR − NIE.** This is a scenario projection of the project’s consolidated FR Y-9C measure, not a realized accuracy result or a replication of Federal Reserve supervisory PPNR. The Fed’s methodology uses more detailed data and models operational-risk and other real estate owned expenses separately. The domestic macro scenario alone does not implement the separate global market shock.

## Sources and reproduction

The raw scenario CSVs were downloaded from the [Federal Reserve 2025 stress test page](https://www.federalreserve.gov/supervisionreg/dfa-stress-tests-2025.htm). Compare the [severely adverse macro assumptions](https://www.federalreserve.gov/publications/2025-stress-test-scenarios.htm), the [official nine-quarter reporting window](https://www.federalreserve.gov/publications/2025-june-supervisory-stress-test-methodology-appendix-b.htm) and the [Fed’s PPNR model descriptions](https://www.federalreserve.gov/publications/2025-june-supervisory-stress-test-methodology-descriptions-supervisory-models.htm).

| File | SHA-256 |
|---|---|
| [Fed severely adverse domestic CSV](fed_2025_severely_adverse_domestic.csv) | `76262fd8407e0c6bfbbc3ac6d890f921c11e946e404c89092de9d81e1ff34390` |
| [Fed baseline domestic CSV](fed_2025_baseline_domestic.csv) | `166cb76f1140bebd3301e1a3c946b8e1803d6f6e6f7a71a361d99b8ad3c6b5` |

Run `Rscript --vanilla Run_PPNR_Fed2025_scenario.R` from the project root. In RStudio, source `Plot_PPNR_Fed2025_scenario.R` to recreate the plot. See the [quarterly forecasts and component values](quarterly_scenario_ppnr.csv), [macro paths used](macro_paths_used.csv), [bridge forecasts](bridge_and_scenario_forecasts.csv) and [equation estimates](scenario_model_coefficients.csv). All dollar forecast values are in USD billions.

