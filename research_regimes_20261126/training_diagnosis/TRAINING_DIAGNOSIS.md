# Training-period diagnosis: which post-test findings were visible before 2024 Q2?

**Scope.** The frozen "GDP, credit and labor vintages" model (origin 2024 Q2) was replayed at the 20 frozen training origins, 2017 Q2 – 2022 Q1 (origin index 34–53), each with nine-quarter targets inside training (through 2024 Q2). Every number uses training data only. No 2024 Q3+ outcome was opened. The regime rules and finding tests were written in `REGIMES.md` before any result was computed.

**Label convention.** **[OO]** = origin-observable (uses only data through the origin quarter). **[HS]** = hindsight (uses the realized nine-quarter window). Every regime column below is labelled the same way.

**Sign convention.** Error = forecast − actual, so a negative error is an under-forecast. "Closure" is the share of the miss a piece would remove, where positive means it moves the forecast toward the actual. Sizes are bn, nine-quarter sums, unless stated.

---

## 1. Bottom line (numbers first)

| # | Finding (post-test) | Training result, 20 origins | Regime dependence | Verdict |
|---|---|---|---|---|
| 1 | Balance-sheet scale is the main NIR gap **[HS]** | Realized-asset scale closes ≥25% of the miss in **15/20** origins; median closure **0.90** (IQR 0.31–1.31); test was 0.68 | Holds in moderate and fast-expansion windows (realized 8/13 and 6/6; origin-observable 13/16 and 2/4) | **Training-supported** as a structural issue |
| 1b | Trailing-growth asset path as the fix **[OO]** | Holds 11/20; median closure 0.31; summed absolute error **+57%** vs frozen | Trailing growth has Spearman **−0.57** with realized growth | **Not supported** as a forecast rule |
| 2 | Miss sits in trading (A220), C888 or brokerage (C886) **[HS]** | Largest line vs flat base: **C888 13/20**, A220 6/20, other 1/20, **C886 0/20** | — | C888 supported; **brokerage is test-only** |
| 3 | Realized macro inputs remove little of the miss **[HS]** | Structure dominates (|closure| < 0.5) in only **5/20**; median input closure **−0.47** (IQR −2.3 to +0.4) | Large in 2019–2022 windows (wages and vacancies, offsetting); small in the test window | **Test-only** as a general rule |
| 4 | Equity channel helps with hindsight **[HS]** | Realized equity closes ≥10% in **10/20**; hindsight equity improves only **9/20** origins (summed absolute error **−3%**) | Equity coefficient sign flips: **negative in 9 origins (2017 Q2–2019 Q2), positive in 11 (2019 Q3–2022 Q1)** | **Unstable**; zero equity not beaten by any tested real-time path |
| 4b | Trailing-mean equity path **[OO]** | Closure ≥10% in 8/20; improves 7/20; summed absolute error **+22%** | Same sign flip | Not supported |
| 5 | GDP coefficient negative **[OO]** | Negative in **18/20** (2% spec), **14/20** (Hamilton), **12/20** both | — | **Training-supported**: the negative sign is in training too |
| 5b | GDP term systematically harmful **[HS]** | Harmful in **9/20**; median −0.17 | — | **Not systematic**. A sign gate (non-negative GDP) improves only 4/20 and raises summed error **+31%** |
| 6 | Level anchor harmful **[HS]** | Harmful in **8/20**; median −2.5 (test: −3.2) | Depends on whether NIR keeps rising | **Not systematic**. Dropping it improves 8/20 and raises summed error **+24%** |
| 7 | NIE error is mostly the AR path **[HS]** | AR path ≥50% of NIE error in **18/20**; median share **0.82** | — | **Training-supported** |
| 8 | Compensation tracks revenue **[HS]** | Compensation/(NIR+NII) within ±0.05 of model share in **20/20**; gap in [−0.027, +0.005] | Median gap −0.007 to −0.026 in every regime level with n ≥ 2 (the single contracting window: +0.005) | **Training-supported in every regime** |
| 8b | Cost bridge beats AR path (realized revenue) **[HS]** | Bridge beats AR in **18/20** | — | Supported |
| 8c | Bridge weight 1 instead of 0.25 **[OO]** | With frozen revenue, bridge-only improves **13/20** (summed absolute error **−16%**) | Better in rising and little-change rate windows (6/8, 5/6); weak in falling (2/6) | **Opposite to the test**; the weight is period-dependent |
| 9 | Net NII small only because gross lines offset **[HS]** | Net error ≤25% of the larger gross error in **12/20** | — | Not systematic |

