# Origin-only OLS search (training data only)

## Scope

This exploratory run forecasts Morgan Stanley's four PPNR components using only information available at each rolling origin. It does not read the 2024 Q3–2026 Q3 holdout. The training series is 2009 Q1–2024 Q2 (62 quarters); each backtest uses a 32-quarter estimation window and forecasts nine quarters recursively.

The same 20 origin cutoffs are used for every component: 2017 Q2–2022 Q1, with forecast starts from 2017 Q3 through 2022 Q2. Errors are equally weighted across the 20 origins and nine horizons.

## Search

- The candidate pool has 75 macroeconomic and Y-9C predictor forms. Alternative forms of the same source series are not allowed in one formula.
- For II and IE, the response is in levels. For NIR and NIE, both first differences and log differences are forecast and reconstructed to dollar levels before scoring.
- Every valid 0–3-term formula from the full 75-term pool was screened. The own-target lag is optional and counts toward the term limit.
- Predictors are forecast from each origin using either an AR(1) or a last-value path. The first forecast quarter uses the latest observed predictor; steps two through nine use the selected path. Rate-by-balance interactions are rebuilt from the forecast paths of their inputs.
- The 20 highest-ranked individual predictors from each full-pool screen were then combined in every valid formula of up to six terms, including the optional target lag.
- Eight parallel workers were used. The 32-quarter, nine-quarter scope and heldout-data exclusion match the existing project decisions.

The two search stages completed 30,683,780 model-origin fits in about 37 minutes. A model-origin fit re-estimates one OLS formula at one rolling origin and produces its nine-quarter forecast. The count includes both predictor-path methods.

## Best component models

Each row is the lowest-MAPE candidate for that component across the tested response transformations and predictor paths. These scores come from the same rolling origins used to rank models, so they are training-selection results, not an independent validation score.

| Component | Response / predictor path | Mean MAPE | H1 MAPE | H9 MAPE | Max rolling VIF |
|---|---|---:|---:|---:|---:|
| II | Level / AR(1) | 30.21% | 17.12% | 38.92% | 60.81 |
| IE | Level / last value | 85.52% | 54.52% | 118.64% | 7.47 |
| NIR | Difference / last value | 11.01% | 8.58% | 17.13% | 2.13 |
| NIE | Difference / last value | 6.34% | 5.91% | 8.21% | 1.88 |

The II champion's VIF is high, so its low forecast score is not enough to support that specification as an econometrically clean model.

Among the top-100 candidates per response/path, the best II formula with maximum rolling VIF no greater than 5 scored 31.57% MAPE (VIF 4.36). That is only 1.36 percentage points worse than the unconstrained champion, but it still misses the 25% target. The comparable low-VIF IE candidate scored 86.08%.

## PPNR composition

The four component champions were forecast separately and then combined as II − IE + NIR − NIE. This is a component-wise selection, not a search that directly minimizes PPNR error.

| Forecast horizon | Mean PPNR MAPE |
|---:|---:|
| 1 | 23.39% |
| 2 | 27.87% |
| 3 | 30.58% |
| 4 | 29.79% |
| 5 | 34.09% |
| 6 | 38.38% |
| 7 | 54.74% |
| 8 | 60.35% |
| 9 | 68.76% |

Across all 180 origin-by-horizon predictions, mean PPNR MAPE is 40.88% and mean absolute error is $1.332 billion. The component-to-PPNR accounting identity reconciles exactly in the training data.

## Interpretation and limits

The previous best conditional OLS results used realized future predictors; this experiment forecasts those predictors from information available at each origin. The two score sets answer different questions and should not be compared as though their input information were the same.

The new results show that brute-force OLS can produce useful training scores for NIR and NIE under simple predictor paths. It does not get the chosen PPNR composition below the 25% target: the component-wise PPNR MAPE is 40.88%, and the ninth-horizon MAPE is 68.76%. II also has substantial multicollinearity, while IE remains difficult to forecast.

These forecasts use AR(1) or last-value paths for future macro and balance-sheet predictors, not the Fed stress scenario. The model winners were chosen and scored on the same 20 rolling origins, so their reported errors are optimistic after searching many formulas. Do not treat them as a final test result or as evidence of performance under the Fed scenario.

## Files

- `top5_training_models_by_component.csv`: top five formulas per component across the tested transformations and predictor paths.
- `best_component_models.csv`: component champions, horizon-specific errors, and rolling maximum VIF.
- `best_top100_models_vif_le5.csv`: lowest-MAPE model among each component's top-100 candidates with maximum rolling VIF no greater than 5.
- `top100_model_vif_diagnostics.csv`: rolling VIF checks for the top-100 candidates from each component, transformation, and predictor-path search.
- `best_component_models_ppnr_origin_forecasts.csv`: component and combined PPNR forecasts for all 20 origins and nine horizons.
- `ppnr_best_components_mape_by_horizon.csv` and `ppnr_best_components_summary.csv`: composite PPNR scores.
- `ppnr_origin_only_ols_training_mape_by_horizon.png`: training-only PPNR MAPE by forecast horizon with the 25% reference line; generated by `Plot_OLS_origin_only_PPNR_training.R`.
- `stage2_0to6_shortlist20_*.csv`: all valid expanded candidate model results, including horizon-specific MAPE/MAE.
- `top100_*.csv`: shorter rankings for review.
- `metadata_*.csv`, `completion_status.csv`, and `progress.log`: search counts, completion, and progress.
