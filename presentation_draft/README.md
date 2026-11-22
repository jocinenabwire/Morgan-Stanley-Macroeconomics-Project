# Morgan Stanley PPNR presentation draft

[Canva chart placement guide](canva_charts/CANVA_GUIDE.md) · [Chart preview](canva_charts/preview.jpg)

The main sequence covers the OLS and VAR search, the change from conditional to origin-only forecasts, the two rate cycles, component benchmarks, the hybrid specifications and the historical holdout. The Fed results are a separate conditional exercise. The compact OLS appendix gives coefficients, classical p-values and equation R² for the 2024 Q2 fit. Source tables and methodological notes are named on each slide's speaker notes.

## Figures

| Figure | Source in the project |
|---|---|
| [Rate cycles and forecast starts](figures/fed_rate_cycles.png) | `results/ppnr_revenue_cycles_training` |
| [Hybrid training forecast paths and MAPE](figures/hybrid_training.png) | `results/ppnr_repeat_interest_holdout` |
| [Nine-quarter holdout path and separate 4–8-quarter scores](figures/hybrid_holdout.png) | `results/ppnr_repeat_interest_holdout` |
| [Holdout errors by component](figures/hybrid_component_errors.png) | `results/ppnr_repeat_interest_holdout` |
| [2026 Fed quarterly and cumulative PPNR](figures/fed_quarterly_and_cumulative.png) | `results/ppnr_fed_2026` |
| [2026 Fed net interest gap](figures/fed_net_interest_gap.png) | `results/ppnr_fed_2026_net_interest` |
| [GDP-gap addition to non-interest income on training](figures/gdp_gap_training_results.png) | `results/ppnr_frozen_nir_gdp_gap` |

Use the placement guide to build the chart sequence in the team’s Canva deck. The final discussion can focus on the data and repricing channels that would help explain the gross interest lines and the non-interest revenue miss.

## Numbers to keep straight

- The three explicit OLS search logs sum to 38,764,752 fit events across forecast origins and, where applicable, windows. This number measures those documented brute-force runs. Later experimental searches add further fits. The three documented targeted VAR passes add 11,000 fit events.
- The 23.66% later-training score and 34.65% holdout score refer to the repeat-interest hybrid with the undamped compact equations. The rate-sensitive compact, four-quarter and split models use different blocks and were scored separately.
- Use the six unaveraged scores in the shorter-path slide when discussing the successive starts. The project's earlier rolling scorecard pools every complete forecast at each length and answers a different question.
- Nine-quarter historical PPNR MAPE and nine-quarter cumulative Fed PPNR measure different quantities. The Fed's $41.90bn is its severely adverse supervisory projection in Table A.20.

The [research appendix](research_appendix.md) has optional slides on archived macro inputs and the 2026 scenario channels. The new historical candidate's holdout score is pending. [Full experiment log](../research_training_20261122/followup/README.md)