The frozen NIR error is an under-forecast in 15/20 origins. The largest training miss is −24.2 (origin 2020 Q1); the test miss of −29.5 is larger than any training origin.

**Direct answer.** A forecaster at 2024 Q2 could have found from training that the balance sheet is a first-order NIR error and that the NIE error is driven by the AR path, with compensation stable at about 0.44 of revenue. The same training data would have contradicted the test-only claims that realized inputs are unimportant, that the GDP term and the anchor are systematically harmful, that brokerage is a leading miss, and that hindsight equity is a reliable channel. The regime dependence is strongest for input shocks, the equity coefficient and the NIE weight.

---

## 2. What was run

- **Model:** the frozen model "GDP, credit and labor vintages" = `origin_model.R` + `gdp_revenue_model.R` + `net_interest_model.R` + `alfred_control_inputs.R`, variant "As-of credit and labor" (archived as `alfred_control_forecasts.csv`). Origins o = 34–53, nine leads.
- **Engine:** `scripts/common.R` re-implements the frozen arithmetic with realized-input hooks and NIR term-by-term internals. It sources the frozen code unchanged. Nothing in the frozen tree was edited.
- **Reproduction (`reproduction_checks.txt`):**
  - Engine vs frozen `precompute()`, all 20 origins × 9 leads: max |diff| 1.8e−15 (NIR, NIE), 0 (II, IE).
  - vs `alfred_control_forecasts.csv`: NIR 5e−14, PPNR 5e−15.
  - `nir_engine()` vs frozen `forecast_nir_from_gdp()`: 0. Neutral overrides reproduce the baseline exactly.
  - The frozen 2024 Q2 forecast reproduces to 5e−14 (NIR 104.25, NIE 103.40, NII 29.38, as in DIAGNOSIS.md). This used the forecast file only, not outcomes.
- **Realized inputs** (training data only, same timing convention as the frozen NIR equation):
  - Equity: contemporaneous quarterly return.
  - Credit, vacancies, wages: one-quarter lag, as in the equation.
  - GDP: FRED GDPC1 latest vintage, growth quarters o…o+8.
  - CPI: quarters o+1…o+9.
  - Rates and the net-interest path are held at the frozen values, as in the diagnosis.
- **Shapley:** exact over six groups (Equity, Credit, Vacancies, Wages, GDP, CPI), 64 subsets per origin. Efficiency is asserted for NIR, NIE, II and IE.
- **Origins not run:** 2016 Q4 (o = 32) and 2017 Q1 (o = 33) are the only other origins the 32-quarter window allows. Archival GDP and ALFRED vintages begin at the 2017 Q2 origin, so the frozen specification cannot be replayed for them. Running them on latest vintages would change the model, so they were left out.

---

## 3. Regimes (origin counts)

Definitions are in `REGIMES.md`. Rate uses ±50 bp on the 3-month Treasury. Equity uses >+10% bull, <−5% bear (trailing four-quarter simple return; realized window annualized). Balance sheet uses fast ≥+10%, contracting <0 (trailing four-quarter growth; realized window annualized). Cycle uses ≥2% above trend (real GDP).

| Axis | Origin-observable [OO] | Realized [HS] |
|---|---|---|
| Rate | rising 8, falling 6, little change 6 | rising 10, falling 7, little change 3 |
| Equity | bull 14, neutral 4, **bear 2** | bull 8, neutral 12, **bear 0** |
| Balance sheet | fast expansion 4, moderate 16, **contracting 0** | fast expansion 6, moderate 13, **contracting 1** |
| Cycle | above-trend 14, below-trend 6 | above-trend 15, below-trend 5 |

Caveats: the bear and contracting cells are too small to support conclusions. Nine-quarter windows overlap heavily, so 20 origins are roughly four or five independent episodes.

---

## 4. Findings by regime (holds / origins)

Test codes follow `REGIMES.md` section 2. T1: scale closure ≥0.25. T1b: trailing-growth scale ≥0.25. T3: structure dominates (|closure|<0.5). T4: realized equity closure ≥0.10. T4b: trailing-mean equity closure ≥0.10. T5: GDP term harmful. T6: anchor harmful. T7: AR share of NIE error ≥0.5. T8: compensation ratio within 0.05 and bridge beats AR. T9: net NII small.

