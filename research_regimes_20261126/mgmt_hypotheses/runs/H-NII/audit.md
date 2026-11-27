# H-NII training audit — Y-9C NII, margin-change explanation and bridged predictive test

Scope: training period only (labels 2009 Q1–2024 Q2; origins up to 2024 Q1; no target after 2024 Q2). Brief: `briefs/13_H_NII.md`, executed under `PROGRAM.md` and `USEFULNESS_CRITERIA.md`. Lead decisions applied: F only from saved `f_train.csv`; EVE cells on the deadline-assumed Y-9C clock labelled `assumption_based_eve`; no EVE cell before 2014 Q1; rates only on or before the cutoff; degenerate-by-construction slots reported as design flaws with p = NA; raw p-values only (no local multiplicity decision). No test-period row was read or scored, and no winner was frozen.

**Result in one paragraph.** H-NII does not pass the training evidence. The explanatory claim block is not jointly associated with the margin change over 2009 Q4–2024 Q2 (raw p = 0.950), and the stability test rejects a common relationship across eras (raw p = 0.0024) because the funding and loan-growth coefficients change sign between eras. No predictive slot clears the local gates: the claim revision adds nothing to the no-claim control at h1–h4 (gains ≤ 2%, R² < 0) and worsens native NII at leads 2, 3 and 5–9. Gains over repeat-last come from the control term, not from the rate × funding claim. Raw p-values are EVE 0.465, h1 0.813, h4 0.892, path 0.954. Zero promotions.

---

## 1. Model that actually ran

**Explanatory (association only).** Response Δm_t, with m_t = 40000 × NII_t / A_(t−1) (annualised bp of opening assets). Regressors: intercept, three quarter-of-year dummies (target quarter), prior change Δm_(t−1), and the claim block
- x1 = r_t − r_(t−1) (pp),
- x2 = r_t·S_(t−1) − r_(t−1)·S_(t−2) (funding term; S = interest-bearing deposits / total assets, opening exposure),
- x3 = Δlog L_(t−1) (loan growth, lagged),
- x4 = Δlog A_(t−1) (asset growth, lagged).

OLS with lag-4 Bartlett Newey–West covariance, calendar-quarter-aligned lags, n/(n−k) finite-sample correction. Wald χ²(4) for the claim block. Full sample 2009 Q4–2024 Q2 (n = 59), era fits 2009 Q4–2016 Q4 (n = 29) and 2017 Q1–2024 Q2 (n = 30), and a pooled model with every regressor interacted with post-2016 (stability: Wald χ²(4) on the four claim × post terms). Full-sample HAC coefficients and standard errors were reproduced independently with statsmodels (`cov_type=HAC`, maxlags 4, Bartlett): identical to 1e-4.

**Predictive (bridged to PPNR).** For each clock and lead, direct ridge on the response 40000 × (NII_t − B_s)/A_s, with B_s = NII_s (repeat-last). Features frozen at issue. Common unpenalised intercept and three target-quarter dummies; penalised standardised slopes (λ = 1, fit-sample mean and population SD). Common control 40000 × (NII_s − NII_(s−1))/A_s. No-claim fit = control only; augmented fit = control + claim block; both on the same calibration rows (latest 24 complete matured rows, minimum 16). Zero-variance columns get slope zero and a flag (none triggered). Seasonal non-identification falls back to B (none triggered).

| Clock | Origin s | Rate quarter u | Target | Training rows |
|---|---|---|---|---|
| Q primary, h = 1…9 | o (quarter end, 23:59:59 NY) | o − 1 | o + h | 24 latest matured, target ≤ o |
| Q secondary, h1 / h4 | o | o − 1 | o + 1 / o + 4 | 24 |
| EVE (assumption-based) | T − 1 | T | T (2018 Q1–2024 Q2) | 16–24, targets 2014 Q1…T−1 |

Path = the nine-lead grid from each of the 20 origins 2017 Q2–2022 Q1 (180 cells, 28 target quarters). Each (origin, lead) is its own fit, frozen at its origin.

**Aggregate (PPNR) translation.** Revision d = augmented − no-claim is added to F's NII (II fixed, IE = II − NII, NIR and NIE from F). Therefore PPNR_cand = F_PPNR + d, and PPNR = II − IE + NIR − NIE holds to 1e-10 on every row (`checks_log.txt`). At EVE the base is the prior-quarter Y-9C components (saved-vintage labels; first-public dates not verified).

**Benchmarks.** Repeat-last (RL), seasonal repeat (SR, latest eligible same calendar quarter ≤ origin), the no-claim fit, F NII (= II − IE, Q pseudo-real-time), V10 and ensemble NII (aligned Q grid h1 and h4 only), and PPNR benchmarks: F aggregate base, aggregate RL, aggregate SR.

