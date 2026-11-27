# Recent Morgan Stanley PPNR work

## Current decision

Use the **year-on-year change in real GDP's gap from a 2% growth trend** as the preferred non-interest income addition from training. It extends the frozen credit, vacancies, and wage-growth model. Use the `Projected` variant, which estimates the GDP path from the origin. In the GDP script the model is named `2% trend gap year-on-year change`.

Give equal weight to all 20 complete nine-quarter training origins from 2017 Q2 to 2022 Q1. The GDP addition lowers non-interest income MAPE from **12.08% to 11.21%** and dollar MAE from **$1.33bn to $1.21bn** across those origins. For quarters 7–9, MAPE falls from **12.38% to 11.05%**. It wins at 13 of 20 origins. On the seven later origins the prior frozen model performs better, **9.89% vs. 10.57%**, and the GDP model still misses the 2022 revenue drop. The preferred specification is a training result. The GDP model is evaluated in the separate GDP backtest. The original frozen forecast function is the comparison model for that experiment.

[GDP comparison](results/ppnr_frozen_nir_gdp_gap/gdp_gap_full_training.png) · [Full GDP scores](results/ppnr_frozen_nir_gdp_gap/scores.csv)

## Ideas tested and what we learned

| Question | What we tested and found | Evidence |
|---|---|---|
| Would long-run equity and CRE growth fix the compact revenue or expense forecasts? | Projected independent index growth rates instead of flat paths and searched for the best pair. On the later seven origins, the long-run CRE path slightly improved expense, while long-run equity growth amplified revenue overprediction. Growing both increased PPNR MAPE from 19.48% to 27.38% for the direct-net-interest setup. Rate pairs chosen chronologically did not transfer well. | [All horizons and growth assumptions](results/ppnr_noninterest_index_growth/scores.csv) |
| How did the repeat-interest hybrid perform on the historical holdout? | The original project compared one nine-quarter path and five later shorter paths. View the prior evaluation only after freezing any new forecast. | [Prior evaluation](final_evaluation/prior_results/ppnr_rolling_holdout/PRESENTATION_PLAN.md) |
| Why emphasize the last seven paths, and what about the earlier rate cycle? | The latest seven complete origins start in 2020 Q3–2022 Q1. Their start-to-end effective federal funds rate increases range from 356 to 525 basis points. The sample also includes targets from the **2015–18 hiking cycle**. Doubling the weights of the later origins gives the late group 14/27, or 51.9%, of the weight. The eight-quarter revenue blend with flat net interest leads the archived PPNR candidates under both equal and double-late weighting. Keep all 20 as the primary comparison and use the late or rate-cycle subsets to diagnose sensitivity. | [Word research plan appendix](Research_Plan_Macro_Project.docx) · [Weighting results](results/ppnr_training_origin_weights/weighted_model_scores.csv) · [Fed cycles and origins](results/ppnr_revenue_cycles_training/fed_cycles_and_training_origins.png) |
| Can simple cyclical indicators make the revenue path respond to the economy? | Tested GDP and activity, bank credit, payrolls and unemployment, Treasury net issuance, and firm assets. Credit conditions helped a direct revenue regression, but the eight-quarter blend still beat it. Treasury issuance helped in the earlier hiking episode and lost its advantage in the later one. Damped recent growth alone also lost to the blend. | [Cycle comparisons](results/ppnr_revenue_cycles_training/scores.csv) · [Chart](results/ppnr_revenue_cycles_training/cycle_revenue_forecast_comparison.png) |
| Do output gaps and labor-market variables help components? | Constructed GDP gaps around trend and potential, and tested them along with loan and payroll gaps, wages, and labor tightness. Compensation was **61.1%** of quarterly non-interest expense on average. Financial wages plus payroll slack improved compensation and aggregate expense across all 20 origins. That improvement did not persist on the seven later origins. GDP gap levels alone did not improve the best revenue benchmark. | [Output-gap and compensation methods](results/ppnr_component_output_gaps_training/README.md) · [Component scores](results/ppnr_component_output_gaps_training/scores.csv) |
| Can combinations add information to our existing models? | Ran **5,203 fits** for non-interest income, expense, and compensation. Credit tightness, vacancies, and wage growth gave the preferred double-late revenue challenger. The full-training finalists improved on their references. Selecting the challengers using only earlier completed paths failed to beat the existing revenue blend and expense VAR on the later seven. | [Model comparison and validation](results/ppnr_noninterest_cycle_combinations_training/README.md) · [Chronological selection scores](results/ppnr_noninterest_cycle_combinations_training/rolling_selection_scores.csv) |
| Did the frozen credit-and-labor revenue forecast move enough? | The fixed model lowered later revenue MAPE from **10.60% to 9.89%** against the eight-quarter blend. Its average absolute movement from quarters 1 to 9 was **$0.24bn**, versus **$0.08bn** for the blend and **$1.20bn** for actual revenue. It matched the direction in two of seven forecasts. The GDP-gap-change test above was the follow-up to this flatness. | [Specification and seven revenue paths](results/ppnr_frozen_noninterest_income/README.md) · [Path chart](results/ppnr_frozen_noninterest_income/later_training_revenue_paths.png) |

## How to reproduce the recent work

Run these scripts from the repository root. The scripts reuse local archived forecasts from the earlier rate-regime, net-interest repair, split non-interest, and component-repetition runs. The raw macro downloads are under `data_splits/training_macro/cycle_indicators` and `data_splits/training_macro/output_gap_indicators`. The latter contains the GDP, potential GDP, loan, wage, and labor series. The training work uses historical data vintages as stored in those files.

1. [Long-run index growth](Run_PPNR_noninterest_index_growth.R)
2. [Repeat-interest holdout](Run_PPNR_repeat_interest_holdout.R) and [training and holdout charts](Plot_PPNR_repeat_interest_training_and_trend.R)
3. [Origin weights](Run_PPNR_training_origin_weights.R)
4. [Cycle indicators](Run_PPNR_revenue_cycles_training.R) and [cycle charts](Plot_PPNR_revenue_cycles_training.R)
5. [Component output gaps](Run_PPNR_component_output_gaps_training.R) and [compensation chart](Plot_PPNR_component_output_gaps_training.R)
6. [Non-interest combinations](Run_PPNR_noninterest_cycle_combinations_training.R) and [comparison chart](Plot_PPNR_noninterest_cycle_combinations_training.R)
7. [Frozen non-interest income model and charts](Run_frozen_PPNR_noninterest_income_training.R)
8. [GDP-gap follow-up](Run_frozen_NIR_GDP_gap_training.R) and [all-origin GDP chart](Plot_frozen_NIR_GDP_gap_training.R)

On 22 November 2026, a clean temporary copy ran all 13 recent R analysis and plotting scripts using the saved local inputs. Nine key CSV files matched byte for byte, and nine charts were recreated. This verifies the recent calculations from the archived inputs. The main brute-force searches have their own run logs and result files.

## Local and Git status

The files above are in the local `Forecasts` checkout. At the time of this check its committed HEAD was `80d7bde`. The recent scripts, generated results, macro snapshots, and updated research plan are local additions or modifications beyond that commit.