**Origin-observable levels [OO]**

| Level | n | T1 | T1b | T3 | T4 | T4b | T5 | T6 | T7 | T8 | T9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ALL | 20 | 15 | 11 | 5 | 10 | 8 | 9 | 8 | 18 | 18 | 12 |
| Rate falling | 6 | 5 | 5 | 4 | 5 | 4 | 2 | 3 | 6 | 6 | 3 |
| Rate little change | 6 | 4 | 3 | 1 | 3 | 2 | 3 | 1 | 5 | 5 | 6 |
| Rate rising | 8 | 6 | 3 | 0 | 2 | 2 | 4 | 4 | 7 | 7 | 3 |
| Equity bear | 2 | 2 | 1 | 1 | 1 | 0 | 1 | 0 | 2 | 2 | 0 |
| Equity bull | 14 | 9 | 8 | 4 | 7 | 7 | 6 | 6 | 12 | 12 | 10 |
| Equity neutral | 4 | 4 | 2 | 0 | 2 | 1 | 2 | 2 | 4 | 4 | 2 |
| BS fast expansion | 4 | 2 | 2 | 2 | 2 | 2 | 1 | 1 | 4 | 4 | 4 |
| BS moderate | 16 | 13 | 9 | 3 | 8 | 6 | 8 | 7 | 14 | 14 | 8 |
| Cycle above-trend | 14 | 10 | 6 | 3 | 7 | 4 | 8 | 5 | 12 | 12 | 8 |
| Cycle below-trend | 6 | 5 | 5 | 2 | 3 | 4 | 1 | 3 | 6 | 6 | 4 |

**Realized levels [HS]**

| Level | n | T1 | T1b | T3 | T4 | T4b | T5 | T6 | T7 | T8 | T9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rate falling | 7 | 7 | 3 | 2 | 3 | 1 | 5 | 3 | 7 | 7 | 4 |
| Rate little change | 3 | 1 | 1 | 0 | 3 | 3 | 2 | 0 | 2 | 2 | 1 |
| Rate rising | 10 | 7 | 7 | 3 | 4 | 4 | 2 | 5 | 9 | 9 | 7 |
| Equity bull | 8 | 8 | 4 | 2 | 3 | 1 | 5 | 4 | 8 | 8 | 4 |
| Equity neutral | 12 | 7 | 7 | 3 | 7 | 7 | 4 | 4 | 10 | 10 | 8 |
| BS contracting | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 1 |
| BS fast expansion | 6 | 6 | 2 | 1 | 2 | 1 | 4 | 3 | 6 | 6 | 4 |
| BS moderate | 13 | 8 | 9 | 4 | 7 | 7 | 5 | 5 | 11 | 11 | 7 |
| Cycle above-trend | 15 | 12 | 11 | 5 | 8 | 6 | 6 | 7 | 14 | 14 | 10 |
| Cycle below-trend | 5 | 3 | 0 | 0 | 2 | 2 | 3 | 1 | 4 | 4 | 2 |

Medians by regime are in `predictability_console.txt`. Full counts with the ≥2 bn subset are in `regime_summary.csv`.

---

## 5. The four questions

**Q1. Is balance-sheet scale a large error source in training too, or only in 2024–26?**
Training too. Realized-asset scale (origin-window NIR/assets ratio × realized assets) closes ≥25% of the miss in 15/20 origins. The median closure is 0.90, against 0.68 in the test. Eight origins overshoot (closure >1). With the 15 origins whose miss is ≥2 bn, 12 hold (median 0.85). The result holds in both moderate and fast-expansion windows.

The part that does not carry over is the origin-observable version. A trailing four-quarter growth path holds in only 11/20 (median closure 0.31). Trailing growth is negatively correlated with realized growth (Spearman −0.57). As a forecast rule it raises the summed absolute error by 57%. A 32-quarter average growth path holds 12/20 but raises the summed error by 5%. So the training evidence supports linking NIR and gross lines to assets, but does not identify the asset path from origin data.

**Q2. Is the miss usually in trading, C888 or brokerage?**
Usually C888. Largest line by realized growth against the flat origin base: C888 in 13/20, A220 (trading) in 6/20, other in 1, brokerage (C886) in 0. Brokerage grew above its flat base in 13/20 origins, but with a median of 0.9 against 3.7 for C888 and 2.9 for A220. Brokerage as a leading miss is test-specific.

