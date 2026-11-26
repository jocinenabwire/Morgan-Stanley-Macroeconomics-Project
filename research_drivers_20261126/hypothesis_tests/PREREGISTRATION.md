# Pre-registration: two-block PPNR (NII + NNI) versus the four-component benchmark

Written 2026-11-26, before any model in this folder was fitted or scored. Training data only: 2009 Q1 to 2024 Q2. No file with post-2024 Q2 outcomes was opened (see section 0.4).

## 0. Data, origins and conventions

0.1 **Quarters and origins.** 62 training quarters. Origins are the 20 quarters o = 2017 Q2 ... 2022 Q1 (sample indices 34 to 53), exactly as `research_training_20261122/followup/check_estimation_windows.R`. Lead h = 1..9 targets o+h; the last target is 2024 Q2. "Later seven" origins = origins from 2020 Q3 to 2022 Q1 (indices 47 to 53), as in the follow-up scripts.

0.2 **Information set.** At origin o we use all data through quarter o (the origin-quarter Y-9C and market averages count as known, the same convention as `origin_model.R`). Nothing after o is used in estimation.

0.3 **Estimation window.** 32 most recent quarterly transitions t = o-31 ... o. Each transition's regressors are the previous quarter's values, so levels are needed back to index o-33 (index 1 = 2009 Q1 is sufficient for all 20 origins). This is the same convention `project_margin_change` uses in `origin_model.R` (32 rows of differences, each with its own lag).

0.4 **Firewall (strict).** Inputs are restricted to:
- `data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv` (USD thousands; II, IE, NIR, NIE, NII, PPNR);
- `research_drivers_20261126/haiku_episode_angle/data_public/ms_lines_quarterly_2009Q1_2024Q2.csv` (line items, total assets, domestic interest-bearing deposits);
- FRED files in `data_public/` (downloaded with end date 2024-06-30; quarterly averages computed by us, see 0.6);
- `2025-Table_1A_Historic_Domestic.csv`, read only for its first 194 data rows (1976 Q1 to 2024 Q2), as `origin_model.R` does; the file's post-2024 rows are never read;
- `Morgan_Stanley_Balance_Sheet.csv`, first 62 rows only;
- followup benchmark inputs: `origin_model.R`, `net_interest_model.R`, `gdp_revenue_model.R`, `alfred_control_inputs.R`, `spf_training`, `philadelphia_real_gdp_vintages.csv`, and the saved follow-up forecast CSVs (`alfred_control_forecasts.csv`, `net_interest_forecasts.csv`).

Not opened and not used: `Morgan_Stanley_PPNR_Quarterly_2009_2026.csv`, any `results/*holdout*` folder, any 2024 Q3+ outcome, `revenue_line_composition.csv` (its `Latest_USD_bn` column is post-2024), `y9c_source/*2026Q3*` rows.

0.5 **Units.** Dollar amounts in USD billions. Average assets A_t = (TA_t + TA_{t-1}) / 2, with TA the quarter-end total assets. Ratios are annualised percent of average assets: r_t = 400 * X_t / A_t. Dollar conversion: X_hat = r_hat * A_o / 400, with A_o frozen at the origin. Rates and ratios are in percentage points (pp).

0.6 **Market series.** Rates from Table 1A (3-month and 10-year Treasury, the same series as `origin_model.R`): r3 and r10, slope = r10 - r3. Equity: quarterly average of NASDAQCOM, Δlog NASDAQ = 100 * diff(log(avg)). Credit: quarterly average of BAA10Y, ΔBAA10Y = diff(avg). Volatility: quarterly maximum of VIXCLS (level). Deposits: dep_t = 100 * (interest-bearing domestic deposits / TA), quarter-end, pp.

0.7 **Estimation.** Every VAR is a VAR(1) with intercept, estimated equation by equation by OLS on the window. Point forecasts are iterated recursively for h = 1..9. Cholesky ordering does not affect point forecasts, so none is imposed. Companion-matrix maximum modulus is recorded per origin; values >= 1 are flagged and the origin is kept. Failed fits are recorded, not dropped.

## 1. Targets and benchmarks

