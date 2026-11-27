# Morgan Stanley PPNR Canva review

PNG files are 1920 × 1080. Page numbers below refer to the current 16-page Canva deck, before inserting the two new slides.

| PNG | Placement |
| --- | --- |
| 05 Forecast design | Replace current slide 5. |
| 06 Market context dates | Replace slide 6 only if you want the dates beside the later-start label. The market context and data are the same. |
| 07 Before shortlisted OLS | Insert immediately before current slide 7. |
| 07 Component benchmarks | Replace current slide 7. It keeps the original point and labels the two comparisons explicitly. |
| 08 Before hybrid specification | Insert immediately before current slide 8. |
| 08 Hybrid training backtest | Replace current slide 8. |
| 13 Conclusion | Replace current slide 13. Use it to close the main presentation. |
| 14 GDP gap revenue | Replace current slide 14. |
| 15 Archived input challenger | Replace current slide 15. |

The stress-research page currently at slide 16 can be omitted. If the team wants the earlier Fed scenario comparison available for questions, keep those charts in backup. The repeat-interest hybrid has no rate-repricing channel, so it should not be presented as the stress model.

## Slide 5 — Forecast design

> We began with models we could explain economically. Interest income might depend on rates and loans, and interest expense might depend on rates and funding balances. Hand-building the equations was useful, but slow and sensitive to which combinations we guessed. We tested the variables for stationarity and built a pool of levels, quarterly differences and log differences. The OLS search allowed up to six terms, counting any lag of the dependent variable. The recorded 38.8 million OLS fits and 11,000 VAR fits include re-estimation at forecast starts and, where applicable, different windows. With just 62 quarters of training data, we kept the VAR systems small because each extra variable and lag adds parameters to every equation.
>
> The recorded OLS window grid was 12, 16, 20, 24, 28 and 32 quarters. Four and eight quarters were too short for the full search. Six terms plus an intercept require seven coefficients, which leaves one residual degree of freedom at eight observations. On the matched 20–32-quarter comparison shown, 32 had the best MAPE for both gross interest components. It was our working window. The separate VAR composite comparison used MASE and slightly favored 28 quarters for aggregate PPNR. Rolling backtesting means we move the forecast start forward one quarter, fit on the previous 32 quarters and make a new nine-quarter forecast. The 20 complete training paths overlap. In the earliest fits, many training quarters had rates near zero. A model that looked accurate there could miss when rates moved sharply.

[OLS and VAR window comparisons](../../results/window_sensitivity_figures_20261116/README.md) · [Documented search counts](../README.md)

## Before slide 7 — The four selected OLS equations

> These are the four OLS equations we selected for economic plausibility and tested together. The slide shows the response transformation, every explanatory term, and the R² and adjusted R² from the 32-quarter equation fits ending in 2024 Q2. The equity index is the Dow Jones Total Stock Market Index. CRE is commercial real estate. Interest income uses one-quarter-lagged external inputs. The other equations use projected same-quarter inputs. Any lagged dependent variable uses the model’s own forecast after the first step. We forecast the external inputs with an AR(1) from each origin. Training MAPE uses 20 complete rolling starts and holdout MAPE uses a single 2024 Q2 start. The dashed holdout path repeats the 2024 Q2 PPNR level of $4.153bn.
>
> Even with R² near one for the two interest equations, the selected OLS combination scored 67.11% PPNR MAPE on the full holdout, against 27.23% for the benchmark. Earlier search rankings benefited from realized predictor paths in some runs. This slide uses the corrected timing and projects predictors. The separate frozen VAR combination scored 40.83%. Its interest VAR(2) used changes in interest income, second log differences in interest expense, and changes in Treasury term and BBB credit spreads. Its non-interest VAR(3) used changes in non-interest income, log growth in non-interest expense and changes in the 10-year Treasury yield. The non-interest system showed an unstable root of 1.041 at the holdout origin. An earlier OLS–VAR mix ranked on the holdout itself, so that comparison was exploratory.

[Exact OLS terms and timing](../../OLS_TRAINING_TIMING.md) · [Saved historical holdout paths](../../results/ppnr_rolling_holdout/all_forecasts.csv) · [VAR fit statistics](../../results/var_specifications_and_wald/equation_fit.csv)

## Slides 7 and 8 — From the shortlist to the hybrid