**Q3. Is the anchor or GDP term systematically harmful?**
No. The GDP term is harmful in 9/20 (median −0.17 bn), and the anchor in 8/20 (median −2.5 bn). Both are sign-dependent. The anchor pulls the forecast down, which helps when NIR falls and hurts when it keeps rising. The GDP coefficient, by contrast, is negative in 18/20 (2% spec) and in 12/20 for both specifications. So the sign is a training feature, but its harm is not. A non-negative GDP sign gate improves only 4/20 origins and raises summed error by 31%. Dropping the anchor improves 8/20 and raises summed error by 24%. The training evidence argues against both fixes.

**Q4. Does compensation track revenue in every regime?**
Yes, on the ratio test. Realized compensation/(NIR+NII) is between 0.418 and 0.449 across origins, and the model's share between 0.437 and 0.461. The gap is within ±0.05 in 20/20 origins. Median gaps by regime range from −0.007 to −0.026 in every level with n ≥ 2. The one contracting realized window (2022 Q1) has a gap of +0.005. The cost bridge beats the AR path in 18/20 origins (with realized revenue).

Two related results are regime-dependent. The AR path dominates the NIE error in 18/20, so the 0.25 bridge weight is the minority component. Yet a bridge-only forecast with frozen revenue improves 13/20 origins (summed absolute error −16%). That is the opposite of the test, where the bridge with frozen revenue was worse than the AR path. The bridge-only improvement is strongest in rising and little-change rate windows and weakest in falling windows.

---

## 6. Origin-observable or hindsight: what could have been measured at 2024 Q2

| Finding | Measurable at origin with training data? | Notes |
|---|---|---|
| Scale (realized assets) | **No** [HS] | Needs the asset path. The trailing-growth proxy is not supported (T1b, scorecard). |
| Trailing-growth scale | **Yes** [OO] | Holds 11/20; fails as a rule. |
| Line split (which line misses) | **No** [HS] | Lines are realized; only the C888 share is persistent. |
| Realized inputs vs structure | **No** [HS] | Needs realized paths. |
| Realized equity | **No** [HS] | Sign depends on the estimated coefficient, which flips. |
| Trailing-mean equity | **Yes** [OO] | Holds 8/20; fails. |
| GDP coefficient sign | **Yes** [OO] | Known at origin; negative in 12/20 (both specs). |
| GDP term harm | **No** [HS] | The term is origin-computable; judging harm needs the realized error. |
| Anchor harm | **No** [HS] | Same as GDP term: term known at origin, harm judged ex post. |
| NIE AR share and compensation ratio | **Partly** | AR share and bridge are origin-computable; the realized comparison is [HS]. |
| Bridge-only weight | **Yes** [OO] | Scorecard: 13/20, but reverses in the test. |
| Net vs gross NII | **No** [HS] | Judged ex post. |

---

## 7. Design rules a 2024 Q2 forecaster could have justified (training only)

**Justified, with evidence count:**
1. **Express NIR and gross interest lines relative to assets.** Scale closes ≥25% of the miss in 15/20 origins (median 0.90). This justifies an explicit asset path, not a particular one.
2. **Use a revenue-linked cost bridge alongside the AR path, and monitor compensation/(NIR+NII).** The AR path dominates NIE error in 18/20. Compensation stays at about 0.44 of revenue in all 20 origins, within ±0.05 in every regime level.
3. **Treat the sign of the GDP coefficient as a feature of the estimation window, not as an error to correct.** It is negative in 18/20 (2% spec). A sign gate was not justified by training (4/20 improved, +31% error).

**Regime-dependent (training supports conditional treatment, not a fixed rule):**
4. **Macro-input projections.** Realized input paths were a large error source in the 2019–2022 windows (structure dominates in only 5/20). Wages and vacancies offset each other, so individual shares are unstable (2021 Q1: wages −14.9, vacancies +12.8). The total is reliable. The regime trigger is not yet identified, and this needs a wider band in shock windows.
5. **Equity.** The NIR equity coefficient was negative until 2019 Q2 and positive afterwards. A forecaster estimating in 2017–18 would have had a negative equity effect. The zero-equity baseline was not beaten by the trailing-mean path (summed error +22%), and even with hindsight realized equity the summed error falls only 3% (improves 9/20). Equity is best handled as a scenario with a sign check, not a fitted channel.
6. **NIE bridge weight.** The bridge-only forecast improves in rising and little-change rate windows (6/8, 5/6) and in falling windows only 2/6. The test origin (2024 Q2) has a little-change rate, the same label as the 6 training origins with that rate label. Even this conditional rule would have predicted improvement at the test origin, which is contradicted by the test.