1.1 **Targets.** NII = II - IE. NNI = NIR - NIE. PPNR = NII + NNI. The identity is checked against the outcomes file's PPNR column.

1.2 **NII benchmarks.**
- B-NII1 repeat-last NII: NII_o.
- B-NII2 damped margin: the NII block of the project's frozen candidate, i.e. `origin_model.R` `precompute()` with the default `net_method = "Damped margin change"` (25% of the projected margin-change path under the archived SPF short-rate path, 32-quarter window). This is the project's own definition, with quarter-end assets (not average assets). It is not re-specified here.

1.3 **NNI benchmarks** (ratio space, converted with A_o):
- B-NNI1 repeat-last NNI: r_o (equals NNI_o in dollars exactly).
- B-NNI2 trailing four-quarter mean: mean(r over o-3..o), held constant.
- B-NNI3 damped mean: 0.5 * r_o + 0.5 * mean(r over o-7..o), held constant.

1.4 **Frozen four-component candidate (main benchmark).** `origin_model.R` `precompute()` with origin controls = as-of archived credit and labour (`alfred_control_inputs.R`, the "As-of credit and labor" variant in `check_alfred_controls.R`). PPNR = II - IE + NIR - NIE from that run. Reproduction target: 19.16% PPNR MAPE over the 20 origins (saved as 19.1557% in `alfred_control_scores.csv`). It is reproduced both from the saved CSV and by re-running `precompute()` read-only (nothing written to `followup/`).

1.5 **Repeat-last PPNR**: PPNR_o (B-PPNR1). For the damped-margin PPNR benchmark used in H12, the damped NII plus repeat-last NNI is used.

## 2. Models

Δ = quarterly change in the stated variable. Each equation has an intercept.

**NII block** (target r_NII = 400 * NII / A, dollars via A_o):
- A: VAR(1) on [Δr3, Δr_NII]. (Literature H01.)
- B: VAR(1) on [Δr3, Δdep, Δr_NII]. (Episode H4, literature H06.)
- C: VAR(1) on [Δr3, Δslope, Δr_NII]. (Episode H5, literature H04.)
- D: equal-weight average in dollars of A, C and V10, where V10 = VAR(1) on [Δr10, Δr_NII]. (Literature H02.)

**NNI block** (target r_NNI = 400 * NNI / A, dollars via A_o):
- E: VAR(1) on [Δlog NASDAQ, ΔBAA10Y, r_NNI]. r_NNI enters in levels, the reading of the brief (no Δ marked).
- F: VAR(1) on [Δlog NASDAQ, VIX_max, r_NNI], VIX_max in levels (the brief: "quarterly max VIX instead of ΔBAA10Y").
- G: two-equation bridge. VAR(1) on [Δlog NASDAQ, r_NIR] gives r_NIR forecasts and dollar NIR_h = r_NIR_h * A_o / 400. Within each window, OLS gives ΔNIE = a + b * ΔNIR in dollars. Then NIE_h = NIE_{h-1} + a + b * (NIR_h - NIR_{h-1}), with NIE_0 and NIR_0 the origin actuals. NNI_h = NIR_h - NIE_h.