> The component comparison asks what each forecast adds relative to repeating its own last reported value. The four selected OLS equations lost against that comparison over all 20 training starts. On seven later starts (2020 Q3–2022 Q1), the simpler direct net-interest model with rates had 22.75% net-interest MAPE, against 11.07% for repeating it. The two compact non-interest OLS equations made small gains. The direct model’s gross interest income could beat its own benchmark in that slice. We froze both gross interest lines to preserve the more accurate net-interest forecast.
>
> In the hybrid, the equity-index log change drives the non-interest income equation and the quarterly CRE price-index change drives the non-interest expense equation. Each also includes its own lagged quarterly change and an intercept. Future equity and CRE index levels are held fixed, so the market regressors are zero along the historical forecast paths. We update the lag with the predicted change and add the changes cumulatively to the origin level. That can produce a nearly straight path after the first few forecasts. The forecast dynamics come from the fit and the input assumptions.
>
> The hybrid ran at 28.35% MAPE versus 28.69% for repeating PPNR across all 20 starts. On seven later starts (2020 Q3–2022 Q1) it ran at 23.66% versus 34.20%. Those starts helped motivate the hybrid design. Its full nine-quarter holdout then scored 34.65% versus 27.23% for repeat-last. Non-interest income was $2.78bn below actual per quarter on average.

[Component comparison and training scores](../../results/ppnr_component_repeat_training/README.md) · [Hybrid holdout methodology](../../Run_PPNR_repeat_interest_holdout.R)

## Slide 14 — GDP-gap revenue model

> This is a model for total non-interest income only. Start from the non-interest income equation that predicts its quarterly change using its previous change, log growth in the Dow Jones Total Stock Market Index, and lagged credit tightness, vacancies per unemployed person, and financial-sector wage growth. Add the year-on-year change in the gap between real GDP and a trend growing at 2% per year. A positive change means real GDP has risen relative to the trend. Future GDP-gap and credit and labor controls are projected from history at each start. The historical revenue forecast assumes zero future equity log growth. The equation generates cumulative revenue changes in dollars. The resulting revenue forecast gets 50% weight, with 50% on the trailing eight-quarter mean.
>
> At each forecast lead, the charts average absolute percentage errors across the starts in that panel. The headline scores average leads 1–9 as well. Across all 20 starts, the GDP-gap model scored 11.21% versus 13.54% for the earlier eight-quarter blend. The same credit-and-labor equation without a GDP term scored 12.08%, so the matched improvement attributable to adding the fitted GDP term is 0.87 percentage points. On seven later starts (2020 Q3–2022 Q1), the GDP-gap model and earlier blend were nearly tied at 10.57% and 10.60%. The matched no-GDP equation was better on those starts at 9.89%. Present this as mixed training evidence for adding the GDP signal.

[Revenue model code](../../Run_frozen_NIR_GDP_gap_training.R) · [All comparison scores](../../results/ppnr_frozen_nir_gdp_gap/scores.csv)

## Slide 15 — Archived-input challenger

> This later PPNR candidate combines three blocks. For net interest, estimate changes in the annualized net-interest-to-assets ratio using its lag and changes in the three-month Treasury rate and term spread. Apply 25% of the cumulative modeled margin change to the starting asset base and add it to the origin net-interest value. For non-interest income, average two projected revenue paths, one using the change in the 2% trend gap and one using a Hamilton-style GDP gap. Each revenue path includes equity growth, credit tightness, vacancies per unemployed person and wage growth. Half the weight of each path is on the trailing eight-quarter mean. For non-interest expense, give 75% weight to the compact equation and 25% to a cost estimate using a recent compensation-to-revenue share and an inflation-adjusted path for other expenses.
>
> Both compared versions use the same equations and archived GDP observations. The 19.16% versus 20.15% comparison changes only the credit and labor inputs from revised series to releases archived at the start. The 28.69% comparator repeats the last observed PPNR. The chart shows PPNR MAPE at each lead on seven later starts (2020 Q3–2022 Q1). At quarter nine, the challenger scores 28.54% versus 42.87%. The 25% dotted line is an error reference. The candidate benefited from repeated development on the training history. Its holdout has not been scored. Archived macro inputs address selected release-timing issues. The firm data still follow a quarter-end convention.

[Challenger model code](../../research_training_20261122/followup/origin_model.R) · [Matched vintage comparisons](../../research_training_20261122/followup/alfred_control_scores.csv) · [Later-start scores by lead](../../research_training_20261122/followup/frozen_stability_by_lead_later.csv)