**Not supported by training:**
7. Trailing-growth asset path (+57% error).
8. Dropping the anchor (+24%).
9. Sign gate for GDP (+31%).
10. Trailing-mean equity path (+22%).
11. Brokerage as a leading miss line (0/20).
12. "Structure, not inputs" as a general claim (5/20).

---

## 8. Candidate regime-dependent elements, with scorecard

Scorecard: each candidate changes the frozen nine-quarter forecast using only origin-observable data (except the two hindsight rows). "Improved" means the absolute error falls at that origin. Sum-of-absolute-error change is over the 20 origins (frozen: NIR 148.7, NIE 139.3).

| Candidate | Kind | Improved | Summed abs error change |
|---|---|---:|---:|
| Scale NIR, trailing 4q asset growth | OO | 10/20 | +56.5% |
| Scale NIR, 32q average asset growth | OO | 12/20 | +4.9% |
| Drop 8-quarter-mean anchor | OO | 8/20 | +23.9% |
| Drop GDP term | OO | 9/20 | +5.7% |
| Non-negative GDP coefficient (sign gate) | OO | 4/20 | +30.5% |
| Trailing-mean equity path | OO | 7/20 | +22.1% |
| **NIE from cost bridge only (weight 1)** | OO | **13/20** | **−16.0%** |
| HINDSIGHT: realized asset scale | HS | 14/20 | −45.5% |
| HINDSIGHT: realized equity | HS | 9/20 | −3.2% |

Candidate elements (training-supported, conditional):
- **Scale path, conditional.** Scale holds in moderate and fast-expansion realized windows. The origin-observable regime that would select it is not yet identified, because trailing growth does not predict realized growth.
- **NIE bridge weight by rate regime.** Rising or little change: bridge favored. Falling: AR favored (2/6). Observable at origin from the trailing three-month change. Untested out of sample; it conflicts with the test origin.
- **Input-band widening in shock regimes.** Trigger candidates: trailing volatility of vacancies or wages. Not tested.
- **Equity as a scenario with sign check.** Trigger: the estimated coefficient sign in the estimation window. In training that sign is unstable.

---

## 9. Per-origin results

Scale closure and input closure are hindsight [HS]. The trailing-growth closure is origin-observable [OO]. Rows marked * have a miss under 2 bn, where ratio closures are unstable (ratio tests on the full sample are shown anyway).

