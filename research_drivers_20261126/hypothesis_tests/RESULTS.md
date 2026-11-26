# Two-block PPNR (NII + NNI) vs the four-component benchmark: results

Training data only (2009 Q1 to 2024 Q2). 20 origins (2017 Q2 to 2022 Q1), 32-quarter windows, 9-quarter horizons. Specification and amendments: `PREREGISTRATION.md`. Units: USD bn per quarter; MAE and RMSE pooled over 180 origin x horizon cells.

## 1. Headline

1. **No two-block PPNR beats the frozen four-component candidate.** Its PPNR MAPE is **19.16%**. The best two-block combinations reach **24.1%** (D+F, MAE 0.896). Against the frozen candidate, every two-block combination (and repeat-last) has lower MAE than the frozen candidate in only 3–7 of 20 origins, with paired t between +2.9 and +4.1 (the frozen candidate is significantly better).
2. **Two-block PPNR does beat repeat-last PPNR on MAE and MAPE, but not significantly.** Repeat-last is 1.018 MAE and 28.69% MAPE. The best combinations win 14–15 of 20 origins, with t between -1.07 and -1.88 (not significant at 5%).
3. **The NII block is the real improvement.** VAR A, D and V10 cut NII MAE from 0.327 (damped margin) to 0.250–0.263. V10 beats the damped margin significantly (13 of 20 origins, t = -2.28).
4. **The NNI block does not close the gap.** The best two-block NNI models (E, F) only marginally beat repeat-last NNI. G is worse than repeat-last. The NNI implied by the frozen candidate (NIR minus NIE, descriptive) has MAE 0.654, better than every two-block NNI model. The frozen candidate's advantage comes from its NNI (revenue-expense) side, not from NII.
5. **At horizons 1–2 the frozen candidate loses to repeat-last** (PPNR MAE 0.682 vs 0.573 at h1; 0.740 vs 0.689 at h2). Its advantage is at h3–h9.

## 2. NII block (target: annualised NII / average assets, dollars via frozen origin assets)

| Model | MAE all | RMSE | Bias | MAE h1–4 | MAE h5–9 | MAE later 7 | Wins vs damped | Wins vs repeat-last |
|---|---|---|---|---|---|---|---|---|
| Repeat-last | 0.368 | 0.459 | -0.287 | 0.285 | 0.434 | 0.298 | – | – |
| Damped margin (frozen candidate) | 0.327 | 0.409 | -0.230 | 0.263 | 0.378 | 0.253 | – | – |
| A: rate + margin VAR | 0.263 | 0.323 | +0.002 | 0.224 | 0.295 | 0.239 | 13/20 (t -1.83) | 14/20 (t -2.56 *) |
| B: + deposit share VAR | 0.326 | 0.405 | -0.006 | 0.268 | 0.373 | 0.276 | 10/20 (t -0.01) | 14/20 (t -1.01) |
| C: + slope VAR | 0.266 | 0.323 | -0.013 | 0.228 | 0.297 | 0.238 | 13/20 (t -1.73) | 14/20 (t -2.48 *) |
| D: average A, C, V10 | 0.259 | 0.315 | -0.012 | 0.222 | 0.289 | 0.238 | 14/20 (t -1.99) | 14/20 (t -2.71 *) |
| V10: 10y + margin VAR | 0.250 | 0.305 | -0.025 | 0.215 | 0.279 | 0.238 | 13/20 (t -2.28 *) | 14/20 (t -2.97 *) |

\* = significant at 5% on the paired origin test (|t| > 2.093).

## 3. NNI block (target: annualised NNI / average assets)

