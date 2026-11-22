# Morgan Stanley PPNR forecasting

**Project status · 2026-11-22**

Attila Benjámin Vörös, László Bendegúz Krihó, Marco Romanelli, and Ogoya Jocine Fanice Nabwire.

We forecast Morgan Stanley’s quarterly pre-provision net revenue (PPNR) nine quarters ahead. We estimate the four FR Y-9C components, then calculate **PPNR = interest income − interest expense + non-interest income − non-interest expense**. The forecasting question is whether macroeconomic and balance-sheet information improves on carrying the last observed PPNR forward. The stress exercise asks how PPNR changes under a prescribed path for the economy.

## Where we are

| Comparison | PPNR MAPE | Repeat last PPNR | What it tells us |
| --- | ---: | ---: | --- |
| Selected OLS with projected AR(1) inputs, 20 training starts | 37.90% | 28.69% | Correcting input timing exposed how much error the component models carried into PPNR. |
| Repeat-interest hybrid, 20 training starts | 28.35% | 28.69% | Repeating the two gross interest lines and forecasting non-interest components improved the later seven starts more than the full sample. |
| Repeat-interest hybrid, one full nine-quarter holdout | 34.65% | 27.23% | The forecast missed the rise in non-interest revenue. The shorter holdout paths have their own scores. |
| Frozen archived-macro challenger, 20 training starts | 19.16% | 28.69% | The new model improved historical training results. Quarter nine on the later seven starts still had 28.54% MAPE. Its holdout score is pending. |

The archived-macro challenger combines a damped net-interest model, two GDP-gap-based non-interest revenue forecasts using archived credit and labor inputs, and an expense equation with a compensation bridge. Its frozen forecast from 2024 Q2 totals **$30.23bn** across nine quarters. The forecast file contains estimates only. Compare it with carry-forward and the fixed historical candidates when the next holdout evaluation is authorized. [Frozen forecast](research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv) · [Training comparisons](research_training_20261122/followup/frozen_stability_pooled.csv) · [Six hybrid holdout paths](results/ppnr_repeat_interest_holdout/path_scores.csv)

The split trading, fees and costs model gives **$33.84bn baseline** and **$28.54bn severely adverse** under the final 2026 domestic scenarios. The Federal Reserve’s published severe projection is **$41.90bn**. Our firm inputs end in 2024 Q2 and are bridged to the Fed’s 2025 Q4 macro starting point. In the newer challenger, linking wider credit spreads and higher unemployment to the revenue equation materially changes severe PPNR. Present these as conditional scenarios and explain the component and starting-point differences. [Project scenario totals](results/ppnr_fed_2026/nine_quarter_totals.csv) · [2026 sensitivity](research_training_20261122/followup/fed_2026_followup_comparison.csv) · [Fed Table A.20](https://www.federalreserve.gov/publications/files/2026-dfast-results-20260624.pdf)

## Data and evaluation

- **Company data.** Morgan Stanley consolidated FR Y-9C, RSSD ID 2162966, covers 71 quarters from 2009 Q1 through 2026 Q3. Income statement flows are converted from year-to-date to standalone quarters. Balance-sheet amounts are end-of-quarter stocks. The outcome split has 62 training quarters through 2024 Q2 and nine holdout quarters from 2024 Q3 through 2026 Q3. [Y-9C sources](Y9C_Update_Guide.md) · [Outcome split](data_splits/SPLIT_SPEC.md)
- **Training comparisons.** The main comparison refits on the previous 32 quarters at each common start from 2017 Q2 to 2022 Q1. Each start produces nine forecasts, all scored on training outcomes. The 180 origin–horizon observations cover 28 distinct target quarters. We report all 20 starts and the seven later starts because the later paths cover the sharp rate increase. [Work log](WORK_LOG.md)
- **Information timing.** Historical exploration used some comparisons conditional on realized future inputs. The corrected backtests forecast predictors using information through each origin and use predicted outcomes in recursive lags. Where available, the follow-up uses archived macro releases. Firm data follow the quarter-end convention used in the project. Published Fed macro paths are scenario inputs. [Timing correction](OLS_TRAINING_TIMING.md) · [Research checkpoints](research_training_20261122/followup/README.md)
- **Evidence.** Compare PPNR with the repeat-last benchmark and read component MAE in USD billions alongside MAPE. Small interest expense denominators can inflate percentage errors. The historical holdout fits one full nine-quarter path. The shorter paths use later starts and share the same end date. [Holdout protocol](results/ppnr_rolling_holdout/PRESENTATION_PLAN.md)

## Reproduce

Run these commands from the repository root or open the RStudio project in this directory. The first two commands use training information. The chart command reads the saved results, including the previously scored hybrid holdout. It needs the R packages `ggplot2`, `patchwork`, and `ragg`.

```sh
Rscript --vanilla Run_selected_OLS_training.R
Rscript --vanilla research_training_20261122/followup/run_followup.R
Rscript --vanilla presentation_draft/canva_charts/render_canva_charts.R
```

For the previously evaluated hybrid and the original 2026 scenario, use [Run_PPNR_repeat_interest_holdout.R](Run_PPNR_repeat_interest_holdout.R) and [Run_PPNR_Fed2026_scenarios.R](Run_PPNR_Fed2026_scenarios.R). For background on selection and the estimated equations, see the [selected OLS specifications](SELECTED_OLS_COMPONENT_MODELS.md) and [VAR coefficients and diagnostics](results/var_specifications_and_wald). The full searches and some early diagnostics are optional research stages that can take substantially longer. Their code and compact results are in the branch. Large checkpoints and full candidate grids are local run outputs.

[Read the dated work log](WORK_LOG.md) · [Presentation and figures](presentation_draft/README.md) · [Original project plan](Research_Plan_Macro_Project.docx)