| Origin | Obs. regime (rate / equity / BS / cycle) [OO] | Realized regime (rate / equity / BS / cycle) [HS] | NIR err | Scale closure [HS] | Trailing-growth closure [OO] | Input closure [HS] | Equity closure [HS] | GDP term | Anchor | NIE err | AR share of NIE err | Comp gap |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2017 Q2* | rising / bull / moderate / below-trend | rising / neutral / moderate / above-trend | −1.60 | 1.50 | 0.80 | −3.71 | −0.97 | 0.45 | −2.09 | −1.12 | 0.91 | −0.016 |
| 2017 Q3 | rising / bull / moderate / above-trend | rising / bull / moderate / above-trend | −4.54 | 0.38 | 0.96 | −2.28 | −0.41 | 0.07 | −1.39 | −6.50 | 0.87 | −0.011 |
| 2017 Q4* | rising / bull / moderate / above-trend | rising / neutral / moderate / above-trend | −1.32 | 2.11 | 3.23 | −8.55 | −0.43 | −0.63 | −1.39 | −3.22 | 0.82 | −0.008 |
| 2018 Q1 | rising / bull / moderate / above-trend | little change / neutral / moderate / below-trend | 5.96 | −0.56 | −0.48 | 1.81 | 0.19 | 0.66 | −6.73 | 0.68 | 0.44 | −0.007 |
| 2018 Q2 | rising / bull / moderate / above-trend | little change / neutral / moderate / below-trend | 3.52 | −0.74 | −1.09 | 2.20 | 0.27 | 0.84 | −2.35 | 1.14 | 0.58 | −0.007 |
| 2018 Q3 | rising / bull / moderate / above-trend | falling / bull / fast expansion / below-trend | −5.53 | 1.05 | 0.23 | −0.96 | −0.08 | −0.47 | 1.17 | −4.07 | 0.85 | −0.011 |
| 2018 Q4 | rising / bear / moderate / above-trend | falling / bull / fast expansion / below-trend | −15.84 | 0.61 | 0.01 | −0.68 | −0.12 | 0.59 | 4.60 | −12.67 | 0.80 | −0.012 |
| 2019 Q1 | rising / neutral / moderate / above-trend | falling / bull / fast expansion / below-trend | −9.85 | 1.07 | 0.19 | −1.25 | −0.03 | 1.54 | −3.24 | −12.46 | 0.82 | −0.012 |
| 2019 Q2 | little change / neutral / moderate / above-trend | falling / bull / fast expansion / above-trend | −9.27 | 1.28 | 0.19 | −1.69 | −0.08 | −3.84 | 0.47 | −13.17 | 0.87 | −0.016 |
| 2019 Q3 | little change / neutral / moderate / above-trend | falling / bull / fast expansion / above-trend | −9.34 | 1.44 | 0.43 | −2.45 | 0.18 | −4.30 | −0.36 | −14.42 | 0.84 | −0.021 |
| 2019 Q4 | falling / bull / moderate / above-trend | falling / bull / fast expansion / above-trend | −17.45 | 0.99 | 0.27 | 0.07 | 0.15 | −0.52 | −2.24 | −12.20 | 0.74 | −0.027 |
| 2020 Q1 | falling / bear / moderate / above-trend | falling / bull / moderate / above-trend | −24.19 | 0.62 | 0.34 | 0.28 | 0.28 | −0.42 | 1.42 | −17.34 | 0.77 | −0.026 |
| 2020 Q2* | falling / neutral / moderate / below-trend | little change / neutral / moderate / above-trend | −0.32 | 45.43 | 30.92 | −8.55 | 16.50 | 8.17 | −13.20 | −7.12 | 0.80 | −0.027 |
| 2020 Q3 | falling / bull / moderate / below-trend | rising / neutral / moderate / above-trend | −13.10 | 1.41 | 0.47 | −0.25 | 0.34 | 1.20 | −3.69 | −10.25 | 0.69 | −0.026 |
| 2020 Q4 | falling / bull / fast expansion / below-trend | rising / neutral / moderate / above-trend | −14.54 | 0.39 | 2.17 | −0.12 | 0.12 | 0.12 | −8.20 | −7.97 | 0.65 | −0.021 |
| 2021 Q1* | falling / bull / fast expansion / below-trend | rising / neutral / moderate / above-trend | 0.24 | −8.34 | −121.34 | 30.05 | −1.78 | 0.78 | −14.60 | 3.38 | 1.29 | −0.015 |
| 2021 Q2 | little change / bull / fast expansion / below-trend | rising / neutral / moderate / above-trend | −2.17 | 0.85 | 11.63 | 0.83 | −0.71 | −3.38 | −7.40 | 4.88 | 1.16 | −0.014 |
| 2021 Q3 | little change / bull / fast expansion / above-trend | rising / neutral / moderate / above-trend | 5.43 | 0.11 | −6.23 | −0.09 | 0.22 | −2.53 | −6.09 | 3.25 | 0.96 | −0.007 |
| 2021 Q4* | little change / bull / moderate / above-trend | rising / neutral / moderate / above-trend | −1.22 | −0.01 | 7.00 | 7.11 | −2.58 | −2.80 | −3.71 | −1.31 | 0.46 | +0.004 |
| 2022 Q1 | little change / bull / moderate / above-trend | rising / neutral / contracting / above-trend | 3.25 | 0.94 | −2.27 | −4.53 | 0.37 | −5.86 | −2.70 | 2.12 | 1.13 | +0.005 |

The 2021 Q1 row has a trailing-growth closure of −121 and an input closure of +30 on a miss of 0.24. These are ratio artefacts, not evidence.

---

## 10. Limitations

