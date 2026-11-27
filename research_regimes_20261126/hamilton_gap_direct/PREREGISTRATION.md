# Pre-registration: direct, origin-known Hamilton gap (no GDP projection)

Written 2026-11-26, before any direct-design candidate was computed or scored. Development uses training data only (2009 Q1 – 2024 Q2). The only step that touches 2024 Q3 – 2026 Q3 is section 8, which is informational, run once after the training verdict file is written, and changed nothing afterwards.

## 0. Purpose, status, firewall

0.1 **Purpose.** The previous test (`../hamilton_gap/HAMILTON_GAP.md`) put a lagged Hamilton gap into frozen model F's NIR equation. Its lag 2–4 and distributed-lag specifications used gaps beyond the origin's GDP vintage, which the AR(2) projected, and those projections spiked after 2020. This test asks a different question: does a gap known at the origin, with no GDP projection at any lead, help a direct forecast of NIR and of its line items?

0.2 **Decision.** The direct gap enters the 2024 Q2 model only if all four rules in section 7 hold on training data. Otherwise it does not enter, whatever the informational result.

0.3 **Inputs (allowed, read-only).**
- `hamilton_gap_lib.R` in `../hamilton_gap/` (sourced, not modified). It sources the frozen model (`research_training_20261122/followup/origin_model.R`, `alfred_control_inputs.R`) and defines `gap_series(o)` (origin-o vintage Hamilton gap, h = 8, p = 4), `ppnr_candidate()`, and the aligned series `NIR`, `TA`, `A220`, `C888`, `C886`.
- `data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv` (via the library).
- `research_regimes_20261126/hamilton_gap/regime_variables_by_origin.csv` (origin regime variables from the previous test, reused unchanged so that the regime groups are the same).
- `research_regimes_20261126/hamilton_gap/forecasts_training_long.csv` (validation only: saved F_slot forecasts).
- Test file `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv` (section 8 only).

0.4 **Files written.** Only inside `research_regimes_20261126/hamilton_gap_direct/`. No existing file is modified. Nothing is committed.

## 1. Data, origins and targets

1.1 **Indexing.** Firm quarter index q = 1…62 for 2009 Q1 … 2024 Q2 (as in `origin_model.R`). Origin o is the quarter whose Y-9C is known at the origin.

1.2 **Origins.** The 20 training origins o = 34…53 (2017 Q2 – 2022 Q1). Leads h = 1…9 target quarter t = o + h. The final origin 53 targets 2024 Q2 at lead 9, so no training target lies past the sample.