| Model | MAE all | RMSE | Bias | MAE h1–4 | MAE h5–9 | MAE later 7 | Wins vs repeat-last NNI |
|---|---|---|---|---|---|---|---|
| Repeat-last NNI | 0.926 | 1.151 | +0.129 | 0.719 | 1.092 | 1.247 | – |
| Trailing 4-quarter mean | 0.865 | 1.080 | +0.100 | 0.638 | 1.047 | 1.232 | – |
| Damped 8-quarter mean | 0.851 | 1.056 | +0.063 | 0.652 | 1.010 | 1.183 | – |
| E: NASDAQ, BAA10Y, NNI ratio | 0.843 | 1.027 | -0.452 | 0.802 | 0.876 | 0.910 | 9/20 (t -1.07) |
| F: NASDAQ, VIX max, NNI ratio | 0.805 | 0.977 | -0.400 | 0.719 | 0.874 | 0.880 | 9/20 (t -1.74) |
| G: NASDAQ, NIR ratio + NIE bridge | 1.036 | 1.311 | -0.751 | 0.963 | 1.094 | 0.943 | 8/20 (t +0.74) |
| *Descriptive, not pre-registered:* NIR - NIE implied by the frozen candidate | 0.654 | 0.789 | -0.020 | 0.664 | 0.646 | 0.751 | 13/20 (t -3.24 *) |

NNI MAPE is not reported (denominator near zero). The G bridge slope on NIE is window-dependent (median -0.10 over the 20 origins, range -0.33 to +0.11, and +0.39 only in the final 2024 window).

## 4. PPNR (MAE in USD bn; MAPE in %)

| Model | MAE all | MAPE all | MAPE h1–4 | MAPE h5–9 | MAPE later 7 | Origins where model MAE < frozen (t of model − frozen) |
|---|---|---|---|---|---|---|
| Repeat-last PPNR | 1.018 | 28.69 | 21.91 | 34.11 | 34.20 | 3/20 (t +3.78) |
| **Frozen four-component candidate** | **0.690** | **19.16** | 19.53 | 18.86 | 19.30 | – |
| D + F (best MAPE) | 0.896 | 24.09 | 20.29 | 27.13 | 27.25 | 4/20 (t +3.39) |
| A + F | 0.896 | 24.15 | 20.37 | 27.18 | 27.40 | 4/20 (t +3.27) |
| C + F | 0.898 | 24.15 | 20.34 | 27.21 | 27.22 | 3/20 (t +3.41) |
| A + E | 0.936 | 25.06 | 22.37 | 27.21 | 27.98 | 5/20 (t +3.50) |
| Damped NII + repeat-last NNI | 1.017 | 28.89 | 21.92 | 34.46 | 35.89 | 3/20 (t +3.79) |

All 30 NII x NNI cells are in `scores_pooled.csv` and `scores_pairwise.csv`. Horizon results: `scores_by_horizon.csv`. Origin results: `scores_by_origin.csv`.

Best two-block combinations beat repeat-last MAE at 6–7 of 9 horizons, all at h3 or later (A+E and D+E miss h3). They do not beat it at h1–h2.

## 5. Hypothesis verdicts (`hypothesis_verdicts.csv`)

IDs carry a prefix: `lit:` (literature file) or `ep:` (episode file), since the two files number hypotheses differently.

| ID | Verdict | Key evidence |
|---|---|---|
| lit:H01 | **supported** | A beats damped margin (0.263 vs 0.327; 13/20) and repeat-last NII (14/20) |
| lit:H02 | supported (marginal) | D 0.259 vs median member 0.263; the best single model is V10 (0.250) |
| lit:H04 | **rejected** | C not lower than A (0.266 vs 0.263); slope effect on margin negative in 20/20 origins |
| lit:H06 | **rejected** | B not lower than A (0.326 vs 0.263); deposit coefficient negative in 20/20 |
| lit:H12 (null) | supported | 0 of 29 candidate combinations meet the rejection rule. Best t vs repeat-last -1.88 |
| lit:H14 | inconclusive | Non-negative 4-quarter NII response in 14/13/10 of 20 origins (A/B/C). Final origin negative for all three |
| ep:H1 | supported | Same-quarter margin beta: median -0.013, none significant at 5% |
| ep:H12 | **rejected** | GDP coefficient still negative with NASDAQ term in 18/20 (2% driver) and 17/20 (Hamilton driver) origins |

All other hypotheses in both files are **not run** (outside the pre-registered list; reasons in `hypothesis_verdicts.csv`). This includes lag-2 claims (ep:H4, H5), which had no sensitivity in the list.

