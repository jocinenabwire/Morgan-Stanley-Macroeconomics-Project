# What drives Morgan Stanley’s noninterest income and expense?

**Yes, a small VAR is worth doing for historical attribution and scenario analysis.** Model noninterest income (NIR) and noninterest expense (NIE) together as separate series, then derive net noninterest income (NNI = NIR − NIE). In the training fit, the three measured macro and market innovations account for **7.2% of NIR, 8.7% of NIE and 1.9% of NNI** four-quarter forecast-error variance. The bank block accounts for the remainder. Equity is the largest measured macro channel for aggregate NIR and NIE, and affects both in the same direction on impact. Their responses largely cancel in NNI. The C888 fee line shows a stronger, more persistent equity response. It is the best candidate for a short-horizon forecasting test.

**NIE and NIR move together in the same quarter, largely through salaries and benefits.** With NIR ordered first, a one-standard-deviation bank NIR innovation raises NIE/assets by **1.67 bp** on impact, of which **1.56 bp** comes from salaries and benefits. The next-quarter estimate is **−0.21 bp**, with a 95% band of **[−1.71, +1.20] bp**. Ordering NIE first assigns shared contemporaneous bank news to NIE and brings the immediate aggregate NIE response to zero by construction. Neither order reveals a reliable positive expense lag. A compensation bridge is plausible for conditional forecasts with a supplied revenue path. Using lagged NIR to predict NIE on the strength of this decomposition would need new evidence.

**The 2024 Q3–2026 Q3 rise is mostly outside the three measured macro channels.** Using coefficients fitted through 2024 Q2, the cumulative NIR/assets deviation is +72.9 bp-quarters. The bank innovations contribute +73.4 and GDP, equity and credit together contribute −0.6. The conditional path already includes the lagged realized short-rate changes. The dollar-scale bridge also matters. Assets increased **39.6%** from 2024 Q2 to 2026 Q3, and asset growth accounts arithmetically for **+$4.63bn** of the **+$4.50bn** endpoint increase in quarterly NIR. The model’s bank block represents what the measured channels leave unexplained, including omitted common factors, changes in mix, scale or accounting, and genuine firm news.

## 1. What was estimated

| System | Variables in the bank block | Question |
|---|---|---|
| A | NIR and positive NIE | Which shocks reach each side, and what cancels in NNI? |
| B | NNI directly | How do the net result and dynamics change after aggregation? |
| C | A220 trading and C888 combined fees | Does an aggregate NIR result hide stronger line-level exposure? |

The three systems share a macro block of quarterly real GDP log growth, quarter-end Nasdaq Composite log returns, and quarterly averaged Chicago Fed NFCI credit conditions. All include an intercept, quarter indicators and the previous quarter's change in the quarterly-mean 3-month Treasury yield. The rate input is supplied externally. Historical calculations use the realized path. A forecast or scenario can use a flat rate level after the last observation. The decomposition is conditional on this rate path, so the shock shares have no independent monetary-policy column. Rates can still co-move with the identified macro innovations, and holding them fixed rules out endogenous rate responses. The analysis takes the proposed flat-rate premise as a forecasting convention. It contains no new test of the random-walk premise. [Real GDP](https://fred.stlouisfed.org/series/GDPC1), [Nasdaq Composite](https://fred.stlouisfed.org/series/NASDAQCOM), [NFCI Credit](https://fred.stlouisfed.org/series/NFCICREDIT), [3-month Treasury yield](https://fred.stlouisfed.org/series/DGS3MO)