1.3 **Targets (ratios to quarter-end total assets, percent).** For each quarter t, R_t = 100 × X_t / TA_t, where X is:
- NIR (total noninterest income, the frozen model's NIR slot): target `R_NIR`.
- A220 (Y-9C trading, `nir_trading`): `R_A220`.
- C888 (investment banking, advisory and management fees, `nir_investment_banking`): `R_C888`.
- C886 (brokerage and mutual-fund sales, `nir_brokerage`): `R_C886`.

NIR is the decision target. The three line items are supporting diagnostics only.

## 2. The gap regressor (origin-known, no projection)

2.1 **Definition.** The Hamilton (2018) gap at quarter j from origin o's vintage, `gap_series(o)$G`, as in the previous test. Only quarters in vintage o are used (up to o − 1). Their coefficients use only data through that quarter.

2.2 **Point gap (spec G1).** The newest-vintage gap known at origin s is the gap at quarter s − 1. So the regressor for origin s is g_s = G^(o)[s − 1].

2.3 **Distributed-lag gap (spec G4).** g_s = mean of G^(o)[s − 1], …, G^(o)[s − 4].

2.4 **Vintage convention for history.** Vintages before 2017 Q2 are not available (`philadelphia_real_gdp_vintages.csv` covers 2017 Q2 – 2022 Q1). So for origin o, every gap value in the estimation window, including pairs whose origin s < o, is taken from origin o's own vintage. This is the same convention the previous test used for its window regressors. It means a history regressor may carry GDP revisions made after s. This is stated as a limitation (section 10), not treated as look-ahead in the forecast itself.

2.5 **No projection.** The regressor at any index used is at most quarter o − 1. The code asserts this. Gaps after o − 1 (the projected values in `gap_series`) are never read.

## 3. The direct regression

3.1 **Pairs and window.** For origin o and lead h, the estimation pairs are the targets t in W(o, h) = {max(o − 31, 1 + h), …, o}, with origin s = t − h. So a pair is used only if its target date is ≤ origin (t ≤ o), which is the rule from the brief. The window is the last 32 target quarters, truncated at the start of the firm data (s ≥ 1). Minimum pairs: 20. The run stops if a case falls below 20. For o = 34 at lead 9 there are 25 pairs.

3.2 **Regression (for each origin, lead and target separately).**

  R_{s+h} = a + b · g_s + c · R_s + e

for specs G1 and G4, where R_s is the target's own ratio at origin s. Estimated by OLS on the pairs in W(o, h).

3.3 **Benchmark regression S0 (no gap).** R_{s+h} = a + c · R_s + e, on the same pairs.

3.4 **Forecast.** At origin o, the forecast of R_{o+h} is â + b̂ · g_o + ĉ · R_o, where g_o is the origin-known gap (G1: G^(o)[o − 1]; G4: mean of G^(o)[o − 1…o − 4]) and R_o is the target ratio at origin o. S0 uses â + ĉ · R_o.

3.5 **Scope.** The direct design has no equity term and no credit, vacancy or wage controls. Its benchmark is S0 (the same direct design without the gap), not F's full equation. This asymmetry is stated in section 10.

## 4. Conversion to dollars

4.1 **Primary (decision).** Assets held at origin: NIR_hat(o, h) = R_hat / 100 × TA_o. Origin-known, so no realized-assets oracle is used.

4.2 **Secondary (reported, not decisive).** Assets on a pre-stated origin-known trend. Let g_o = median of the 16 quarterly growth rates TA_r / TA_{r−1} − 1 for r = o − 15, …, o. Then TA_hat(o + h) = TA_o × (1 + g_o / 2)^h, and NIR_hat = R_hat / 100 × TA_hat. This trend is fixed here and was not chosen after seeing results.

4.3 **Line items.** A220, C888 and C886 are converted the same way (primary and secondary) to dollars and scored in dollars. They are also scored as ratio errors in basis points of TA (1 bp = 0.01 pp), which needs no assets.

## 5. Benchmarks

5.1 **S0 direct (no gap)** with the same conversions.

5.2 **Repeat-last NIR.** NIR_o held flat for leads 1…9 (dollars).

5.3 **Frozen NIR slot F.** `precompute(o, date[o + 1:9], origin_controls = quarterly_controls(o))`, NIR = `Forecast$NIR` ("GDP gap average"). Its training values are validated against the saved training file (section 9): NIR MAE 1.178500, PPNR MAE 0.690386, all leads, 20 origins.

## 6. PPNR when a candidate NIR is plugged into F's slot

6.1 Only the cost term depends on NIR. In `origin_model.R::precompute`, NIE = .75 · compact + .25 · cost_forecast, with cost_forecast = share · (NIR + n) + other · inflation_factor. Therefore a candidate NIR_c changes NIE by .25 · share_h · (NIR_c − NIR_F), and II, IE, n and the share are unchanged. So

  NIE_c = NIE_F + .25 · share_h · (NIR_c − NIR_F),
  PPNR_c = II_F − IE_F + NIR_c − NIE_c,

which is the algebra in `ppnr_candidate()`. "Recomputed" here means this exact term-by-term update (section 9 checks it). It is not a re-run through a modified copy of `precompute`, because that function takes NIR from `forecast_nir_from_gdp` and has no injection point.

6.2 Actual PPNR = `train$PPNR` / 1e6 (USD bn), with identity II − IE + NIR − NIE checked in the training file.

## 7. Metrics and the decision rule

7.1 **Scores.** For each candidate and benchmark: dollar MAE of NIR (USD bn) by lead group 1–4, 5–9, and 1–9, and by each lead 1…9. Origin-level score = mean over the leads in the group. MAE = mean over origins.

7.2 **Paired comparisons.** Mean difference in origin-level MAE, origins improved (candidate origin score < comparator's), and a 95% percentile interval from a paired bootstrap over origins (2,000 resamples, seed 20261126).

7.3 **PPNR.** PPNR MAE (USD bn) and PPNR MAPE (%), leads 1–9, for F and for the candidate's NIR plugged into F's slot (primary conversion).

7.4 **Regime groups.** The same origin-defined groups as the previous test, reused from `regime_variables_by_origin.csv`:
- Rate: trailing 4-quarter change in the 3-month Treasury, "rising" if > +0.5 pp, "falling" if < −0.5 pp, else "stable".
- Equity: trailing 4-quarter sum of 100 × Δlog(DJ Total Stock Market), "up" if ≥ 0, "down" if < 0.
- Cycle: sign of the newest-vintage Hamilton gap at origin o − 1 ("positive" or "negative").

A group with fewer than 4 origins has no verdict. These groups overlap heavily (section 10).

7.5 **Best-by-rule spec X.** Of G1 and G4, the spec with the lower all-lead primary NIR MAE (leads 1–9, 20 origins). Decided on training data only, before the informational run.

7.6 **Decision rule (fixed here).** The direct gap enters the 2024 Q2 model only if X passes all four:

- **D1.** X's all-lead primary NIR MAE < 1.178 (literal). F's exact value is 1.178500, so this threshold is 0.0005 stricter than "lower than F". Both the literal verdict and the verdict against 1.178500 are reported. The literal one governs.
- **D2.** X's primary NIR origin score is lower than F's in at least 11 of 20 origins (strict <; origin score = mean over leads 1–9).
- **D3.** X's PPNR MAE over leads 1–9, plugged into F's slot, is < 0.690 (literal). F's exact value is 0.690386, so the same caveat applies. Both verdicts are reported; the literal one governs.
- **D4.** X's all-lead primary NIR MAE is lower than F's within at least two eligible regime groups (groups with ≥ 4 origins; "gain" means the group's mean NIR MAE is lower than F's in that group). No worse-count limit is imposed.

Secondary-assets results, the line items, and the comparison against S0 are reported but do not decide the rule.

## 8. Informational test (after the training verdict file)

8.1 Only after `TRAINING_VERDICT.md` is written, run X once from origin o = 62 (2024 Q2) with the 2024 Q2 vintage and origin-known assets (primary and secondary). Score NIR and PPNR for leads 1–9 against `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv`. Also report S0 direct, F and repeat-last on the same quarters, for context.

8.2 **Labelling.** Every output of this step is labelled **INFORMATIONAL — test period already spent**. The 2026-11-26 final test and the previous Hamilton test both used this window. It is not a clean out-of-sample test and cannot be a basis for selecting X, its gap definition, or any rule.

8.3 The test file has no line items and no total assets, so the line items are not scored on the test period. The primary conversion needs only origin assets, so it is scored. No other conversion is possible.

8.4 Nothing about X, the gap, the window or the rule is changed after the informational result.

## 9. Validation (code checks, not results)

9.1 **V1 (F replication).** Recompute F's NIR and PPNR at the 20 training origins and compare with `forecasts_training_long.csv` (F_slot rows). Tolerance 1e-8 bn.

9.2 **V2 (gap indexing).** At every origin and every regressor, assert that the largest vintage quarter index used is ≤ o − 1 (no projected gap read).

9.3 **V3 (pairs).** Assert every pair has t ≤ o, s ≥ 1, and count ≥ 20.

9.4 **V4 (PPNR identity).** Assert PPNR_c with NIR_c = NIR_F returns F's PPNR, and the identity II − IE + NIR − NIE = PPNR in the training file (tolerance 1e-6 bn).

9.5 **V5 (ratio construction).** Assert R_t × TA_t / 100 reproduces the dollar series for each target.

Any failed check stops the run. The fix is recorded in `TRAINING_VERDICT.md`, not patched silently.

## 10. Known limitations, stated before results

- Twenty origins overlap heavily (28 distinct target quarters). Origin counts and bootstrap intervals are not independent-sample evidence.
- **Asymmetry with F.** The direct design has no equity term and no credit, vacancy or wage controls. F has all of them. S0 is the right comparison for the gap; F is the comparison for the slot. Both are reported.
- **Revision convention.** History gaps come from origin o's vintage (section 2.4). They may carry revisions made after the pair's origin. This flatters the gap design if anything.
- Pairs at early origins are truncated at the firm data start, so windows at origins 34–40 and long leads have fewer than 32 pairs.
- Regime groups overlap heavily. The falling-rate and negative-gap groups are mostly 2020–2021.
- Ratio targets are converted with origin assets (primary). The secondary trend is a fixed assumption, not a forecast.
- The PPNR plug-in is the exact cost-term algebra of section 6, not a full re-run of the frozen model.