**Rate path.** Rates are forecast by each VAR itself (recursive). No archived SPF path is used in A to G. The damped-margin and frozen-candidate benchmarks use the archived SPF path (the project's convention), so the two sides are not on identical rate information. This asymmetry is declared, not corrected.

**Lag.** Lag 1 throughout. No lag-2 sensitivity is in this list, so none is run. Episode H4 and H5 are lag-2 claims and are reported as not run.

## 3. Tests (in order)

**T0 Line mapping.** Compare the 2Q24 SEC segment figures in the brief (investment banking 1.735bn, asset management 5.424bn, trading 4.131bn, commissions and fees 1.183bn) with the Y-9C line `nir_investment_banking` (C888) = 6.176bn in 2024 Q2, using the official FR Y-9C instructions for Schedule HI item 5 and at least two other quarters. Output `t0_line_mapping.md`. The SEC 10-Q is retrieved if reachable; if not, this is stated and the conclusion rests on the instructions and the Y-9C data.

**T1 Benchmarks** on the 20 origins: B-PPNR1 (repeat-last PPNR), B-PPNR frozen candidate, B-NII1, B-NII2, B-NNI1..3. Reproduce the frozen candidate's 19.16% before using it.

**T2 NII block.** Models A, B, C, D on the 20 origins, pooled and per horizon, against B-NII1 and B-NII2. Impulse test: a one-time +1pp perturbation to Δr3 at h = 1, with all other state values unchanged, propagated by the fitted VAR (no further shocks). Report the NII response in dollars: cumulative 4 quarters and 9 quarters at the final training origin 2024 Q2, and cumulatively over 4 quarters at each of the 20 origins (for literature H14). C: the 3-month shock moves the slope through the VAR, with no extra assumption. Record also the cumulative rate-path response to check that it is a shock.

**T3 NNI block.** Models E, F, G, and benchmarks B-NNI1..3.

**T3b Episode H12 (diagnostic).** Per origin, the project's GDP-gap NIR equation is re-estimated on the window with the project's vintage GDP at that origin (both drivers: "2% gap change" and "Hamilton", as in `gdp_revenue_model.R`), controls as the project codes them, and the project's own equity term (Dow Jones return) included. The baseline must reproduce `GDP_weight` from `forecast_nir_from_gdp()`. Then Δlog NASDAQ is added as an extra regressor. Report the GDP coefficient, its sign and its change with the NASDAQ term. A reference row with no equity term at all is also reported, because H12's wording is "without equity control". No future paths are used.

**T4 Combine and compare.** Every NII x NNI combination: {B-NII2 damped, A, B, C, D} x {B-NNI1, B-NNI2, B-NNI3, E, F, G} = 30 two-block PPNRs (no best-of selection). Each is compared with repeat-last PPNR and with the frozen four-component candidate.

**Diagnostics tied to hypotheses (not new specifications).**
- Episode H1: per origin, OLS of Δr_NII on Δr3 (lag 0) over the window; median coefficient; sign counts; count with |t| >= 2.04.
- Literature H04: sign of the cumulative four-quarter effect of a +1pp slope perturbation on the margin in C (state perturbation as in T2).
- Literature H06: sign of the lag-1 deposit coefficient in B's margin equation, per origin.

## 4. Metrics

For NII, NNI and PPNR, over the origin x horizon cells:
- pooled MAE and RMSE in USD bn (all 180 cells), horizons 1-4 (80 cells), horizons 5-9 (100 cells), later seven (63 cells), all-origin Q7-9 (60 cells), later-seven Q7-9 (21 cells);
- bias = mean(forecast - actual);
- PPNR MAPE (percent) on the same scopes;
- NNI MAPE is not reported (denominator near zero);
- wins per origin: origin-level MAE over the nine leads. A model wins against a benchmark at an origin if its origin-level MAE is strictly lower. Win counts out of 20 are reported for NII, NNI and PPNR;
- paired origin-level test: t-statistic on the 20 origin-level MAE differences (uncorrected). |t| > 2.093 (df 19) is reported as "significant at 5%". Overlapping horizons make origins non-independent, so this is descriptive;
- per-origin unstable-root flags and failed-fit counts.

## 5. Decision and verdict rules

- No two-block PPNR is promoted as the "winner". All 30 combinations are reported. A combination "beats" a benchmark only if pooled PPNR MAE and MAPE are both lower and it wins on at least 11 of 20 origins. Anything else is reported as not beating it.
- Verdicts (hypothesis_verdicts.csv), with IDs prefixed "lit:" (literature file) or "ep:" (episode file) to avoid the clash between the two H-numbering schemes:
  - lit:H01 supported if A beats B-NII1 and B-NII2 on pooled 9-quarter MAE and wins on >= 11 of 20 origins against each. Rejected if pooled MAE is not below B-NII2, or wins <= 10 origins. Otherwise inconclusive.
  - lit:H02 supported if D's pooled MAE is below the median of its three members (A, C, V10). Rejected otherwise.
  - lit:H04 supported if C's pooled MAE is below A's and the cumulative slope effect is positive in >= 11 of 20 origins. Rejected if C is not lower or the sign is negative in most origins.
  - lit:H06 supported if B's pooled MAE is below A's and the deposit coefficient has the same sign in >= 15 of 20 origins. Rejected if MAE does not fall or no stable sign (fewer than 15 of 20 agree).
  - lit:H12 (null) rejected if any of the 30 two-block PPNRs beats both benchmarks (repeat-last PPNR; damped NII with repeat-last NNI) on pooled 9-quarter PPNR MAE and wins >= 13 of 20 origins against repeat-last, with |t| > 2.093. Otherwise supported (null not rejected). The 30-combination multiplicity is noted in the verdict.
  - lit:H14 supported if the cumulative four-quarter NII response is non-negative in >= 15 of 20 origins for A, B and C. Rejected if negative in >= 11 of 20. Otherwise inconclusive.
  - ep:H1 supported if the median lag-0 coefficient has |median| <= 0.2 and the rejection test below does not trigger. Rejected if |median| > 0.3, or the same sign is significant at 5% in >= 12 of 20 origins.
  - ep:H12 evaluated for both GDP drivers. Rejected if the GDP coefficient is still negative with NASDAQ in >= 14 of 20 origins for both drivers (the omitted-variable explanation fails). Supported if the coefficient is non-negative with NASDAQ in >= 14 of 20 origins for both drivers. Otherwise inconclusive. Note: the project's equation already contains the Dow Jones equity return, so the as-coded baseline already has an equity control.
  - All other hypotheses (lit H03, H05, H07-H11, H13; ep H2-H3, H4-H10, H13) are "not run", with the reason recorded.

## 6. Known deviations and limitations (declared before running)

1. Average-assets ratios for the VAR targets, but the damped-margin benchmark keeps the project's quarter-end definition (its own function). Average assets are proxied by (TA_t + TA_{t-1})/2.
2. The VAR uses its own rate forecast; the benchmarks use the archived SPF path.
3. Levels in E and F (NNI ratio, VIX) are a reading of the brief, stated here.
4. The VAR's point forecast has no same-quarter rate response by construction. The same-quarter question is answered only by the ep:H1 regressions.
5. Origin-quarter information is treated as known (project convention). The reporting lag of Y-9C is not modelled.
6. Sample size (32 transitions, up to 4 coefficients per equation) makes lag or variable search unreliable; none is done.
7. Quarterly-average market data differ slightly from the project's Table 1A rate series; both are used as stated.

## 7. Amendment (written before any model was fitted or scored)

- **A_1 convention.** Average assets need TA at 2008 Q4, which is not in the training data. Set A_1 = TA_1 (2009 Q1 quarter-end), so ratios for index 1 are defined. This affects only the first lag row of origin 34 (2017 Q2); the other 19 origins never use index 1 as a lag. The sample and origins are unchanged.
- **T0 sources.** The SEC site returned HTTP 403 to curl, so T0 uses (a) the Schedule HI item 5 text from the FR Y-9C instructions file (federalreserve.gov, June 2008 edition), (b) the consolidated income statement in the local 10-Q extract for the quarter ended 31 March 2023 (which gives 1Q22 and 1Q23), and (c) the 2Q24 figures quoted in the brief. Recorded in `t0_line_mapping.md`.

## 8. Post-run additions (declared after the first model run; reported in RESULTS.md section 7)

1. **Level-shift impulse (post-hoc).** After the pre-registered impulse (one-off +1pp in the rate change, VAR propagation) was run, its rate level drifted to +2.8 to +3.1pp by quarter 4, so it does not implement "+100bp". A level-shift variant (rate change +1 at h = 1, rate forced to baseline after) was added to match the H14 wording. Both are reported. lit:H14 is reported as inconclusive under both definitions.
2. **Descriptive NNI row (post-hoc).** `NNI_FROZEN_IMPLIED` (NIR minus NIE from the frozen candidate) was added to explain the PPNR gap. It is not part of any verdict or pairwise test.
3. **Verdict rules** in section 5 were applied as written, by `make_verdicts.py`. The number of candidates for lit:H12 is 29 (the damped + repeat-NNI cell is the benchmark itself).
