# Morgan Stanley PPNR | When repeating components helps

The simplest challenger repeats the last observed **gross interest income and gross interest expense** and uses the existing compact OLS equations for **non-interest income and expense**. Holding both gross interest lines also holds net interest income fixed and preserves the PPNR identity. The mix improves PPNR on the seven later training origins and on the shorter forecasts started during the hikes. Results are mixed on the earlier origins.

## Component test

The main comparison uses seven nine-quarter forecasts started from 2020 Q3 through 2022 Q1, with 63 origin-by-lead errors and final outcomes through 2024 Q2. Inputs and specifications for the existing models are carried over from the preceding verified training run. At each origin, repeat-last uses that component's observed dollar value in all forecast quarters. NIR denotes non-interest income and NII denotes net interest income (II minus IE).

| Component | Repeat last MAPE | Corrected original OLS (AR1 inputs) | Current direct NII + compact |
|---|---:|---:|---:|
| Gross interest income (II) | 46.13% | 40.78% | 44.78% |
| Gross interest expense (IE) | 70.04% | 69.51% | 107.72% |
| Non-interest income (NIR) | 12.70% | 17.59% | 11.96% |
| Non-interest expense (NIE) | 6.69% | 8.86% | 6.36% |
| Net interest income (NII) | 11.07% | 16.45% | 22.75% |

The best rule depends on the reference model. On the direct model, repeating gross IE or NII helps component MAPE, while the modeled gross income and the two compact non-interest lines have lower MAPE. For gross interest expense, the direct model's dollar MAE is $4.34bn against the repeat-last $4.54bn. Low observed expense in 2020–21 makes percentage errors particularly sensitive. At quarters 7–9, the direct model's gross expense forecast actually wins on both MAPE and dollar MAE. Across the five newer four-quarter starts, the direct model loses to repeating both gross interest lines and wins on the two non-interest lines.

[Component MAPE and dollar MAE, by sample](component_repeat_comparison.csv) · [Later horizons by component](later_component_by_horizon.csv)

## Assembled forecasts

The candidate keeps the original compact OLS equations. For revenue, it predicts quarterly changes from the previous change and equity-index growth. For expense, it uses the previous change and the change in the CRE price index. Those market levels are held flat after the origin in this historical run, so projected growth and price changes are zero. The OLS intercepts and own-lag terms still generate varying forecasts. The two interest expenses and revenues are combined with the non-interest forecasts as quarterly PPNR.

| Model | All 20 H1–9 MAPE | Early five H1–9 | Later seven H1–9 | Later Q7–9 | Newer five H1–4 |
|---|---:|---:|---:|---:|---:|
| Repeat last PPNR | 28.69% | 19.03% | 34.20% | 46.67% | 22.84% |
| Corrected original OLS (AR1 inputs) | 37.90% | 47.34% | 45.90% | 67.34% | 30.94% |
| Direct NII + compact | 27.77% | 34.19% | 19.48% | 22.15% | 20.30% |
| **Repeat both interest lines + compact non-interest** | 28.35% | 31.32% | **23.66%** | 27.81% | 20.47% |
| Select direct or repeat at each origin using completed paths | 25.65% | 19.03% | 25.52% | 32.88% | 19.00% |

The fixed mix cuts later PPNR dollar MAE from $1.11bn to $0.78bn and matches the benchmark's $0.30bn net interest MAE. Its early-period loss and narrow gain across all 20 origins matter. The later dates motivated the fixed rule and are part of its evaluation. No independent validation is implied.

The individually best gross-line selection for the original OLS uses OLS interest income and expense, plus repeat-last for both non-interest lines. Its later PPNR MAPE is 48.11%, above both unmodified OLS (45.90%) and repeat-last PPNR (34.20%). Replacing only OLS non-interest income gives 27.16%, while replacing only OLS gross interest income gives 27.94%. Both are retrospective substitutions on the later origins. Gross II and IE can each score better while their difference, net interest income, scores substantially worse.

The chronological version chooses repeat-last or the existing forecast for net interest, non-interest income and non-interest expense at each origin. It uses up to seven prior paths whose ninth quarter had already occurred at that origin. Until five completed paths are available it defaults to repeating all components. A repeat-last net-interest choice carries both gross lines forward. A modeled net-interest choice uses both original interest paths. An early-fixed comparison using the first five complete origins scores 26.88% on the seven later paths. That early rule uses the original direct net-interest model and repeats both non-interest components. The sample is still small and the later windows overlap.

A constant interest block is a historical forecast challenger. The Fed scenario analysis still needs interest income and expense that respond to the prescribed macro path.

[PPNR chart](repeat_last_component_test.png) · [All assembled tests and component errors](assembled_model_scores.csv) · [PPNR by horizon](assembled_ppnr_by_horizon.csv) · [Origin-by-origin choices](origin_selected_component_choices.csv)

## RStudio

Run from the project root after generating the earlier rate-regime training forecasts.

```r
source("Run_PPNR_component_repeat_training.R")
source("Plot_PPNR_component_repeat_training.R")
```

The only scoring input is the existing training forecast table ending 2024 Q2. The output CSVs reproduced in a separate directory containing just that table and the scoring script.
