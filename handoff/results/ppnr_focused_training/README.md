# Focused Morgan Stanley PPNR training comparison

## What changed

We compared 35 small component formulas with simple benchmarks. For interest expense, we tested models with the 3-month rate, funding balances and rate-times-balance exposure. The funding measure adds repos, other borrowed money and interest-bearing deposits. We tried flat, anchored AR(1), and damped recent trends for the rate paths, estimated or calculated using only data through each forecast origin. Balance-sheet levels were held flat in this experiment. The other component challengers used small sets of rate, balance-sheet, activity, volatility or equity inputs, with transformations specified in the [model list](candidate_formulas.csv).

Each model used the original 32-quarter window and made nine forecasts at the same 20 training origins. We rejected rank-deficient fits, explosive outcome lags and paths with nonpositive gross components. Within each rate method we kept the two eligible regressions with the lowest dollar MAE for each component, along with last-observed and seasonal benchmarks. A PPNR combination was eligible only if no component's dollar MAE exceeded its own last-observed benchmark by more than 10% on the selection sample. Combinations were ranked on PPNR MAPE after applying that guard. Each run used 760 estimations: 700 OLS component fits, 40 rate AR fits and 20 direct PPNR AR fits. Combining forecasts did not require new estimations.

## What the results mean

| Comparison | Origins | New mix MAPE | Last observed PPNR MAPE | New mix H9 MAPE | Benchmark H9 MAPE |
|---|---:|---:|---:|---:|---:|
| Best mix selected using all training origins | 20 | 23.35% | 28.69% | 34.22% | 33.68% |
| Mix fixed early, evaluated on later training origins | 7 | 32.14% | 34.20% | 46.68% | 42.87% |

The first result clears 25% on the same origins used to choose it. It is a candidate for further comparison. The later check is more informative about whether the improvement carries over. We chose the mix using only five forecast paths whose nine-quarter outcomes were complete by 2020 Q3, then fixed the formulas and rate method before scoring the seven origins from 2020 Q3 to 2022 Q1. The coefficients still refit at each rolling origin. We only had seven later paths, which overlap. The later check shows a small improvement in average PPNR error on the later training origins, with weaker ninth-quarter performance. Neither result establishes an independently validated forecast below 25%.

The all-origin winner uses seasonal interest income, a simple interest expense equation with funding exposure, a non-interest income regression in differences using equity growth and a lagged change, and a non-interest expense regression in differences using lagged changes in trading assets and expense. Interest-expense MAE fell from **$3.00bn** for the previous AR(1)-input OLS to **$2.36bn**, compared with **$2.50bn** for last observed expense. The early-fixed mix used last observed II and NIE, a three-term IE regression with flat rates, and the same NIR formula. In this exercise equity prices were held flat after the origin, so projected equity growth was zero. The NIR result does not establish how it would respond to a supplied equity path. On the later origins the frozen mix’s IE MAE was **$4.48bn**, compared with **$4.54bn** for last observed IE.

The damped-trend rate path in the all-origin winner did not have the lowest standalone rate error. At nine quarters, 3-month rate MAE was 2.38 percentage points for anchored AR(1), 2.68 for flat rates, and 2.91 for damped trends. A better portfolio score can coexist with worse rate projections, so use those path comparisons separately when choosing a rate mechanism.

## What carries forward

Keep the split, timing fix and simple PPNR benchmark. Carry the simpler funding-exposure specification forward as a challenger, with emphasis on horizons 7–9 and expense error in dollars. Retain the benchmark while the forecast advantage remains uncertain. For a later Fed run, pass the common official macro path into the component equations and document the balance-sheet assumptions. The holdout was left alone.

## Reproduce

From the project folder run `Rscript --vanilla Run_PPNR_focused_training.R`. Then use `source("Plot_PPNR_focused_training.R")` in RStudio to recreate the figure. The [score table](comparison_scores.csv), [horizon scores](ppnr_scores_by_horizon.csv), [selected formulas](selected_assemblies.csv), [fit counts](estimation_counts.csv), and [rate scores](rate_path_scores.csv) are saved beside this note.

