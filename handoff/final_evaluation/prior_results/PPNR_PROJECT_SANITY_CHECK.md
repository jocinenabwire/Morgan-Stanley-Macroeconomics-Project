# Morgan Stanley PPNR project sanity check

21 November 2026 · Local `Forecasts` checkout at commit `6d2b725` plus subsequent local analysis

**Assessment.** The four-component Y-9C dataset and accounting identity check out. The saved VAR forecasts and Wald calculations reproduce. The project still needs work before it can defend a nine-quarter forecast below the 25% error target or present a Fed scenario result. I found a material timing bug in the latest four-component OLS run and verified that the best-looking holdout hybrid was selected after scoring that holdout.

This is a diagnostic review. The model code and saved project results were preserved. The corrected-timing scores below are a scratch rerun of four fixed formulas, not a new model search or a new holdout.

## What checks out

| Area | What I checked |
|---|---|
| Y-9C data | Rebuilt all four outcomes directly from the archived Morgan Stanley FR Y-9C fields for RSSD 2162966. All 71 quarters from 2009 Q1 to 2026 Q3 match the saved split. Income and expense flows are converted from year-to-date values inside each calendar year. Balance-sheet stocks are quarterly snapshots. PPNR reconciles as II − IE + NIR − NIE in every quarter. |
| Chronology | The split is 62 quarters through 2024 Q2 plus nine quarters from 2024 Q3 through 2026 Q3. The common W32/H9 rolling grid has 20 forecast origins from 2017 Q2 through 2022 Q1. The latest origin is 2022 Q1 because its ninth forecast lands in 2024 Q2. |
| Recursive forecast mechanics | The newer four-component OLS code fits on rows through each origin and uses its own predicted outcome lag after the first forecast. The saved VAR recursively generates its included macro and outcome series. The OLS timing defect below uses stale data rather than realized future observations. |
| VAR and firm-specific tests | The earlier independent refit matched seven VAR specifications, 230 coefficient rows, eight Wald tests and the saved baseline forecasts. Total assets growth passed the ADF/KPSS screen used in the project. Its strongest association, with non-interest income, had conventional Wald p = 0.0056 and HC3 plus Holm p = 0.0706. Assets worsened the training forecast comparison and the augmented non-interest endpoint fit remained unstable. |

Throughout this note, **NIR** is non-interest income and **NII** is net interest income (II − IE).

## Problems that affect the conclusions

### 1. The latest four-component OLS search has a one-quarter timing bug

The fitting panel already stores the previous quarter’s predictor against each target quarter. The forecast builder treats those stored values as unlagged source data. At a forecast origin of 2017 Q2, for example, the first forecast for 2017 Q3 uses the 2017 Q1 10-year Treasury yield of 2.5%, instead of the 2017 Q2 yield of 2.3%. It also subtracts the starting value from itself, so the first forecast receives a yield change of zero instead of −0.2 percentage points. The same pattern applies to other difference and growth predictors.

I reproduced the saved scores first. I then rebuilt the forecast inputs directly from the raw macro and balance-sheet series through each origin, using the actual latest change for the first lagged input and the same AR(1) or last-value rules for later inputs. The regression formulas, estimation windows and evaluation dates were identical.

| Training MAPE, 20 common origins and nine horizons | Saved timing | Corrected timing, same formulas |
|---|---:|---:|
| Interest income | 30.21% | 34.00% |
| Interest expense | 85.52% | 93.84% |
| Non-interest income | 11.01% | 13.14% |
| Non-interest expense | 6.34% | 12.22% |
| **Combined PPNR** | **40.88%** | **60.93%** |
| PPNR, ninth horizon only | 68.76% | 78.20% |

The revised scores show how much timing matters. The original search rankings would need to be regenerated after the fix because the best formulas could change. The separate earlier II-only origin-based script constructs its path from the unlagged source and uses the previous quarter as its change anchor. The defect above is in the shared builder used by the newer four-component search and summary.

Evidence: [lagged panel construction](../../Modeling_II_origin_only_training.R), [four-component forecast builder](../../Modeling_OLS_origin_only_all_components.R), [saved OLS winners](../../results/ols_origin_only_stage2_expanded_20261121/best_component_models.csv).

### 2. The 7.23% hybrid is a useful exploratory result and has already used the holdout for selection

I recalculated the accounting sum and MAPE for all 96 scored configurations, which produced 63 distinct PPNR forecast paths. The 7.23% model was chosen by ranking those same nine realized holdout quarters. Its individual component errors were larger than its net error suggests. The sum of absolute component errors averaged **$5.82bn per quarter**, while the aggregate PPNR MAE was **$0.43bn**. Offsetting errors are mathematically valid and can improve an aggregate. The present result does not establish that the offsets recur or that the individual components are accurate.