**Inference.** Paired circular moving-block bootstrap, 10,000 draws, seed 20261127; block length 4 (EVE, h1, h4) and 9 (path); calendar target-quarter equal weights (path cells split equally). One-sided centred p = (1 + #(D* − D ≤ D)) / (1 + B_valid), D = candidate − benchmark MAE. All slots had 100% valid draws. An explicit-loop re-implementation reproduced the three checked p-values exactly (`checks_log.txt`).

## 2. Files

**Read (all gated on the leading period key ≤ 2024 Q2 before parsing; hashes in `manifest.csv`):**
- `data/ms/ms_y9c_training.csv`: Y-9C lines, 2009 Q1–2024 Q2 (II, IE, NIR, NIE, NII, PPNR, Total_assets_pit).
- `data/drivers/balance_training.csv`: D02 balances (total assets, interest-bearing deposits, loans held for investment). Total assets equal the Y-9C line exactly (max difference 0).
- `data/drivers/macro_activity_training.csv`: DGS3MO quarterly mean only, 2008 Q1–2024 Q2 (lag history for 2009 origins).
- `data/ms/ms_clock.csv`: EVE cutoffs, 2014 Q1–2024 Q2, margin 58–71 days after the assumed Y-9C deadline.
- `data/ms/f_train.csv`: saved F cells (180; II, IE, NIR, NIE, PPNR_F).
- `data/ms/nii_controls_train.csv`: V10 and ensemble forecasts (360 rows, forecast-only, origin/target checked).
- `data/ms/scripts/gate_util.py`, `data/drivers/hashes.json`, `data/ms/coverage.md`, `data/drivers/coverage_report.md`, `data/drivers/evidence_coverage_register.csv`: documentation and gating pattern only; no values from these were used.
- `runs/H-COMP/code/*.py`: pattern code only. The H-COMP audit, scores and forecast outputs were not opened.

**Not read:** `data/ms/f_path_2024q2.csv` (the 2024 Q2-origin path, which would need the test period) and `model_2024Q2/d_fee_bridge/scripts/s2_reproduce_F.R` (not run), `var_interest/results/rolling_forecasts.csv` (controls taken from D00's validated snapshot), any 2024 Q3+ row, test-period report or directory.

**Written (`runs/H-NII/`):** `explanatory*.csv`, `dollar_identity_by_*.csv`, `asset_scale_sensitivity_conditional.csv`, `explanatory_sign_check.csv`, `forecasts.csv`, `fit.csv`, `scores.csv`, `raw_p.csv`, `gates_local.csv`, `grid_counts.csv`, `fallback_cells.csv`, `path_cumulative.csv`, `path_by_lead.csv`, `descriptive_F_h1_reference_on_EVE_dates.csv`, `manifest.csv`, `read_skip_log.csv`, `run_summary.json`, `run_stdout.txt`, `run_stderr.txt`, `checks_log.txt`, `training_decision.md`, `training_decision.sha256`; code in `code/` (`load_inputs.py`, `hnii_run.py`, `verify_checks.py`).

## 3. Firewall

- Gating: each file is read by its leading key before any payload is tokenised. Out-of-period records skipped = 0 in all six input files (`read_skip_log.csv`), so no post-cutoff record was materialised.
- Output check: maximum target = 2024 Q2, maximum origin = 2024 Q1, asserted in code and in `verify_checks.py`.
- No outcome after 2024 Q2 was read, scored, plotted or used for a feature. No test-period score exists. No winner was selected, so nothing was frozen or hashed beyond the training decision file. The 2024 Q2-origin forecasts were not generated (they need `f_path_2024q2.csv`, which was not read).
- Inherited disclosure: `data/drivers/coverage_report.md` (data-agent document, read as text) records a D02 diagnostic that printed one 2024 Q4 fee row and some 2025 workbook entries. I read the description only; none of those values is in my inputs or outputs. The coordinator should record that incident before any test release.

## 4. Explanatory results

Full table: `explanatory.csv`, coefficients with HAC 95% intervals: `explanatory_coefficients.csv`, stability terms: `explanatory_stability_pooled_terms.csv`.

| Sample | n | df (aug.) | Adj R² no-claim → augmented | Δ adj R² | Claim Wald χ²(4) | Raw p | Support |
|---|---|---|---|---|---|---|---|
| 2009 Q4–2024 Q2 (standalone) | 59 | 50 | 0.156 → 0.101 | −0.056 | 0.71 | **0.950** | ok |
| 2009 Q4–2016 Q4 | 29 | 20 | 0.101 → 0.080 | −0.021 | 19.15 | 0.00073 | ok |
| 2017 Q1–2024 Q2 | 30 | 21 | 0.378 → 0.376 | −0.002 | 7.45 | 0.114 | ok |
| Pooled stability (claim × post, all controls × post) | 59 | 41 | — | — | 16.54 | **0.00237** | ok |

Signed coefficients, annualised bp per unit (95% HAC interval):
- Full sample: Δr (per pp) −2.26 (−31.3, 26.8); funding term x2 +8.01 (−101.4, 117.4); Δlog L_(t−1) −18.6 (−86.3, 49.0); Δlog A_(t−1) +13.8 (−50.7, 78.2).
- 2017 Q1–2024 Q2: Δr +5.94 (−21.3, 33.2); funding term −10.05 (−119.3, 99.2); Δlog L_(t−1) **+101.0 (10.1, 192.0)**; Δlog A_(t−1) −75.5 (−189.4, 38.4).
- 2009 Q4–2016 Q4: Δr −187.4 (−634.6, 259.7); funding term +572.8 (−1651, 2797); Δlog L_(t−1) −41.2 (−97.2, 14.8); Δlog A_(t−1) −1.4 (−148, 146).

USD bn per unit per quarter at the full-sample mean opening assets: Δr −0.052 per pp; funding term +0.183; Δlog L −0.425; Δlog A +0.315. Individual intervals are wide relative to the point estimates.

**Expected-sign check (`explanatory_sign_check.csv`).**
- Funding term (designated −): full sample **+8.0, opposite sign**, CI spans zero. Era 2017–2024 −10.1 (matches, CI spans zero). Era 2009–2016 +572.8 (opposite).
- Loan growth (designated +): full sample **−18.6, opposite sign**, CI spans zero. Era 2017–2024 +101.0, matches and the CI excludes zero. Era 2009–2016 −41.2, opposite.
- Δr and Δlog A are two-sided by design.

**Conditioning and collinearity.** The rate change and the funding term are almost collinear: corr(Δr, x2) = 0.976 in 2017–2024, 0.948 in 2009–2016, 0.976 over the full sample. Condition number of the standardised claim block 9.6 (full), 7.2 (2009–2016), 10.3 (2017–2024); full standardised design 10.3. In 2009–2016 the policy rate was near zero (mean 0.10%; sd of Δr 0.054 pp, against 0.501 pp in 2017–2024). The era-1 joint Wald is driven by large, offsetting, collinear coefficients with individually wide intervals. It is not a stable, interpretable association, and I do not report it as one.

**Dollar identity (exact; `dollar_identity_by_era.csv`).** ΔNII_t = mean(A_open)·Δm_t/40000 + mean(m)·ΔA_open/40000, asserted each quarter to 1e-9 and exact at era level to 4e-16.
- 2009 Q4–2016 Q4: ΣΔNII = 0.728 bn = asset-scale part 0.630 + margin part 0.098.
- 2017 Q1–2024 Q2: ΣΔNII = 1.998 bn = asset-scale part 1.118 + margin part 0.880.
- Margin sign: 26 of 29 quarters positive in 2009–2016 (three negative: 2011 Q2 −15.0 bp, 2012 Q2 −4.1, 2012 Q3 −2.6), 30 of 30 in 2017–2024. The −32.9 bp of 2009 Q2 is before the explanatory sample (needed only as a lag).
- Conditional arithmetic at fixed positive margin (`asset_scale_sensitivity_conditional.csv`): +1% opening assets gives +1% NII, i.e. +0.178 bn summed over the 26 positive-margin quarters of 2009–2016 and +0.638 bn over the 30 of 2017–2024. Not estimated; margin ≤ 0 quarters excluded.

**Explanatory verdict.** Joint claim association not supported (p = 0.950). Stability fails (p = 0.0024; the designated signs hold only in 2017–2024 and only for loan growth, which is a within-era association conditional on the controls). Mechanism unconfirmed: the full-sample loan-growth sign is opposite to the registered expectation. Association-only, no causal reading.

## 5. Predictive results vs benchmarks (training grid, full grid including fallbacks)

Fallback cells: 0 of 180 Q primary, 0 of 26 EVE (all cells fit, all with active claim slopes). Full counts: `grid_counts.csv`; per-cell reasons: `forecasts.csv`, `fit.csv`.

| Slot (targets, years) | Contrast | MAE cand | MAE bench | Gain | OOS R² | Raw p | Valid draws |
|---|---|---|---|---|---|---|---|
| EVE assumption-based (26, 7) | native vs RL | 0.211 | 0.218 | 3.4% | 0.124 | 0.407 | 100% |
| | native vs SR | 0.211 | 0.323 | 34.7% | 0.453 | **0.0080** | 100% |
| | native vs no-claim | 0.211 | 0.212 | 0.4% | −0.076 | 0.465 | 100% |
| | PPNR vs aggregate RL | 0.662 | 0.694 | 4.7% | 0.079 | 0.202 | 100% |
| | PPNR vs aggregate SR | 0.662 | 0.832 | 20.5% | 0.309 | 0.174 | 100% |
| | PPNR vs base (duplicate of RL, NA) | — | — | — | — | NA | — |
| | NII guard (bridged) | — | — | **+23.0%** deterioration | — | — | — |
| h1 (20, 6) | native vs RL | 0.201 | 0.206 | 2.5% | 0.090 | 0.454 | 100% |
| | native vs SR | 0.201 | 0.301 | 33.1% | 0.490 | 0.078 | 100% |
| | native vs no-claim | 0.201 | 0.205 | 2.0% | −0.018 | 0.434 | 100% |
| | native vs F (II − IE) | 0.201 | 0.194 | −3.5% | −0.015 | 0.577 | 100% |
| | native vs V10 | 0.201 | 0.217 | 7.4% | 0.015 | 0.388 | 100% |
| | native vs ensemble | 0.201 | 0.215 | 6.4% | 0.027 | 0.410 | 100% |
| | PPNR vs F | 0.675 | 0.682 | 1.1% | 0.122 | 0.410 | 100% |
| | PPNR vs aggregate RL | 0.675 | 0.573 | −17.7% | −0.100 | 0.813 | 100% |
| | PPNR vs aggregate SR | 0.675 | 0.738 | 8.6% | 0.306 | 0.235 | 100% |
| | NII guard (bridged) | — | — | **+28.0%** | — | — | — |
| h4 (20, 6) | native vs RL | 0.238 | 0.317 | 24.8% | 0.341 | 0.130 | 100% |
| | native vs SR (duplicate of RL at h4, NA) | — | — | — | — | NA | — |
| | native vs no-claim | 0.238 | 0.240 | 0.7% | −0.103 | 0.458 | 100% |
| | native vs F | 0.238 | 0.283 | 16.0% | 0.188 | 0.221 | 100% |
| | native vs V10 | 0.238 | 0.181 | **−31.2%** | −0.816 | 0.892 | 100% |
| | native vs ensemble | 0.238 | 0.194 | **−22.7%** | −0.574 | 0.820 | 100% |
| | PPNR vs F | 0.574 | 0.651 | 11.8% | 0.375 | 0.131 | 100% |
| | PPNR vs aggregate RL | 0.574 | 0.900 | 36.2% | 0.642 | 0.0096 | 100% |
| | PPNR vs aggregate SR (duplicate of RL, NA) | — | — | — | — | NA | — |
| | NII guard (bridged) | — | — | 1.6% | — | — | — |
| Path, PPNR only (28, 8; 180 cells, 20 complete origins) | PPNR vs F | 0.748 | 0.677 | **−10.4%** | −0.204 | 0.954 | 100% |
| | PPNR vs aggregate RL | 0.748 | 0.971 | 23.0% | 0.415 | 0.067 | 100% |
| | PPNR vs aggregate SR | 0.748 | 0.980 | 23.7% | 0.425 | 0.116 | 100% |
| | NII guard (bridged) | — | — | **+29.6%** | — | — | — |

Slot raw p (max over applicable required contrasts): EVE 0.465; h1 0.813; h4 0.892; path 0.954. Full detail, MAPE (candidate and benchmark, with the |actual| ≥ 0.5 sensitivity), RMSE, signed errors, bootstrap intervals and leave-one-year-out signs: `scores.csv`. Tables below are generated from those files.

**Native per lead (Q primary, USD bn MAE; `path_by_lead.csv`).** Native NII is within 0.02 bn of the no-claim control at leads 1 and 4 only. Leads 2, 3 and 5–9 are worse than the no-claim control, and at lead 6 the augmented error is 1.7 times the no-claim error. Against repeat-last the augmented fit is better at leads 1–5 and worse at 6–9. Against F it is worse at leads 1, 3 and 6–9.

| Lead | Cand (aug) | No-claim | RL | F NII |
|---|---|---|---|---|
| 1 | 0.201 | 0.205 | 0.206 | 0.194 |
| 2 | 0.250 | 0.202 | 0.302 | 0.286 |
| 3 | 0.292 | 0.221 | 0.317 | 0.290 |
| 4 | 0.238 | 0.240 | 0.317 | 0.283 |
| 5 | 0.299 | 0.274 | 0.355 | 0.315 |
| 6 | 0.497 | 0.290 | 0.389 | 0.341 |
| 7 | 0.649 | 0.336 | 0.439 | 0.373 |
| 8 | 0.719 | 0.363 | 0.453 | 0.389 |
| 9 | 0.770 | 0.342 | 0.538 | 0.471 |

**Bridged PPNR per lead (Q primary, MAE; `path_by_lead.csv`).** Candidate vs F: leads 1–6 favour the candidate (+1.1%, +7.6%, +12.0%, +11.8%, +22.6%, +1.5%); leads 7–9 disfavour it (−40.8%, −64.1%, −43.2%). The lead-4 PPNR gain is not NII accuracy. The NII-only guard moves 1.6%, and the PPNR gain comes from the revision partly offsetting F's NIR − NIE error (that component's MAE is 0.620 at lead 4). This is an offset, not an improvement in the component.

**Path cumulative (`path_cumulative.csv`).** Over 20 origins, summed signed nine-quarter PPNR error: candidate −15.6, F −45.0 (USD bn), so the candidate's cumulative bias is smaller. Mean absolute nine-quarter cumulative error: candidate 3.67 vs F 3.97 (−7.6%). The per-quarter PPNR MAE is nevertheless worse than F over the full path (0.748 vs 0.677), so the path gate fails.

**Descriptive only.**
- Matched F h1 reference on EVE dates (18 dates, labelled Q, no selection weight): EVE candidate MAE 0.194, F h1 0.201, no-claim 0.207, RL 0.211.
- Secondary h1 (8 targets, 3 years) and h4 (5 targets, 2 years): native RL and no-claim only, zero weight, too few cells to support any statement. The candidate is worse than RL in h1 secondary (−28%).
- In-sample adjusted R² (median over fits): Q primary, augmented 0.484 vs no-claim 0.380. The augmented advantage is +0.11 to +0.16 at leads 4–6 and turns negative at leads 8–9 (−0.06, −0.09). Out-of-sample, the claim block adds nothing at any lead.

## 6. Gates and verdict per hypothesis (`gates_local.csv`)

| Slot | Gate 1 (coverage/support) | Gate 2 (comparators, guard, no-claim) | Local status |
|---|---|---|---|
| EVE assumption-based | fails strict public-by rule (by design) | fails: native vs RL 3.4% (<5%), vs no-claim 0.4% with R² < 0 and LOYO sign failure; PPNR vs RL 4.7% (<5%); NII guard +23% | not promotable |
| h1 | pass (20 targets, 6 years, 100% coverage/features) | fails: vs no-claim 2.0% and R² < 0; vs F and PPNR vs RL negative; NII guard +28% | not promotable |
| h4 | pass (20 targets, 6 years) | fails: vs no-claim 0.7% with R² < 0; vs V10 and ensemble negative; PPNR vs F and RL pass | not promotable |
| Path (PPNR) | pass (28 targets, 8 years, 20 complete origins) | fails: PPNR vs F −10.4%; NII guard +30%; candidate vs no-claim on eligible cells not positive (candidate worse) | not promotable |

Verdict per hypothesis (H-NII):
- **Explanation:** not supported. Joint claim association p = 0.950. Stability rejected (p = 0.0024). Designated signs are opposite in the full sample for both the funding term and loan growth, so the management mechanism is unconfirmed. The only designated-sign association is loan growth in 2017–2024, a within-era association conditional on controls.
- **Prediction:** not supported. No EVE, h1, h4 or path slot passes gate 2. The gains over repeat-last come from the no-claim control, which the claim revision does not improve. The bridged PPNR candidate beats F only at leads 1–6, and at a PPNR level that is partly an offset of NIR − NIE error.
- **Zero promotions.** This is an allowed outcome. The coordinator runs BH/BY across the 39 registry p-values, and no H-NII utility p is below 0.465. A p above 0.10 cannot pass BH or BY at q = 0.10 whatever the other families show, so no H-NII slot can clear either.

## 7. Frozen winner

None. No slot passed the local gates, so no winner was selected and nothing was frozen. No 2024 Q2-origin forecast was produced or hashed. The only hash is of the training decision draft (`training_decision.sha256`), offered for the coordinator's custody record.

## 8. Deviations and interpretations (for coordinator confirmation)

1. **Rate publication lag at the Q origin.** The lead's "dated on or before the cutoff" is a necessary condition. I also applied the brief's "preserve the documented business-day publication lag". The origin quarter's 3-month mean is not complete at 23:59:59 on quarter-end, so u = o − 1 at Q. Rates are only quarterly means in the snapshot. The next-business-day lag is an assumption; the repo says the row-level lag is not verified. The alternative (u = o) was not run.
2. **Degenerate contrasts as NA.** Three contrasts duplicate another required benchmark on every cell: h4 SR ≡ RL (native and PPNR, since SR and RL coincide when the target shares the origin's quarter), and EVE PPNR base ≡ aggregate RL (the brief defines both from the same prior-release components). I set those p = NA with the reason in `scores.csv`, and each slot's p is the max over its remaining contrasts. I read "degenerate-by-construction slots" at contrast level, since no whole slot is degenerate here. H-COMP's h4 zero-variance feature analogue does not arise, because the H-NII claim block does not depend on the lead. Please confirm.
3. **V10 and ensemble** are required at h1 and h4 only. Both match all 180 primary cells (origin, target and lead; D00 reports 0 mismatches). They do not exist at EVE or for the secondary grids, and they are not required on the path (path tests PPNR only).
4. **NII-to-PPNR bridge.** NII is a Y-9C line with an exact identity (II − IE = NII; PPNR identity to 1e-10), so the bridge is evidenced without the IB/WM bridge check. The revision enters NII only. No NIR or NIE change.
5. **EVE aggregate base** uses the saved-vintage prior-quarter Y-9C components. Their first-public dates are not verified, so the base is assumption-based, as is the EVE clock.
6. **EVE scoring** is computed and labelled `assumption_based_eve`. Under PROGRAM §4 gate 1 it cannot be promoted because it fails the strict public-by requirement.
7. **Secondary h1/h4 grids** are descriptive (zero weight). F, V10 and ensemble have no forecasts beyond 2022 Q1 origins, so only native RL, SR and no-claim are scored there.
8. **Wald test** uses χ²(4) with the finite-sample-corrected HAC covariance. I did not use an F approximation.
9. **Sign mismatch** is reported in §4 and the check file, not corrected.
10. **+1% sensitivity** is conditional arithmetic at positive margins only; it is not an estimate.
11. **NII MAPE denominators.** Every scored NII actual is ≥ 0.5 in magnitude, so the |actual| ≥ 0.5 sensitivity equals the full MAPE; no quarter is dropped.
12. **Multiplicity.** No local BH/BY; raw p-values are the registry values.

## 9. Limitations

- **Short, regime-dependent sample.** The 2009–2016 era has near-zero rates (mean 0.10%, Δr sd 0.054 pp), so the rate terms are barely identified there. The 2017–2024 era has 30 quarters and rates that moved a lot.
- **Collinearity.** The rate change and the funding term correlate at 0.95–0.98. The separate funding-exposure effect is not identified in this sample, whatever the intervals say.
- **Exposure proxy.** S = interest-bearing deposits / total assets is a funding-intensity proxy, not a sweep or product-mix measure. No product or sweep series is in D02.
- **Clock.** Q is pseudo-real-time (Y-9C), so Q results are not deployable. EVE depends on the deadline assumption for the prior-quarter Y-9C. Target-quarter rate history at EVE assumes the documented next-business-day lag, which is not verified row by row.
- **Labels.** NII labels are saved-vintage evaluation labels with unverified first-public dates.
- **Predictive variance.** 24 rows and nine parameters with λ = 1 fixed. Augmented fits increase in-sample R² but not out-of-sample R² in this run, which indicates overfitting at longer leads.
- **Serial overlap.** Targets overlap across leads. The block bootstrap accounts for this, but effective independent blocks are few: EVE 7, h1 5, h4 5, path 4 (`scores.csv`).
- **Single run.** No robustness variant (rate lag, λ, window length) was run; none was authorised, and I did not tune.

---

## Appendix A — generated tables

Generated from the final-run output files `explanatory.csv`, `explanatory_sign_check.csv`, `gates_local.csv`, `scores.csv`, `path_by_lead.csv` and `descriptive_F_h1_reference_on_EVE_dates.csv` (independent checks in `checks_log.txt`).

### A1. Explanatory fits (`explanatory.csv`)

| model | sample | n | k_aug | df_resid_aug | adj_r2_no_claim | adj_r2_aug | delta_adj_r2 | r2_aug | claim_wald_chi2_df4 | claim_wald_p_raw | support_ok |
|---|---|---|---|---|---|---|---|---|---|---|---|
| full_2009Q4_2024Q2 | 2009Q4-2024Q2 | 59 | 9 | 50 | 0.1564 | 0.1008 | -0.05557 | 0.2248 | 0.7074 | 0.9504 | True |
| era_2009Q4-2016Q4 | 2009Q4-2016Q4 | 29 | 9 | 20 | 0.1008 | 0.0796 | -0.02118 | 0.3426 | 19.15 | 0.000733 | True |
| era_2017Q1-2024Q2 | 2017Q1-2024Q2 | 30 | 9 | 21 | 0.3781 | 0.3758 | -0.002309 | 0.548 | 7.445 | 0.1142 | True |
| pooled_stability | 2009Q4-2024Q2 | 59 | 18 | 41 |  | 0.1886 |  | 0.4264 | 16.54 | 0.00237 | True |

### A2. Expected-sign check (`explanatory_sign_check.csv`)

| term | expected | coef | ci95 | sign_matches | ci_excludes_zero |
|---|---|---|---|---|---|
| fund_term_x2 | negative (designated) | 8.007 | (np.float64(-101.40938759525679), np.float64(117.42320761632297)) | False | False |
| dlogL_lag1 | positive (designated) | -18.6 | (np.float64(-86.25026649734008), np.float64(49.046759975740514)) | False | False |
| dR_t | two-sided | -2.256 | (np.float64(-31.291020423751327), np.float64(26.778949147895005)) |  |  |
| dlogA_lag1 | two-sided | 13.77 | (np.float64(-50.67649961010264), np.float64(78.2111448040971)) |  |  |

### A3. Local gates (`gates_local.csv`, gate 3–4 left to coordinator)

| slot | gate1_coverage_support | gate1_strict_public_by | gate1_pass | gate2_pass | gate2_nc_positive_on_eligible | n_paired | scheduled | n_targets | n_years | raw_p_slot |
|---|---|---|---|---|---|---|---|---|---|---|
| EVE | True | False | False | False | True | 26 | 26 | 26 | 7 | 0.4655 |
| h1 | True | True | True | False | True | 20 | 20 | 20 | 6 | 0.8127 |
| h4 | True | True | True | False | True | 20 | 20 | 20 | 6 | 0.8924 |
| path | True | True | True | False | False | 180 | 180 | 28 | 8 | 0.9536 |
| h1_secondary | False | True | False | False | False | 8 | 8 | 8 | 3 | 0.8747 |
| h4_secondary | False | True | False | False | True | 5 | 5 | 5 | 2 | 0.9598 |

### A4. Full scoring detail, full grid including fallbacks (`scores.csv`)

Paired intervals: bootstrap D = candidate − benchmark MAE (USD bn) and OOS R² 95% percentile intervals; 10,000 draws; seed 20261127. Guardrails are in A5.

| slot | contrast | status | n_cells | n_targets | n_years | MAE_cand | MAE_bench | D_MAE_cand_minus_bench | gain_pct | RMSE_cand | RMSE_bench | ME_cand_signed | ME_bench_signed | OOS_R2 | MAPE_cand_pct | MAPE_bench_pct | n_MAPE | p_onesided | D_ci95_lo | D_ci95_hi | R2_ci95_lo | R2_ci95_hi | n_valid_draws | valid_draw_share | effective_blocks | loyo_all_negative | na_reason |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EVE | C_RL | tested | 26 | 26 | 7 | 0.2108 | 0.2181 | -0.007311 | 3.353 | 0.2748 | 0.2936 | 0.03109 | -0.06985 | 0.124 | 9.79 | 10.26 | 26 | 0.4072 | -0.07853 | 0.06047 | -0.9472 | 0.4938 | 1e+04 | 1 | 7 | False |  |
| EVE | C_SR | tested | 26 | 26 | 7 | 0.2108 | 0.3228 | -0.112 | 34.7 | 0.2748 | 0.3716 | 0.03109 | -0.1935 | 0.4532 | 9.79 | 14.8 | 26 | 0.007999 | -0.2022 | -0.03536 | 0.06706 | 0.6954 | 1e+04 | 1 | 7 | True |  |
| EVE | C_NC | tested | 26 | 26 | 7 | 0.2108 | 0.2116 | -0.0008546 | 0.4038 | 0.2748 | 0.2649 | 0.03109 | 0.01438 | -0.07618 | 9.79 | 10.15 | 26 | 0.4655 | -0.0371 | 0.0329 | -0.5231 | 0.2193 | 1e+04 | 1 | 7 | False |  |
| EVE | PRL | tested | 26 | 26 | 7 | 0.6616 | 0.6938 | -0.03227 | 4.651 | 0.8702 | 0.9065 | -0.04907 | -0.06577 | 0.07858 | 19.98 | 20.58 | 26 | 0.2021 | -0.104 | 0.04725 | -0.06922 | 0.2262 | 1e+04 | 1 | 7 | True |  |
| EVE | PSR | tested | 26 | 26 | 7 | 0.6616 | 0.8323 | -0.1708 | 20.52 | 0.8702 | 1.047 | -0.04907 | -0.1347 | 0.3086 | 19.98 | 23.56 | 26 | 0.1743 | -0.5145 | 0.1745 | -0.9222 | 0.7267 | 1e+04 | 1 | 7 | True |  |
| EVE | PBASE | NA_design_flaw |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | design_duplicate_of_PRL(benchmark identical on every cell) |
| h1 | C_RL | tested | 20 | 20 | 6 | 0.2013 | 0.2064 | -0.00511 | 2.475 | 0.2592 | 0.2717 | 0.07559 | -0.05465 | 0.09026 | 11.38 | 11.2 | 20 | 0.4541 | -0.08433 | 0.07212 | -1.156 | 0.5764 | 1e+04 | 1 | 5 | False |  |
| h1 | C_SR | tested | 20 | 20 | 6 | 0.2013 | 0.3008 | -0.09946 | 33.07 | 0.2592 | 0.3631 | 0.07559 | -0.2323 | 0.4905 | 11.38 | 15.28 | 20 | 0.07849 | -0.2431 | 0.008824 | -0.09762 | 0.7846 | 1e+04 | 1 | 5 | True |  |
| h1 | C_NC | tested | 20 | 20 | 6 | 0.2013 | 0.2054 | -0.004034 | 1.964 | 0.2592 | 0.2569 | 0.07559 | 0.0196 | -0.01795 | 11.38 | 11.36 | 20 | 0.4344 | -0.05738 | 0.04321 | -0.9014 | 0.3568 | 1e+04 | 1 | 5 | False |  |
| h1 | C_F | tested | 20 | 20 | 6 | 0.2013 | 0.1945 | 0.006874 | -3.535 | 0.2592 | 0.2573 | 0.07559 | -0.04266 | -0.01456 | 11.38 | 10.57 | 20 | 0.5766 | -0.07009 | 0.08653 | -1.566 | 0.5252 | 1e+04 | 1 | 5 | False |  |
| h1 | C_V10 | tested | 20 | 20 | 6 | 0.2013 | 0.2173 | -0.01598 | 7.352 | 0.2592 | 0.2612 | 0.07559 | 0.009377 | 0.01525 | 11.38 | 12.04 | 20 | 0.3876 | -0.1016 | 0.08069 | -1.69 | 0.5095 | 1e+04 | 1 | 5 | False |  |
| h1 | C_ENS | tested | 20 | 20 | 6 | 0.2013 | 0.2151 | -0.01377 | 6.403 | 0.2592 | 0.2628 | 0.07559 | 0.01835 | 0.02736 | 11.38 | 12.02 | 20 | 0.4098 | -0.1054 | 0.0867 | -1.914 | 0.5329 | 1e+04 | 1 | 5 | False |  |
| h1 | PF | tested | 20 | 20 | 6 | 0.6746 | 0.6822 | -0.007593 | 1.113 | 0.8181 | 0.8732 | -0.2766 | -0.3326 | 0.1224 | 18.99 | 18.64 | 20 | 0.41 | -0.07608 | 0.05353 | -0.09246 | 0.2215 | 1e+04 | 1 | 5 | False |  |
| h1 | PRL | tested | 20 | 20 | 6 | 0.6746 | 0.5732 | 0.1014 | -17.68 | 0.8181 | 0.7801 | -0.2766 | -0.0449 | -0.0998 | 18.99 | 16.74 | 20 | 0.8127 | -0.09197 | 0.3299 | -1.286 | 0.2995 | 1e+04 | 1 | 5 | False |  |
| h1 | PSR | tested | 20 | 20 | 6 | 0.6746 | 0.738 | -0.06343 | 8.595 | 0.8181 | 0.9822 | -0.2766 | -0.4 | 0.3063 | 18.99 | 19.93 | 20 | 0.2355 | -0.2574 | 0.09868 | -0.4736 | 0.5479 | 1e+04 | 1 | 5 | True |  |
| h4 | C_RL | tested | 20 | 20 | 6 | 0.238 | 0.3166 | -0.07862 | 24.83 | 0.3006 | 0.3704 | 0.06335 | -0.2515 | 0.3412 | 12.06 | 14.89 | 20 | 0.1304 | -0.225 | 0.03663 | -0.4323 | 0.7444 | 1e+04 | 1 | 5 | True |  |
| h4 | C_NC | tested | 20 | 20 | 6 | 0.238 | 0.2397 | -0.001701 | 0.7094 | 0.3006 | 0.2862 | 0.06335 | 0.002199 | -0.1029 | 12.06 | 12.13 | 20 | 0.4585 | -0.09763 | 0.07997 | -1.231 | 0.517 | 1e+04 | 1 | 5 | False |  |
| h4 | C_F | tested | 20 | 20 | 6 | 0.238 | 0.2833 | -0.04532 | 15.99 | 0.3006 | 0.3336 | 0.06335 | -0.2056 | 0.1878 | 12.06 | 13.55 | 20 | 0.221 | -0.1796 | 0.06269 | -0.7687 | 0.6797 | 1e+04 | 1 | 5 | True |  |
| h4 | C_V10 | tested | 20 | 20 | 6 | 0.238 | 0.1815 | 0.05654 | -31.15 | 0.3006 | 0.2231 | 0.06335 | -0.04101 | -0.816 | 12.06 | 9.04 | 20 | 0.8924 | -0.04432 | 0.1408 | -3.5 | 0.2756 | 1e+04 | 1 | 5 | False |  |
| h4 | C_ENS | tested | 20 | 20 | 6 | 0.238 | 0.194 | 0.04402 | -22.69 | 0.3006 | 0.2396 | 0.06335 | -0.02804 | -0.5737 | 12.06 | 9.82 | 20 | 0.8202 | -0.05897 | 0.1309 | -2.905 | 0.3595 | 1e+04 | 1 | 5 | False |  |
| h4 | PF | tested | 20 | 20 | 6 | 0.5741 | 0.6511 | -0.07695 | 11.82 | 0.6764 | 0.8552 | -0.2089 | -0.27 | 0.3746 | 15.98 | 17.52 | 20 | 0.1308 | -0.213 | 0.03569 | -0.04159 | 0.5311 | 1e+04 | 1 | 5 | True |  |
| h4 | PRL | tested | 20 | 20 | 6 | 0.5741 | 0.9 | -0.3259 | 36.21 | 0.6764 | 1.13 | -0.2089 | -0.1442 | 0.6419 | 15.98 | 24.85 | 20 | 0.009599 | -0.5968 | -0.08557 | 0.3879 | 0.8044 | 1e+04 | 1 | 5 | True |  |
| h4 | C_SR | NA_design_flaw |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | design_duplicate_of_C_RL(benchmark identical on every cell) |
| h4 | PSR | NA_design_flaw |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | design_duplicate_of_PRL(benchmark identical on every cell) |
| path | PF | tested | 180 | 28 | 8 | 0.7476 | 0.677 | 0.07058 | -10.42 | 0.9491 | 0.8651 | -0.1325 | -0.2666 | -0.2036 | 22.24 | 19.36 | 180 | 0.9536 | -0.01485 | 0.1519 | -0.6647 | 0.02925 | 1e+04 | 1 | 4 | False |  |
| path | PRL | tested | 180 | 28 | 8 | 0.7476 | 0.9709 | -0.2233 | 23 | 0.9491 | 1.241 | -0.1325 | 0.05745 | 0.4149 | 22.24 | 29.28 | 180 | 0.06709 | -0.4978 | 0.06646 | -0.1978 | 0.6144 | 1e+04 | 1 | 4 | True |  |
| path | PSR | tested | 180 | 28 | 8 | 0.7476 | 0.98 | -0.2324 | 23.71 | 0.9491 | 1.252 | -0.1325 | -0.1164 | 0.4251 | 22.24 | 28.4 | 180 | 0.1158 | -0.5825 | 0.1391 | -0.4509 | 0.6309 | 1e+04 | 1 | 4 | True |  |
| h1_secondary | C_RL | tested | 8 | 8 | 3 | 0.3009 | 0.2347 | 0.0662 | -28.2 | 0.3436 | 0.3254 | -0.1217 | -0.0615 | -0.1144 | 10.73 | 8.35 | 8 | 0.7628 | -0.1131 | 0.2455 | -5.634 | 0.5306 | 1e+04 | 1 | 2 | False |  |
| h1_secondary | C_SR | tested | 8 | 8 | 3 | 0.3009 | 0.3239 | -0.02293 | 7.079 | 0.3436 | 0.3512 | -0.1217 | -0.06688 | 0.04321 | 10.73 | 11.75 | 8 | 0.3591 | -0.1639 | 0.1181 | -1.047 | 0.491 | 1e+04 | 1 | 2 | False |  |
| h1_secondary | C_NC | tested | 8 | 8 | 3 | 0.3009 | 0.2211 | 0.07985 | -36.11 | 0.3436 | 0.2924 | -0.1217 | 0.02121 | -0.3809 | 10.73 | 7.95 | 8 | 0.8747 | -0.02226 | 0.1819 | -0.9571 | 0.1919 | 1e+04 | 1 | 2 | False |  |
| h4_secondary | C_RL | tested | 5 | 5 | 2 | 0.3779 | 0.3284 | 0.0495 | -15.07 | 0.4311 | 0.3666 | -0.3225 | 0.0828 | -0.3827 | 13.96 | 12.03 | 5 | 0.9598 | -0.02309 | 0.1221 | -0.92 | -0.04177 | 1e+04 | 1 | 2 | False |  |
| h4_secondary | C_NC | tested | 5 | 5 | 2 | 0.3779 | 0.467 | -0.08913 | 19.08 | 0.4311 | 0.5079 | -0.3225 | 0.413 | 0.2797 | 13.96 | 18.51 | 5 | 0.1623 | -0.2673 | 0.08909 | -0.6315 | 0.683 | 1e+04 | 1 | 2 | False |  |
| h4_secondary | C_SR | NA_design_flaw |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  | design_duplicate_of_C_RL(benchmark identical on every cell) |

### A5. NII/NIR/NIE guardrails, bridged candidates (deterioration vs same regulatory base, %)

| slot | contrast_code | deterioration_pct |
|---|---|---|
| EVE | NII_guard | 22.98 |
| EVE | NIR_guard | 0 |
| EVE | NIE_guard | 0 |
| h1 | NII_guard | 27.96 |
| h1 | NIR_guard | 0 |
| h1 | NIE_guard | 0 |
| h4 | NII_guard | 1.6 |
| h4 | NIR_guard | 0 |
| h4 | NIE_guard | 0 |
| path | NII_guard | 29.55 |
| path | NIR_guard | 0 |
| path | NIE_guard | 0 |

### A6. Path by lead, Q primary (`path_by_lead.csv`, USD bn MAE)

| h | n | MAE_PPNR_cand | MAE_PPNR_F | MAE_PPNR_RL | MAE_PPNR_SR | MAE_NII_cand | MAE_NII_F | MAE_NII_native_cand | MAE_NII_native_noclaim | MAE_NII_RL |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 20 | 0.6746 | 0.6822 | 0.5732 | 0.738 | 0.2488 | 0.1945 | 0.2013 | 0.2054 | 0.2064 |
| 2 | 20 | 0.6835 | 0.7399 | 0.6895 | 0.8062 | 0.274 | 0.2858 | 0.2504 | 0.2022 | 0.3016 |
| 3 | 20 | 0.648 | 0.7361 | 0.8416 | 0.8964 | 0.3182 | 0.2896 | 0.2921 | 0.2213 | 0.3171 |
| 4 | 20 | 0.5741 | 0.6511 | 0.9 | 0.9 | 0.2879 | 0.2833 | 0.238 | 0.2397 | 0.3166 |
| 5 | 20 | 0.5299 | 0.685 | 1.05 | 1.155 | 0.3099 | 0.3146 | 0.2986 | 0.2744 | 0.3546 |
| 6 | 20 | 0.5681 | 0.5767 | 1.23 | 1.211 | 0.4934 | 0.341 | 0.4972 | 0.2895 | 0.3888 |
| 7 | 20 | 0.8758 | 0.6219 | 1.295 | 1.331 | 0.585 | 0.3733 | 0.6494 | 0.3359 | 0.4387 |
| 8 | 20 | 1.154 | 0.7033 | 1.342 | 1.342 | 0.6195 | 0.3891 | 0.719 | 0.363 | 0.4526 |
| 9 | 20 | 1.17 | 0.8173 | 1.245 | 1.221 | 0.6985 | 0.4711 | 0.7705 | 0.3421 | 0.5376 |

### A7. Descriptive: matched F h1 reference on EVE dates (labelled Q, no selection weight)

| n | MAE_EVE_cand | MAE_F_h1_Q | MAE_EVE_RL | MAE_EVE_NC |
|---|---|---|---|---|
| 18 | 0.1936 | 0.2009 | 0.2107 | 0.2074 |