**Rate response (T2, +100bp).** Final origin 2024 Q2, cumulative 4-quarter NII response:
- Level shift (+100bp path held; a post-hoc variant, see section 7): A -0.12, B -0.10, C -0.10 USD bn. Cumulative 9 quarters: A -0.30, B -0.21, C -0.28.
- Pre-registered impulse (one-off rate-change impulse propagated by the VAR): A -0.21, B -0.19, C -0.19 USD bn (4 quarters). The rate level drifts to +2.8 to +3.1pp by quarter 4 under this definition, so it is not a +100bp shift.

## 6. Reproduction and T0

- **Frozen candidate** (`As-of credit and labor`): recomputed PPNR MAPE **19.1557%**, saved 19.1557%. Max abs diff in PPNR and NIR across 180 cells below 1e-13.
- **Damped margin**: matches the saved `SPF short / 25% margin changes` NII forecasts to 6e-15.
- **GDP-gap NIR equation**: my replica of the project's GDP coefficient matches `forecast_nir_from_gdp()` exactly for both drivers and all 20 origins.
- **Repeat-last PPNR**: 28.69% MAPE, matching the README.
- **T0** (`t0_line_mapping.md`): **C888 includes asset-management fees.** Schedule HI item 5(d)(2) explicitly covers investment advisory and management services. C888 minus SEC investment banking is 80–82% of SEC asset-management revenue in 1Q22, 1Q23 and 2Q24. C888 + C886 matches SEC IB + AM + commissions to about 2%. Trading (A220) does not map to SEC trading (gap 0.4–1.4bn).

## 7. Deviations, post-hoc additions and limitations

1. **Pre-registration amendment (before any model run):** A_1 := TA_1 (no 2008 Q4 balance sheet). Affects only origin 2017 Q2. Section 7 of `PREREGISTRATION.md`.
2. **Post-hoc variant (after seeing the first IRF):** the +100bp level-shift response. Added because the pre-registered impulse does not implement "+100bp" (rate level drifts to +2.8pp by quarter 4). The pre-registered number is kept. H14 is reported as inconclusive on both definitions.
3. **Descriptive row added after the first run:** `NNI_FROZEN_IMPLIED` (NIR minus NIE from the frozen candidate). Used only to explain the gap. Not part of any verdict.
4. **Rate path:** the VARs forecast the 3-month rate themselves. The damped margin and the frozen candidate use the archived SPF path. The two sides do not have identical rate information.
5. **Unstable VAR roots:** 3 of 140 fits (origin 2020 Q2: A 1.158, B 1.162, C 1.135). The origin is kept as pre-registered.
6. **Average assets** are proxied by (TA_t + TA_{t-1})/2. The damped benchmark keeps the project's quarter-end definition.
7. **T0 sources:** `sec.gov` returned HTTP 403 to curl, so 2Q24 SEC figures are the brief's (not re-fetched). 1Q22 and 1Q23 come from the 10-Q extract in `published_sources_text/`. The instruction text is the June 2008 Schedule HI edition (2024 instruction URLs returned 404).
8. **Firewall:** file names containing "holdout" were listed (not opened) while searching. No post-2024 Q2 outcome was read. Table 1A was read for its first 194 rows only, and FRED data are truncated at 2024-06-30.
9. **Paired t-tests** are uncorrected and descriptive. Overlapping horizons make the 20 origins dependent. 30 combinations were compared, so multiplicity is not corrected.
10. **Line-level Y-9C reporting timing** (origin quarter treated as known) is the project's convention, not modelled.

## 8. Decision question

The pre-registered verdict is that the two-block structure does not beat the frozen four-component candidate. The one useful finding is that the **NII block (A, D or V10) beats the damped margin inside the frozen candidate's own structure**, while its NNI side is the weak part. **Should the next test swap only the NII block (A/D/V10) into the frozen candidate, keeping its NIR-minus-NIE bridge, under a new pre-registration?** Or should the two-block work stop here?