The holdout script also does not evaluate the exact four OLS formulas selected by the group as one fixed set. It uses earlier search winners for II and an NIE formula that adds subordinated debt. The group’s documented NIE formula has five terms and excludes that variable. The holdout IE and NIR formulas do match the recorded choices. Also, the hybrid file’s “OriginOnly” label refers to the II variant. IE, NIR and NIE in those rows still use the older formulas selected on conditional training backtests, with projected inputs substituted at holdout time.

For the original fixed VAR, preserve the saved 40.83% result as a historical holdout score. Future model decisions informed by this period cannot use it as fresh independent confirmation.

Evidence: [holdout mix ranking](../../results/ppnr_holdout_ols_hybrid_20261120/all_ols_var_ppnr_component_mixes.csv), [holdout code](../../Forecast_PPNR_holdout_OLS_and_mixes.R), [group-selected OLS formulas](../../SELECTED_OLS_COMPONENT_MODELS.md). See also [Cawley and Talbot on selection bias](https://www.jmlr.org/beta/papers/v11/cawley10a.html).

### 3. The benchmarks are competitive, and the selected VAR failed its final stability check

I ran three simple direct PPNR benchmarks at the same historical origins and the same holdout origin. Each benchmark uses past PPNR only. These benchmark scores are descriptive. I did not use the holdout to choose among them.

| Forecast | Training MAPE | Training MAE | Holdout MAPE | Holdout MAE |
|---|---:|---:|---:|---:|
| Repeat last observed PPNR | 28.69% | $1.02bn | 27.23% | $1.72bn |
| Repeat the last observation for each calendar quarter | 28.82% | $1.07bn | 40.27% | $2.42bn |
| Direct PPNR AR(1), 32 quarters | 41.07% | $1.57bn | 37.17% | $2.31bn |
| Saved component-pair VAR, 32 quarters | 44.36% | $1.54bn | 40.83% | $2.51bn |

The non-interest VAR was stable at the 20 training origins used for selection, but its largest root at the actual 2024 Q2 endpoint was **1.0409**. The code reports the flag and still produces a forecast. The interest endpoint fit was stable (root **0.7456**). Define a stability and plausible-path check before scoring. If the fit fails, use a fallback chosen on training data or report the specification as ineligible.

We should also define the 25% target before the next comparison. On these same nine quarters, the last-value benchmark has **27.23% quarterly MAPE**, **29.34% absolute error on the cumulative nine-quarter dollar total**, and **3 of 9 quarters within 25%**. These are different measures. The working default should remain the agreed average quarterly MAPE, with ninth-quarter error, dollar MAE and the cumulative error reported separately.

Evidence: [final VAR manifest](../../results/ppnr_holdout_var_composite_20261120/selected_model_manifest.csv), [VAR window comparison](../../results/var_window_sensitivity_training_20261116/ppnr_performance_by_window.csv), [VAR package stability documentation](https://bpfaff.r-universe.dev/vars/doc/manual.html).

### 4. Older conditional OLS scores, W32 and statistical diagnostics need narrower claims

- **Forecast information.** The older conditional fits use data realized after their forecast origin. For legacy II, a one-quarter predictor lag makes the first forecast compatible with the origin, but by later horizons the actual predictor belongs to a future quarter. The earlier IE and non-interest backtests use same-quarter realized predictors. The conditional OLS lines in the training comparison therefore have more information than recursive VAR lines. They are useful for estimating relationships with an input path supplied. They are unsuitable for ranking unconditional nine-quarter forecasts against VAR. The corrected backtest must also distinguish quarter labels from actual Y-9C release dates and macro vintages if the claim is a fully real-time backtest.
- **Window choice.** W32 is a reasonable starting point, with stronger results in several legacy conditional summaries. It is not a robust universal winner. In the selected VAR composite, W28 narrowly beats W32 on training MAE ($1.537bn vs $1.541bn), while W32 has lower RMSE ($2.362bn vs $2.395bn). The VAR window study refits W32-selected formulas at W24/W28. The group-selected II formula’s legacy conditional MAPE is 11.97% at W20 versus 14.64% at W32 on common origins. Recheck W24/W28/W32 for a fixed shortlist and one information rule after the timing fix.
- **Selection volume.** The 20 rolling origins produce 180 error cells but just 28 different outcome quarters. The outcomes overlap, and the same errors were used to select among many models and report the winners. Report that uncertainty explicitly. A small prespecified shortlist with an honest later comparison is more useful than another very large search.
- **Diagnostics.** The historical II winner used in the hybrid has maximum training VIF near 612. The user-selected W32 II and IE formulas have maximum rolling VIF of 27.04 and 13.45. VIF is a warning about fragile coefficients, especially for stress sensitivities. The saved conditional OLS residual diagnostics flag serial correlation and/or heteroskedasticity in several fits. Those p-values belong to the corresponding models, so rerun the diagnostics on whichever candidates survive. Several OLS candidates retain nonstationary levels by design. Use those results cautiously for inference and compare changes or growth rates before retaining a levels model. The saved Johansen II–IE tests at level VAR lags 2 and 3 did not reject rank zero at 5%. They provide no affirmative basis for a VECM.
- **Regime coverage.** The final complete rolling origin, 2022 Q1, has little post-hike information in its estimation window. Training median quarterly interest expense was $1.31bn before 2022 and $9.28bn from 2022 through 2024 Q2. The rolling errors can show what happened through the rate regime change, but there are few independent opportunities to learn that newer regime from before the origin.

Evidence: [conditional OLS results and diagnostic notes](../../results/ols_ppnr_training_20261120/README.md), [legacy windows](../../results/window_sensitivity_figures_20261116/regression_window_summary.csv), [VAR window scope](../../results/var_window_sensitivity_training_20261116/README.md), [Johansen results](../../results/var_training_20261116/johansen_trace_II_IE_training_only.csv), [rolling origin evaluation](https://otexts.com/fpp3/toolbox.html#time-series-cross-validation).

### 5. The Fed deliverable and handoff still need to be assembled

The current model outputs use historical Fed Actual inputs or predict their own macro paths. I did not find a current output that supplies the official 2025 severely adverse path to the four components. The Fed scenario starts from 2024 Q4 and covers **2025 Q1–2027 Q1**, a different nine-quarter period from the historical holdout. Use one macro path across the four components and document how the balance sheet evolves with it. Describe the output as a forecast of the project’s four-component FR Y-9C PPNR measure. The Fed uses additional data and separate operational-risk and OREO models, so its published PPNR is a reference, with differences in construction to explain.

The latest holdout, origin-only OLS and VAR reporting scripts were untracked in the inspected checkout. The commit contains the data and earlier training work. For submission, bundle the necessary later sources and inputs, provide a single documented run sequence and capture R package versions. This check used local Git tracking status. I did not verify a separate teammate checkout.

Official references: [2025 Fed scenario data](https://www.federalreserve.gov/supervisionreg/dfa-stress-tests-2025.htm), [2025 projection dates](https://www.federalreserve.gov/publications/2025-june-supervisory-stress-test-methodology-appendix-b.htm), [how the Fed models PPNR](https://www.federalreserve.gov/publications/2025-june-supervisory-stress-test-methodology-descriptions-supervisory-models.htm).

## What I would do next

1. **Fix the predictor time alignment first.** Build future inputs from unlagged source series and store both the source quarter and target quarter. Add a small check that H1 uses the origin-quarter level and the origin-quarter change for a one-quarter lagged predictor, and that replacing all source observations after an origin leaves its forecasts unchanged. Verify the four exact group-selected specifications and document how each interaction or balance-sheet input gets its forecast path.
2. **Run a small common-origin comparison.** Start with last value and seasonal last value, the fixed economic OLS formulas, and a parsimonious stable VAR or dynamic regression. Declare the windows, metrics and fallback in advance. Report per-component and combined errors, including the signed offset between II and IE. Before any fresh data arrive, freeze one candidate and a benchmark. If no untouched nine-quarter block exists by the deadline, label it explicitly and present the historical holdout as already inspected.
3. **Focus on interest expense and the interest margin.** Try a simpler model linking funding volumes and costs, or a direct net-interest-income challenger to test whether subtracting two large gross forecasts is magnifying error. Use the direct challenger as a reasonableness check while retaining the four components as the required deliverable. Compare component stability and economic signs. Revisit a VECM only if a small economically motivated set has consistent evidence of integration order and cointegration.
4. **Run the stress scenario once the historical comparison is clear.** Feed the official macro path into the frozen model, document the balance-sheet assumptions, show the four component paths and quarterly and cumulative PPNR, and make clear which effects are predictive associations. For Week 5, prioritize one clean rerun, a clearly labeled forecast comparison, and a reproducible draft. For Week 7, present the scenario results, model diagnostics and limitations.

## Verification boundaries

The audit recalculated the data identity, the four fixed OLS formulas under two timing rules, all saved hybrid MAPE arithmetic, and the simple benchmarks. I reused the independently reproduced VAR statistics from the prior report audit. I checked the original source extract against project outputs rather than downloading all FFIEC filings anew. I did not rerun the full regression search, independently refit all historical conditional specifications, or run a new Fed scenario.

