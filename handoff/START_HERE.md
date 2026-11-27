# Morgan Stanley PPNR research handoff

**22 November 2026 · Forecasts branch · committed base 80d7bde.** This snapshot includes local work beyond that commit.

We are building a nine-quarter forecast of Morgan Stanley's pre-provision net revenue (PPNR) using public FR Y-9C statements, balance-sheet data, and macroeconomic and market indicators. The forecast should have economically interpretable components, compete with simple benchmarks, and support a conditional Fed domestic stress scenario when appropriate.

```text
PPNR = interest income (II) − interest expense (IE)
     + non-interest income (NIR) − non-interest expense (NIE)

Net interest income (NII) = II − IE
Net non-interest income = NIR − NIE
```

Older files occasionally use NII for non-interest income. Use NIR for that line in new work. Check units before joining files. The Y-9C outcome file is in thousands of dollars and many recent forecasts are in billions.

## What to open

| File | Purpose |
|---|---|
| [Research brief](RESEARCH_BRIEF.md) | Independent research assignment, hypotheses, initial papers and evaluation rules |
| [Recent work log](PPNR_RECENT_WORK.md) | What we tried, results, exact scripts and figures |
| [Research plan](Research_Plan_Macro_Project.docx) and [original goals](background/original_project_goals.md) | Project objectives, schedule, and rationale for rate-cycle sensitivity |
| [Selected OLS models](SELECTED_OLS_COMPONENT_MODELS.md), [timing fix](OLS_TRAINING_TIMING.md), and [VAR specifications](results/var_specifications_and_wald/Morgan_Stanley_VAR_specifications_and_Wald_tests.docx) | Equations, diagnostics and a key correction to the backtest |
| [Training outcome split](data_splits/SPLIT_SPEC.md) and [Y-9C data guide](Y9C_Update_Guide.md) | Training calendar and data provenance. Both describe the source checkout. |

The [prior methods memo](background/prior_methodology_ideas.md) and [Fed paper notes](background/prior_fed_ppnr_methodology_notes.md) contain earlier research suggestions. Verify original studies and treat the memos as background. The earlier audit and presentation plan contain prior holdout results and sit under `final_evaluation/prior_results/`. Use the [recent work log](PPNR_RECENT_WORK.md) for the current decision.

## Starting position

- **Primary training comparison.** 62 firm observations from 2009 Q1 through 2024 Q2. Fit fixed 32-quarter windows at 20 common rolling origins from 2017 Q2 through 2022 Q1 and forecast all nine quarters from each origin. Use equal weights. The seven origins from 2020 Q3 through 2022 Q1 are a sensitivity check. Forecast paths overlap.
- **Current non-interest income candidate.** Use the `Projected` variant named `2% trend gap year-on-year change` in [the GDP-gap backtest](Run_frozen_NIR_GDP_gap_training.R). It reduced all-20 NIR MAPE from 12.08% to 11.21% and Q7–Q9 MAPE from 12.38% to 11.05%. The older frozen credit-and-labor model scored 9.89% on the later seven versus 10.57% for the GDP addition. The original frozen function remains the comparison model. These are component-level training results.
- **PPNR benchmark.** Hold total PPNR at its observed origin value across the full path. Also carry forward each component and net subtotal individually to see where modeling adds value. Model the gross interest lines or use the net-interest subtotal once in the accounting identity.
- **Other archived results.** Candidate lists and run metadata for the OLS and VAR searches sit under `results/`. Early conditional OLS tables use realized predictors. The corrected origin-only results use projected inputs. Use the latter as forecasting evidence. Saved scenario results describe a separate exercise conditioned on the prescribed Fed macro paths.

## Run the training analyses

From the extracted `handoff` folder, run this in a terminal with R installed.

```sh
Rscript --vanilla REPRODUCE_TRAINING.R
```

This runs the 11 recent training analysis and plot scripts and regenerates their result tables and figures in place. Use a scratch copy if you want to preserve the packaged outputs. It reuses archived training-forecast inputs from the rate-regime, net-interest and other earlier runs. The package includes older source code and selected outputs for reference. Some earlier scripts and document links expect inputs or results in the original checkout. The bulk-search checkpoints, full model grids and one large intermediate error table are omitted. The runner regenerates the intermediate table.

The copied Y-9C snapshot retains the source filename ending in `2026Q3_source.csv` for compatibility. Its final row is 2024 Q2. The copied selection tables, baseline macro history and balance-sheet inputs also stop at the training cutoff. The nine-quarter holdout is in [final_evaluation](final_evaluation/README.md). **Do not cheat.** Keep the outcome file and prior holdout results out of model design. Use them only to evaluate finished forecasts. Freeze each finalist, its preprocessing, and its full nine-quarter forecast from 2024 Q2 before opening the holdout. Never change a model or baseline in response to the holdout and then report a second score from the same period as independent validation.

## Prompt for the receiving Codex

> Read START_HERE.md, RESEARCH_BRIEF.md, and PPNR_RECENT_WORK.md. Verify the training baseline, then independently research and test how to improve nine-quarter Morgan Stanley PPNR forecasts. Read primary research papers, replicate at least one feasible method, and compare the results to the existing financial benchmarks on the same origins. Start with the non-interest revenue forecast and why it misses turning points, then follow the evidence. Work in a separate research folder and keep a reproducible log of attempts, results, and reasons for promoting or rejecting candidates. Use outcomes through 2024 Q2 for all development and selection. Test how the four components respond to plausible rate, GDP and commercial real estate paths. Freeze the models and their nine-quarter forecast before opening final_evaluation. Do not use any holdout information to choose or improve a model.