The training period is 2009 Q1–2024 Q2 (62 quarters). The full period ends 2026 Q3 (71 quarters). The baseline one-lag ratio fits have 61 and 70 regression rows. Two lags leave 60 and 69 rows. Even in five variables with one lag, the unrestricted bank equations have ten coefficients each. The two-lag version has fifteen. The macro equations omit bank lags. The design also imposes contemporaneous block exogeneity, so a Morgan Stanley shock cannot move the aggregate variables. The restriction is reasonable as a starting point for one firm, even though firm news can occasionally overlap with news affecting the financial system. The recursive order GDP → equity → credit → bank allows immediate aggregate-to-bank transmission. Within a quarter, it gives earlier variables priority over shared news. At quarterly frequency, GDP-first and equity-before-credit are debatable timing restrictions. The reported reversals measure their effect on attribution. [Design](DESIGN.md), [Rubio-Ramírez, Waggoner and Zha](https://academic.oup.com/restud/article/77/2/665/1580832)

An impact response is the change in quarterly flow/assets, in unannualized basis points, after a one-standard-deviation innovation. The baseline equity innovation corresponds to **8.52 log percentage points** on impact. The **FEVD** sums squared impulse responses through lead h−1 and divides by total conditional h-quarter forecast-error variance. In system A the NNI response for each shock is the NIR response minus the NIE response, before squaring. This retains the covariance of the two flows. Regressing NNI directly compresses the information in both histories and cannot show which response generated the net movement. The **historical decomposition** adds the signed, propagated contribution of each realized innovation to a zero-innovation path. Each episode starts from actual pre-episode observations. Baseline includes seasonality, initial conditions and the rate input, so positive deviations can arise even in periods when nominal revenue fell.

Total assets are quarter-end stocks. Each bank ratio is an unannualized flow over the same denominator. This helps compare quarters with different firm scale, while leaving the denominator sensitive to acquisitions, funding and market prices. For a denominator-only change we refit using preceding assets. For a dollar target we refit on first differences of CPI-deflated flows and accumulate the responses to recover real flow levels relative to the initial level. The dollar version answers a different dynamic question and retains scale movements inside the bank innovations. Deflation uses November and December for 2025 Q4 because no headline October CPI was published. [FR Y-9C reporting form](https://www.federalreserve.gov/apps/reportingforms/Report/Index/FR_Y-9C), [BLS release calendar and data gaps](https://www.bls.gov/bls/2025-lapse-revised-release-dates.htm)

## 2. Conditional forecast-error variance

Percent of level forecast-error variance. Training VAR(1), quarter-end asset ratios, baseline order. The bank share includes both bank innovations where applicable. Numbers below 0.01 may display as 0.00.

| System | Outcome | Horizon | GDP | Equity | Credit | Bank block |
|---|---|---:|---:|---:|---:|---:|
| A | NIR | 1 | 1.33 | 4.16 | 0.01 | 94.50 |
| A | NIR | 4 | 1.72 | 5.44 | 0.04 | 92.80 |
| A | NIR | 8 | 1.72 | 5.45 | 0.04 | 92.79 |
| A | NIE | 1 | 0.55 | 8.03 | 0.00 | 91.42 |
| A | NIE | 4 | 0.62 | 8.12 | 0.00 | 91.26 |
| A | NIE | 8 | 0.62 | 8.12 | 0.00 | 91.26 |
| A | NNI derived | 1 | 0.20 | 0.14 | 0.00 | 99.66 |
| A | NNI derived | 4 | 0.80 | 1.05 | 0.04 | 98.11 |
| A | NNI derived | 8 | 0.81 | 1.06 | 0.04 | 98.10 |
| B | NNI direct | 1 | 0.06 | 0.21 | 0.24 | 99.49 |
| B | NNI direct | 4 | 0.76 | 1.16 | 0.34 | 97.73 |
| B | NNI direct | 8 | 0.76 | 1.17 | 0.34 | 97.72 |
| C | A220 trading | 1 | 4.76 | 0.77 | 0.01 | 94.46 |
| C | A220 trading | 4 | 4.73 | 1.59 | 0.02 | 93.66 |
| C | A220 trading | 8 | 4.64 | 2.05 | 0.03 | 93.27 |
| C | C888 fees | 1 | 0.03 | 22.47 | 0.01 | 77.50 |
| C | C888 fees | 4 | 0.04 | 25.72 | 0.21 | 74.04 |
| C | C888 fees | 8 | 0.05 | 24.71 | 0.40 | 74.84 |

At four quarters, the 95% pointwise bootstrap intervals for the **total macro share** are **3.8–22.0%** for NIR, **6.3–16.4%** for NIE, **0.8–12.1%** for derived NNI, and **1.0–12.8%** for direct NNI. Equity alone accounts for **25.7%** of C888 variance, with a **95% interval of 11.3–43.1%**. See the full [FEVD table with intervals](fevd.csv) and [training FEVD figure](fevd_training.png).

In the baseline order, the four-quarter bank share of NIR splits into 91.46 percentage points from the NIR innovation and 1.34 from the NIE innovation. The 91.26-point NIE bank share splits into 4.25 NIR points and 87.01 NIE points. With NIE ordered first, the 4.25 becomes **0.08**, and the NIE share of NIR rises from 1.34 to **5.72**. For NNI the split moves from **47.90 NIR / 50.21 NIE** to **68.01 / 30.10**. The macro-versus-bank totals are invariant to reordering within each block. Reversing the macro order increases credit’s four-quarter share from 0.04 to 0.70 for NIR, from near zero to 0.53 for NIE and from 0.04 to 0.68 for derived NNI. Credit results are specific to this proxy and this adjustment for shared equity and GDP news.

### Responses over time

| Training VAR(1), baseline order | Impact | +1 quarter | +2 quarters | +4 quarters |
|---|---:|---:|---:|---:|
| Equity → NIR/assets | +1.92 [0.72, 2.43] | +1.06 [−1.35, 3.19] | +0.41 [−0.61, 1.39] | — |
| Equity → NIE/assets | +2.31 [1.38, 2.69] | +0.21 [−1.23, 1.56] | −0.17 [−0.88, 0.49] | — |
| Equity → derived NNI/assets | −0.39 [−1.39, 0.40] | +0.85 [−1.07, 2.62] | +0.58 [−0.39, 1.51] | — |
| Equity → C888/assets | +1.32 [0.89, 1.44] | +1.51 [0.57, 1.94] | +1.20 [0.21, 1.65] | +1.00 [0.21, 1.34] |
| NIR innovation → NIE/assets | +1.67 [0.69, 2.07] | −0.21 [−1.71, 1.20] | −0.02 [−0.19, 0.38] | — |
| NIR innovation → salaries and benefits/assets | +1.56 [1.09, 1.69] | +0.32 [−0.43, 0.84] | +0.00 [−0.11, 0.21] | — |

Units are bp with 95% pointwise percentile bands. Dashes omit cells for readability. [All responses](irf_estimates.csv), [joint responses](irf_A.png), [direct NNI](irf_B.png), [trading and fees](irf_C.png), [expense response under both bank orders](irf_compensation_order.png)

With NIE ordered first, salaries and benefits still show +0.99 bp on impact with an NIR innovation, offset by −0.99 bp in other NIE. This is a within-expense allocation from the auxiliary projection under the imposed zero response of total NIE. At +1 the aggregate NIE response is −0.23 bp [−1.71, +1.19]. The conditional coefficient on lagged NIR in the NIE equation is **−0.026** [−0.207, +0.142], per bp of prior NIR/assets. The full-sample estimate is **−0.008** [−0.181, +0.145]. In the two-lag specifications the second lag changes sign when the denominator is moved back one quarter. Together those checks support contemporaneous comovement, with no stable positive lag. The salary share of total revenue (NIR plus NII, ratio of sums) is **43.8%** in 2016 Q3–2024 Q2, **46.9%** over the entire 2009–2024 Q2 fit window and **40.7%** in the spent period. These average shares and the impulse responses answer different questions. [Lag estimates](lag_coefficients.csv), [earlier compensation diagnosis](../../research_diagnosis_20261126/DIAGNOSIS.md)

Trading has a smaller measured equity share and a weakly negative impact estimate. That does not tell us whether the mechanism is volatility, client activity, market-making inventory, hedging, or reporting composition. C888 bundles asset management with advisory and other fees. The estimate is for that combined reporting line, and Nasdaq is a proxy for market exposure. [Existing Y-9C/SEC line reconciliation](../../research_drivers_20261126/hypothesis_tests/t0_line_mapping.md)

## 3. Historical attribution

The values below sum quarterly deviations in bp-quarters, with each quarter weighted equally. A net contribution close to zero can conceal large, offsetting moves. The bank and macro columns add to the deviation, up to rounding. The realized rate-change contribution is already included in the zero-innovation path and is shown separately for reference.

| Window | System and outcome | Actual minus conditional path | GDP | Equity | Credit | Total bank | Rate in conditional path |
|---|---|---:|---:|---:|---:|---:|---:|
| 2020–21 | A NIR | +55.06 | −0.49 | +6.55 | −0.91 | +49.90 | +10.18 |
| 2020–21 | A NIE | +7.89 | +0.31 | +4.87 | +0.24 | +2.47 | +0.59 |
| 2020–21 | A NNI | +47.17 | −0.80 | +1.68 | −1.15 | +47.44 | +9.59 |
| 2020–21 | B NNI | +48.74 | −1.04 | +1.54 | +0.09 | +48.14 | +9.24 |
| 2020–21 | C A220 | +7.47 | +0.21 | −3.97 | −1.08 | +12.30 | +1.25 |
| 2020–21 | C C888 | +33.52 | +1.04 | +7.99 | +3.94 | +20.55 | +6.25 |
| 2024 Q3–2026 Q3 | A NIR | +72.88 | +0.12 | −0.26 | −0.41 | +73.43 | +8.86 |
| 2024 Q3–2026 Q3 | A NIE | +31.88 | −0.71 | +0.81 | +0.11 | +31.67 | +0.53 |
| 2024 Q3–2026 Q3 | A NNI | +41.00 | +0.82 | −1.07 | −0.52 | +41.76 | +8.34 |
| 2024 Q3–2026 Q3 | B NNI | +41.82 | +1.12 | −0.96 | +0.51 | +41.14 | +8.01 |
| 2024 Q3–2026 Q3 | C A220 | +39.37 | −1.81 | +2.11 | −0.31 | +39.38 | +1.35 |
| 2024 Q3–2026 Q3 | C C888 | +18.98 | −0.14 | −4.25 | +1.59 | +21.78 | +4.72 |

- **Pandemic.** NIR was 18.96 bp below its conditional path in 2020 Q1 (−3.20 macro, −15.77 bank) and 18.05 bp above it in 2020 Q2 (+6.49 macro, +11.56 bank). The 2020 Q2 model assigns +5.20 bp to the GDP innovation even as GDP fell. That comes from a negative estimated impact loading and is a warning against naming it a causal demand shock. Over the eight quarters C888 had +12.97 bp-quarters of macro contributions, including +7.99 equity. Morgan Stanley completed E*TRADE in 2020 Q4 and Eaton Vance in 2021 Q1. Those composition changes can enter both the numerator and denominator and cannot be isolated by this VAR. The full-sample fit gives a similar positive C888 deviation but reverses the signs of total A220 and bank NIE deviations. [Pandemic plot](historical_pandemic.png), [Morgan Stanley acquisition dates](https://www.morganstanley.com/about-us-ir/faq)
- **Spent test, used retrospectively.** At the end of 2026 Q3, NIR was 96.05 bp versus a conditional path of 93.16, while NIE was 81.00 versus 81.54. NNI was 15.05 versus 11.62 (+3.43, of which +1.63 macro and +1.79 bank). Across all nine quarters, the small macro sum and positive bank contribution survive the full-sample refit (+0.52 macro / +58.03 bank for NIR) and the tested lag and scale variants. A negative C888 equity sum for these dates describes innovations after the model’s lagged dynamics. It can occur alongside a rising equity index and a positive equity IRF. The charts use the pre-period fit with realized outcomes, so no result is a real-time forecast or evidence of test-set accuracy. [Spent-period plot](historical_spent_test.png), [quarterly decompositions](historical_decomposition.csv), [episode sums](episode_sums.csv)
- **Scale in nominal dollars.** From 2024 Q2 to 2026 Q3, assets rose from $1.212tn to $1.692tn. NIR rose from $11.75bn to $16.25bn. The endpoint midpoint identity gives +$4.63bn from the asset change and −$0.12bn from the revenue ratio change. For NIE the split is +$4.09bn and −$1.26bn, leaving +$2.84bn. For NNI the split is +$0.53bn and +$1.13bn, leaving +$1.67bn. These are accounting contributions calculated between two endpoints. The earlier study's 43% trading, 37% C888 and 15% brokerage shares refer to a particular frozen forecast’s **dollar miss across nine quarters**. The VAR compares realized asset-normalized flows with a conditional zero-innovation path. [Dollar scale bridge](scale_bridge.csv), [frozen-model diagnosis](../../research_diagnosis_20261126/DIAGNOSIS.md)

## 4. Robustness and limits

Four-quarter **total macro share** in percent. Each row keeps the same three system layouts and compares one estimation choice with the training baseline. Current-asset full and training fits use common transformations and archived macro vintages.

| Specification | A NIR | A NIE | A NNI | B NNI | C A220 | C C888 |
|---|---:|---:|---:|---:|---:|---:|
| Training, lag 1, current assets | 7.20 | 8.74 | 1.89 | 2.27 | 6.34 | 25.96 |
| Full, lag 1, current assets | 7.41 | 6.57 | 2.39 | 2.81 | 5.68 | 29.10 |
| Training, lag 2, current assets | 8.13 | 15.07 | 7.46 | 6.43 | 13.23 | 41.03 |
| Full, lag 2, current assets | 7.52 | 12.61 | 6.64 | 5.52 | 13.09 | 43.78 |
| Training, lagged assets | 13.77 | 14.16 | 1.99 | 1.96 | 7.12 | 33.50 |
| Training, real dollar flow levels via differences | 17.25 | 10.73 | 3.94 | 3.63 | 19.16 | 26.66 |
| Training, omit pandemic conditional rows | 6.17 | 10.28 | 9.38 | 9.87 | 10.28 | 32.33 |
| Training, no short-rate regressor | 9.35 | 8.59 | 2.31 | 2.40 | 6.74 | 27.30 |
| Training, Minnesota-style shrinkage | 6.84 | 8.80 | 0.85 | 0.74 | 8.63 | 25.13 |
| Training, Baa–Treasury instead of NFCI credit | 16.48 | 10.70 | 4.67 | 4.70 | 10.91 | 33.02 |

Across all fitted variants, the macro share at four quarters ranges from **6.2–25.8% for NIR**, **6.6–22.7% for NIE** and **0.9–9.4% for derived NNI**. Credit and GDP allocation is comparatively sensitive. The bank block remains the larger conditional source of aggregate forecast errors, though the exact shares move. C888 has a positive one-quarter equity response in every fitted variant. In current- or lagged-asset fits the baseline-order range is +0.91 to +1.79 bp. In the real-dollar fits it is +$0.16bn to +$0.20bn in 2017 dollars. Taking the sample through 2026 Q3 or reversing the macro order preserves positive pointwise 95% intervals for C888 at leads 1–4 in the principal one-lag fits. This is the clearest candidate for a new forecasting test. [All FEVD sensitivities](fevd.csv), [all IRF sensitivities](irf_estimates.csv)

All 48 point fits have root radius below one (range **0.547–0.929**). The credit residual’s first autocorrelation is about **0.30** in the training one-lag fit and **−0.06** in the corresponding two-lag fit. The point estimates at horizons 1–8 are finite even in the small number of C bootstrap draws with a root at or above one (32 of 1,999 training and 4 of 1,999 full). A and B had none. This is short-horizon inference in a short, potentially regime-dependent sample. The 90% and 95% wild-bootstrap bands are pointwise and conditional on the order. Some impact bands for own shocks lie below the point estimate, consistent with downward bias in the refitted innovation scale under the uncorrected percentile procedure. They do not incorporate order, model-selection or parameter-instability uncertainty. Choosing among observationally equivalent rotations requires additional economic assumptions. [Fit diagnostics](fit_diagnostics.csv), [Kilian on small-sample IRF bands](https://drphilipshaw.com/Protected/Small-Sample%20Confidence%20Intervals%20for%20Impulse%20Response%20Functions.pdf)

For this sample I would retain the block-exogenous one-lag fit with both flow outcomes and use the two-lag and shrinkage fits as sensitivities. A full Bayesian version can shrink high-order and cross-variable lags with Minnesota-style priors, calibrating on evidence available at each forecast origin or pre-fixing tightness for a test. Shrinkage stabilizes estimation and supplies no extra causal identification. Sign restrictions could allow financial stress shocks to widen spreads and lower equity prices jointly. Several admissible rotations would remain, so show a set or range of implied bank responses and avoid imposing the desired bank response as a restriction. A publication-grade causal decomposition would benefit from credible external shock measures and additional data on fee assets, trading activity or compensation accruals. [Litterman](https://www.jstor.org/stable/1391384), [Rubio-Ramírez, Waggoner and Zha](https://academic.oup.com/restud/article/77/2/665/1580832)

## 5. A forecast test to preregister

1. **Freeze two tests.** Primary test is the incremental value of the fixed Minnesota-style one-lag System A for dollar NNI. Compare it to the identical restricted bank system with the three lagged macro channels removed. Benchmark both against repeat-last NNI, its trailing four-quarter mean, and the frozen component candidate under its prescribed as-of replay where available. The secondary test is System C’s C888 forecast with and without the lagged equity channel, using the same shrinkage rule and setting the lagged equity coefficients to zero in both bank equations for the restricted fit. Use also repeat-last C888 and its trailing four-quarter mean. The secondary comparison checks whether the lagged equity response contains useful information beyond fee persistence.
2. **Specify the information set.** Lock forecasts 60 calendar days after the origin quarter ends. Use only last-published FR Y-9C outcomes and macro data available by that cutoff, and only completed origin quarters for predictors. Use ALFRED release-date vintages for GDP, credit and other revised inputs wherever available. Apply the same missing-data rule to each candidate and record unavailable origins before scoring. For the primary model pair, use the most recent observed asset value for every future lead and the last known rate level for the entire future path. The lagged rate-change input for the first forecast uses the prior realized change. Generate future GDP, equity and credit paths recursively from the model as of the origin, with future innovations set to zero. Archive the incumbent’s native forecast as an operational benchmark if its path assumptions differ. Keep any realized-path scenario accuracy in a separate experiment.
3. **Lock outcomes, horizons and rule.** Archive the dollar forecasts and metadata at each new origin, with fresh targets starting in 2026 Q4 or the first later quarter with a timely locked forecast. Score each of 1, 2, 3 and 4 quarters and use pooled MAE (equal weight per lead and origin) for the primary decision. Report RMSE, bias and MAE for each component as secondary diagnostics. Use 20 fresh common origins with complete four-lead follow-up, with any earlier summary descriptive. To recommend changing the primary NNI forecasting model, require at least 5% lower pooled MAE than the matched bank-only fit and each available benchmark, with neither NIR nor NIE MAE worsening by more than 5% against the matched fit. Report paired uncertainty with a four-origin moving block bootstrap and window-sensitivity checks fixed before scoring. Reconstruct training-only real-time vintages for a pilot if useful, preserving the prospective decision rule.
4. **Keep a scenario track.** Use the fee IRF for a Nasdaq scenario and test a fee-assets bridge if dated AUM and flows can be assembled. Use a revenue-linked compensation bridge for the NIE scenario and hold future rate assumptions common. They address the economic channel without relying on an interest-rate forecast. Earlier nine-quarter rolling evidence found the frozen candidate’s implied NNI MAE was $0.654bn versus $0.805bn for the best direct NNI VAR tested, and $0.926bn for repeat-last. In horizons 1–4, the best VAR among those reported reached $0.719bn, matching repeat-last and trailing the four-quarter mean ($0.638bn). That evidence came from a different specification and training-origin exercise. This study has run no forecast skill comparison. [Prior forecast results](../../research_drivers_20261126/hypothesis_tests/RESULTS.md)

## Reproduce and audit

From this folder, run `python3 -B run_decomposition.py`, then `python3 -B plot_results.py`, and `Rscript --vanilla verify_base.R`. Use the saved Treasury inputs to reproduce the analysis. The optional [download script](download_treasury.py) refreshes those snapshots. [Input manifest and hashes](input_manifest.csv), [Treasury download log](data_public/download_log.csv), [joined quarterly panel](quarterly_inputs.csv)

The Y-9C splits match NIR, NIE, NII and PPNR in the line extract across all 71 quarters. The 124 overlapping daily Treasury and FRED 3-month yield observations match exactly. FRED graph-CSV retrieval failed before fitting, so the common credit proxy was changed to the archived Chicago Fed credit series and the U.S. Treasury feed extended the rate. The archived Baa spread is used only for training sensitivity. All dates join without gaps. An independent base R implementation reproduced the main fit’s 1/4/8 FEVD, 0–8 IRFs and both episode convolution series within 3.5e−10 of the exported values. [Python checks](validation.txt), [independent R check](validation_R.txt), [FRED Baa spread](https://fred.stlouisfed.org/series/BAA10Y), [Treasury yield curve](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve)

The historical export divides by observed assets in the ratio variants. In the real-dollar variants, `actual` and `baseline` are flow-level changes from the period immediately preceding the selected window. `bank_1_name` and `bank_2_name` identify the two bank shocks within a system even when order reverses. B has one bank shock and the second contribution is zero. Shock columns, `base_no_rate`, and `rate` add to `actual`. The baseline adds the two deterministic terms. `Macro_total`, `Firm_total`, and the deviation are derived aggregates. Blank bands in the point-estimate sensitivities indicate that the bootstrap was run only for the two principal one-lag sample fits. The latest-vintage GDP and credit observations and all spent-period shocks are suitable for retrospective explanation, with no real-time forecast claim.