- **Overlapping windows.** The 20 origins share nine-quarter windows. They are roughly four or five independent episodes. Counts are descriptive; I did not run significance tests.
- **Thin regime cells.** Equity bear has 2 origins. Balance-sheet contracting has 0 origin-observable and 1 realized. Claims about these cells are weak.
- **Ratio instability.** Five origins have a miss under 2 bn, where closure ratios are unstable. Reported with and without them (`regime_summary.csv`, "≥2bn" columns). The ≥2 bn cut is a post-hoc robustness check; the pre-registered tests use all 20.
- **Latest vintages.** Realized inputs are latest-vintage series (GDPC1, and the training control series). ALFRED real-time revisions are not replaced for realized values, so input shares may be off.
- **Collinear controls.** Wages and vacancies offset each other in 2020–2021 windows. Per-group Shapley shares are unstable; the six-group total is not.
- **Accounting, not estimation.** The balance-sheet scale is a fixed-ratio accounting identity. It does not re-estimate the NIR equation.
- **Exploratory items.** The predictability correlations (`predictability_console.txt`), the candidate scorecard (section 8) and the test-origin context (`test_origin_context.txt`) were not pre-registered. T1b and T4b were pre-registered in `REGIMES.md`.
- **Test-period comparators.** Test numbers (scale 0.68, anchor −3.2, equity 4.6, NIE shares) are quoted from `research_diagnosis_20261126/DIAGNOSIS.md`. No outcome file was reopened.
- **Not run:** origins 2016 Q4 and 2017 Q1 (vintage archive starts 2017 Q2).
- **In-sample candidates.** Design rules were evaluated on the same 20 training origins used to describe them. A rule "justified" here is a training result, not validation.

---

## 11. Files and run order

Folder: `research_regimes_20261126/training_diagnosis/`

- `REGIMES.md`: pre-registered regime cut-offs and finding tests (written before results).
- `TRAINING_DIAGNOSIS.md`: this report.
- `origin_error_decomposition.csv`: 1040 rows, origin × component × piece, with origin-observable and realized regime labels.
- `origin_findings.csv`: 20 rows, all pre-registered test quantities and regime labels.
- `regime_summary.csv`: 330 rows, holds and medians by regime level and basis.
- `candidate_rule_scorecard.csv`, `candidate_rule_scorecard_by_regime.csv`, `candidate_rule_errors_by_origin.csv`: exploratory candidate scorecard.
- `reproduction_checks.txt`, `regime_summary_console.txt`, `predictability_console.txt`, `test_origin_context.txt`: console outputs.

Scripts in `scripts/` (run from the repository root in this order):
1. `01_reproduce.R`: reproduction checks.
2. `02_decompose.R`: per-origin decomposition, Shapley, tests. Writes `origin_error_decomposition.csv` and `origin_findings.csv`.
3. `03_regime_summary.R`: regime summary.
4. `04_predictability.R`: medians by regime and rank correlations.
5. `05_candidate_rules.R`: candidate scorecard.
6. `06_test_origin_context.R`: 2024 Q2 origin labels and frozen structure (origin-observable only).

Frozen files read (not modified): `research_training_20261122/followup/{origin_model.R, gdp_revenue_model.R, net_interest_model.R, alfred_control_inputs.R, alfred_control_forecasts.csv, frozen_macro_vintage_forecasts_2024Q2.csv, philadelphia_real_gdp_vintages.csv, philadelphia_real_gdp_2024Q2.csv, spf_2024Q2.csv}`; `data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv`; `data_splits/training_macro/output_gap_indicators/GDPC1.csv`; `research_drivers_20261126/haiku_episode_angle/data_public/ms_lines_quarterly_2009Q1_2024Q2.csv`; `2025-Table_1A_Historic_Domestic.csv`; `Morgan_Stanley_Balance_Sheet.csv`; `y9c_source/...` (training rows only, through the frozen code).

Note: the frozen code reads the 2025 macro table and the Y-9C source file with row limits, then indexes them to the 62 training quarters. Post-2024 Q2 rows are read into memory by the frozen code, but are not used in any computation here.

---

## 12. Decision question

Should the next step extend the regime sample with a shorter-window replay (for example 20 quarters) to cover the 2012–2016 zero-rate and 2015–18 hiking origins? That changes the frozen specification, but it is the only way to test the rate and balance-sheet rules in regimes other than 2017–22. Or should the training-only rules in section 7 go straight into designing the next holdout, starting 2026 Q4?
