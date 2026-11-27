# H-IB audit: investment-banking activity and peer fees (training run)

Status: training outputs only, 2026-11-27. Test period (2024 Q3+) not read, not scored, not frozen. No multiplicity decision taken (coordinator). Code: `code/hib_run.py`, `code/load_inputs.py`. Reproduce with `python3 code/hib_run.py` then `python3 code/make_manifest.py`. Bootstrap seed 20261127, 10,000 draws.

## 1. Model that ran
- **Target.** SEC IS investment-banking revenue (`IS_IB_revenue` in `ms_sec_training.csv`; the brief's `is_investment_banking_revenue_value`), USD bn per quarter, 42 quarters 2014 Q1–2024 Q2. Values are 10-Q and derived-Q4 (10-K less Q1–Q3). The public-by bound is the filing date. D00 gives no audited earnings-release line, so none is substituted.
- **Claim.** Equal-weight mean of log(IB_b,u / IB_b,u−4) over the banks in {GS, JPM, BAC, C} with at least two admitted, strictly positive, same-scope pairs in the quarter. Values come from the D01 release panel with SEC acceptance timestamps.
- **Scope.** Subline-only. D00 bridge verdict is `unbridged`, so no NIR/PPNR revision is produced and the path slot is unscorable.
- **Explanatory.** ΔIS_t on intercept, Q2/Q3/Q4, ΔIS_{t−1}, and the claim (single regressor). Lag-4 Bartlett HAC on calendar quarters.
- **Predictive.** Direct ridge on (IS_t − B), B = RL. Unpenalised intercept and season dummies. λ = 1 on standardised slopes of the last IS change and the claim. Latest 24 matured issue rows (minimum 16), with features rebuilt at each historical cutoff. Benchmarks RL, SR (latest public same quarter-of-year), no-claim.
- **Mechanism checks.** IPO proceeds, corporate bond issuance and completed M&A are registered as `data_unavailable` (p = NA), per the lead decision. The three SEC sublines they would pair with are complete (42 quarters each), but no market-side series exists.

## 2. Inputs, gates and firewall
| Input | Used for | Kept | Rejected after 2024 Q2 |
|---|---|---|---|
| D00 `ms_sec_training.csv` | IS target; IS public-by | 588 | 0 |
| D00 `ms_clock.csv` | MS results dates; EVE cutoffs (2014 Q1–2024 Q2) | 62 | 0 |
| D01 `peer_capital_markets_training.csv` | Peer IB values and acceptance times | 336 | 0 |
| D01 `exclusion_register.csv` | Exact exclusions (ib rows: 31 cells, all blank in the panel) | 49 | 0 |
| D01 `definition_breaks.csv` | S1/S2 sensitivities | 10 | 0 |
| D01 `availability.csv` | Comparison only (not used for estimation) | 672 | 0 |
| D02 `macro_activity_training.csv` | IPO/bond/M&A non-blank counts: 0, 0, 0 | 66 | 0 |

- Every mixed-period file was read line by line. The leading period key is tested on the raw line before the record is split, parsed or stored (`load_inputs.gated`). No file was imported and then filtered.
- F files were not opened; `s2_reproduce_F.R` was not run. F has no IS component, so no F comparator applies.
- D00 `ms_clock_lines.csv`, `ms_y9c_training.csv`, `nii_controls_train.csv` and the D02 fee, balance, market and Cboe files were not read.
- Pattern files read for consistency only: H-TRD `code/htrd_run.py`, `load_inputs.py`, `training_decision.md`, `gates_local.csv`, `raw_p.csv`. All of them contain training-period content only.

## 3. Clocks and information sets
- **Q clock.** Origin o; cutoff 23:59:59 NY on the quarter-end of o. SEC IS value public if its filing date ≤ that date. Peer release public if its SEC acceptance ≤ cutoff. Factor uses the latest u ≤ o with ≥2 eligible banks and one source quarter for all banks. In practice u = o−1. Last change = IS_{o−1} − IS_{o−2}. Label for training issue at origin op is used only if its filing date ≤ quarter-end of o.
- **EVE clock.** Cutoff = `eve_cutoff_ny` in D00 `ms_clock.csv` (23:59:59 NY the day before the MS results date). Peer values for the target quarter only (no step-back), with acceptance ≤ cutoff for both numerator and prior-year operand. Prior IS quarter is public by the cutoff in every case (margin 48–77 days). Label `assumption_based_eve` per lead. No Y-9C enters H-IB, so the Y-9C deadline assumption does not bear on these cells. The strict public-by test passes for every SEC and peer input.
- **Recomputed D01 availability.** I recomputed every peer IB eligibility flag from the panel with the same cutoffs. Result: 336 of 336 agree (EVE 117/168 eligible, Q 164/168 eligible). All 336 amounts match the panel. D01 `availability.csv` carries a stale source quarter in 30 Q rows (for example BAC 2024Q2 uses a 2019Q4 release, flagged eligible). H-IB never uses a carried-forward value.

## 4. Peer panel: admission and sensitivities
- Primary admitted IB values: 137 of 168 (GS 42, JPM 42, BAC 12, C 41). All are strictly positive. Exclusion-register cells are all blank in the panel, so the register removed no value.
- Panel status: 15 admitted values are spot-checked (12 exact, 3 rounded). 122 are `candidate_unverified` (113 exact, 9 rounded). The panel is used as delivered, per the lead decision. The unverified share is a material limitation (section 9).
- Definition-break cells (`definition_breaks.csv`, ib): GS 2022Q4, JPM 2014Q1, BAC 2014Q1, C 2020Q3, C 2022Q3, C 2023Q4.
- S1 removes the six break cells (and any YoY pair touching them). S2 removes all flagged bank series (GS, BAC, C), leaving JPM only, so no factor exists. S3 removes the 12 rounded BAC values. Sensitivities are descriptive only.

## 5. Explanatory results (registry: claim p)
| Scenario | n | Adj R² no-claim | Adj R² augmented | ΔAdj R² | Claim coef (USD bn per unit log growth) | 95% HAC CI | Wald χ²(1) | p (two-sided) |
|---|---|---|---|---|---|---|---|---|
| **Primary** | 38 | −0.012 | 0.246 | +0.258 | **+0.603** | [0.078, 1.128] | 5.48 | **0.0192** |
| S1 (break cells out) | 37 | −0.029 | 0.222 | +0.251 | +0.566 | [0.027, 1.106] | 4.58 | 0.0324 |
| S3 (BAC rounded out) | 38 | −0.012 | 0.244 | +0.257 | +0.599 | [0.078, 1.120] | 5.49 | 0.0191 |
| S2 (flagged banks out) | 0 | — | — | — | — | — | — | unavailable (one bank) |

- Sign: positive, as registered. Interval excludes zero.
- Other coefficients (primary): Q2 +0.168 [−0.084, 0.420], Q3 +0.094 [−0.199, 0.387], Q4 +0.198 [−0.003, 0.399], ΔIS_{t−1} −0.333 [−0.727, 0.062] (USD bn per quarter).
- A 10 pp higher peer YoY IB growth goes with about +0.06 USD bn in the quarterly change in SEC IB revenue, conditional on the controls. This is an association, not an attribution.
- **Leave-one-calendar-year-out (descriptive).** Claim coefficient stays positive in all ten drops (2015–2024). Its p ranges from 0.00002 (drop 2022) to 0.065 (drop 2020, coefficient 0.388). Dropping 2020 weakens the result most, so part of the association depends on the 2020–21 IB surge.
- **Stability.** Not estimable: 2015Q1–2016Q4 has n = 8 (minimum 12). Registered p = 1. The 2017Q1–2024Q2 era has n = 30 and was not tested alone, because the brief requires both eras to meet the minimums for the pooled test. The stability question is therefore unresolved.

## 6. Predictive results
### 6.1 Coverage and fallbacks
| Grid | Scheduled | Fitted | Fallback reasons | Feature-eligible |
|---|---|---|---|---|
| EVE (targets 2018 Q1–2024 Q2) | 26 | 17 | 5 × insufficient rows (<16); 4 × no peer factor (2021 Q3, 2022 Q1–Q3) | 17 |
| Q primary, h1 | 20 | 11 | rows short for early origins | 11 |
| Q primary, h4 | 20 | 8 | rows short for early origins | 8 |
| Q primary, h1–h9 (all) | 180 | 63 | 117 × insufficient rows (<16) | 63 |
| Q secondary h1 / h4 | 8 / 5 | 8 / 5 | — | 8 / 5 (zero promotion weight) |

- The IS series starts in 2014 Q1, and the factor needs a prior-year pair. Early issue rows are therefore few. EVE fits begin at target 2019 Q2 (16 rows); Q h1 fits begin around origin 2019 Q3. This is a data limit, not a method choice. Fallback cells use B for both fits, as the brief requires.
- Path: 20 complete nine-lead origins, but only 3 with all nine leads fitted. The path is unscorable (unbridged).
- Observed feature share: claim operational (fit) share is 65% (EVE), 55% (h1), 40% (h4). All below the 75% Gate 1 threshold.

### 6.2 Scores (primary, full grid with fallback; equal weight per calendar target)
| Slot | Contrast | n | MAE cand | MAE bench | Gain % | OOS R² | D 95% CI | R² 95% CI | p (one-sided) | LOYO all neg | Valid draws |
|---|---|---|---|---|---|---|---|---|---|---|---|
| EVE | vs RL | 26 | 0.303 | 0.290 | −4.5 | −0.055 | [−0.080, 0.117] | [−1.23, 0.44] | 0.6090 | no | 100% |
| EVE | vs SR | 26 | 0.303 | 0.482 | +37.2 | +0.687 | [−0.366, −0.015] | [0.29, 0.79] | 0.0296 | yes | 100% |
| EVE | vs no-claim | 26 | 0.303 | 0.297 | −1.9 | −0.049 | [−0.071, 0.098] | [−0.96, 0.39] | 0.5678 | no | 100% |
| h1 | vs RL | 20 | 0.396 | 0.370 | −7.1 | −0.286 | [−0.020, 0.096] | [−0.56, 0.17] | 0.7902 | no | 100% |
| h1 | vs SR | 20 | 0.396 | 0.429 | +7.7 | +0.067 | [−0.226, 0.112] | [−0.86, 0.68] | 0.3349 | no | 100% |
| h1 | vs no-claim | 20 | 0.396 | 0.379 | −4.5 | −0.172 | [−0.013, 0.062] | [−0.27, 0.06] | 0.7934 | no | 100% |
| h4 | vs RL | 20 | 0.704 | 0.657 | −7.1 | −0.216 | [−0.006, 0.114] | [−0.39, 0.02] | 0.9191 | no | 100% |
| h4 | vs SR | 20 | 0.704 | 0.626 | −12.4 | −0.423 | [−0.067, 0.289] | [−1.36, 0.14] | 0.7965 | no | 100% |
| h4 | vs no-claim | 20 | 0.704 | 0.712 | +1.2 | +0.042 | [−0.056, 0.027] | [−0.09, 0.16] | 0.3270 | no | 100% |

- Each slot's p is the max over its contrasts. EVE 0.6090 (RL), h1 0.7934 (no-claim), h4 0.9191 (RL).
- SR at h4 is IS_{o−4}, not RL (IS_o is not yet public), so it is a distinct benchmark. RL = SR occurs only at h3 and h7 (40 cells, SR = IS_{o−1}); those cells feed only the unscorable path. In the scored slots (EVE, h1, h4, secondary h1/h4), RL = SR in 0 of 79 cells.
- Secondary grids (h1 2022Q2–2024Q1; h4 2022Q2–2023Q2) carry zero promotion weight. They show large candidate errors. The h4 secondary no-claim fit predicts a rebound after the 2022 drop because its own slope on the last change is negative (−0.24 raw). That is a real property of the specification. It is not a code error (see section 9).

### 6.3 Gates (primary)
- **Gate 1** (coverage, targets, years, claim operational share ≥75%): fails in all three utility slots on the claim share (65%, 55%, 40%).
- **Gate 2** (≥5% gain vs RL, SR and NC, positive OOS R², LOYO, NC on feature-eligible rows): fails. EVE fails RL and NC; SR passes. h1 fails RL, NC and passes SR on gain only (LOYO not all negative). h4 fails RL, SR and NC.
- **Path:** unscorable; p = 1.
- **Zero promotions.** No winner. Nothing is frozen beyond the training decision and the manifest.

## 7. Mechanism checks (registered as data_unavailable)
- **IB-IPO** (equity underwriting vs Δlog1p IPO proceeds): no IPO proceeds series built (D02: 0 quarters). The SEC equity-underwriting line is complete (42 quarters). p = NA.
- **IB-BOND** (fixed-income underwriting vs Δlog1p corporate bond issuance): no SIFMA series (D02: 0 quarters). The SEC fixed-income line is complete (42 quarters). p = NA.
- **IB-MA** (advisory vs Δlog1p completed M&A): no completed-M&A series (D02: 0 quarters). The SEC advisory line is complete (42 quarters). p = NA.
- No IPO-count, net equity balance, or announced-M&A substitute was used. Coverage: none of the three mechanisms can be tested here.
- The peer factor co-moves with SEC IB revenue. That is platform co-movement, not validation of IPO, issuance or M&A explanations.

## 8. Usefulness against USEFULNESS_CRITERIA
- **Earnings-eve nowcasting.** Not useful as a nowcast. The peer factor does not reduce EVE error versus RL or the no-claim model (−4.5% and −1.9%). The only gain is versus SR, the weakest naive comparator (+37%, p 0.030), and it is not enough to pass the gate.
- **Quarter-ahead or longer.** Not useful. h1 and h4 do not beat RL or the no-claim fit. Path is unscorable.
- **Explanation.** Provisional association. The sign is positive and the interval excludes zero on the primary sample (p 0.019). The sign holds in all ten leave-one-year-out drops and in both S1 and S3. However, it weakens without 2020 (p 0.065), the era stability is untestable, and no mechanism can be checked. This fits "inconclusive" under the criteria: short series, unstable era evidence, and unverified peer values. It is conditional co-movement, not causal attribution.

## 9. Deviations and limitations
1. **Mechanism p.** The lead decision (p = NA) differs from the brief's execution contract (p = 1 for unavailable slots). Flagged for the coordinator (training_decision.md decision 1).
2. **Stability p = 1** under the brief's rule for insufficient support. This is not a computed p-value.
3. **Path p = 1** because the slot is unscorable (unbridged subline), per PROGRAM inapplicability.
4. **Target.** No audited earnings-release line exists in D00, so the 10-Q/derived-Q4 series is used with filing-date bounds. These are later than release dates, so they are conservative for both clocks. Q4 derived values inherit any restatement in the Q1–Q3 10-Qs; D00 marks restatement UNKNOWN on every row.
5. **Unverified peer values.** 122 of 137 admitted IB values are unverified candidates. The primary run uses them as delivered. Any strengthening of the explanatory claim would need source checks on those rows first.
6. **Sample length.** Factor history starts 2015 Q2 for training issue rows. Most early Q cells fall back to B. Reported as data-limited.
7. **Spurious BLAS flags.** Explained in section 2 of training_decision.md. Errors were suppressed only around the bootstrap products. The check in `run_summary.json` confirms equality with explicit sums (max abs difference 0.0).
8. **Source-name mismatch.** The brief names the target `is_investment_banking_revenue_value`. D00 uses `IS_IB_revenue`. Same scope (IS segment investment banking, not C888). The scope column confirms this.
9. **Unexpected specification behaviour.** The no-claim ridge slope on the last IS change is negative for several origins (mean reversion). In the h4 secondary grid this produces an upward correction after the 2022 fall. Recorded as a property of the registered specification.
10. **D01 availability.** The stale carry-forward rows (30 Q rows) are a D01 issue. They do not enter H-IB.
11. **Regressor timing.** The explanatory design relates a quarterly change in IS to a YoY peer growth rate. The brief specifies this pairing, so it is reported as specified.

## 10. Firewall log
- Gate result: 0 records rejected in every input. No row after 2024 Q2 was parsed or stored.
- No outcome after 2024 Q2 was read or scored. Path and EVE targets stop at 2024 Q2. Secondary h1 and h4 targets stop at 2024 Q2.
- No winner, so no 2024 Q2 origin forecasts were produced or hashed for freezing.
- **Inherited disclosure (not an H-IB incident).** `data/drivers/coverage_report.md` records that the D02 build printed one 2024 Q4 fee row during a diagnostic, and that visual SEC sheets showing 2025 entries were printed in the first six rows. None of those values entered any H-IB input. I read the report text (not the data rows). The coordinator should record that disclosure before any historical-test release.
- Not an incident: I read `macro_activity_training.csv` and `availability.csv` in full to count non-blank values and compare eligibility. Both were gated first (0 rejections).

## 11. Freeze and custody
- Training decision SHA-256 in `training_decision.sha256`. Manifest with input, code and output SHA-256 values in `manifest.csv`.
- No winner, so no model estimates are frozen. The coordinator should unlock nothing for H-IB.

## 12. Files
- `explanatory.csv`, `explanatory_coefficients.csv`, `explanatory_stability.csv`, `explanatory_rows.csv`, `explanatory_loyo_descriptive.csv`.
- `fit.csv`, `forecasts.csv` (primary), `forecasts_sensitivity_S1.csv`, `forecasts_sensitivity_S2.csv`, `forecasts_sensitivity_S3.csv`, `fallback_cells.csv`, `grid_counts.csv`, `path_coverage_unscorable.csv`.
- `scores.csv` (all scenarios, all contrasts), `gates_local.csv`, `raw_p.csv`.
- `factor_by_quarter.csv`, `peer_admission_log.csv`, `clock_recompute_vs_D01_availability.csv`.
- `run_summary.json`, `manifest.csv`, `training_decision.md`, `training_decision.sha256`, `audit.md`.
- `code/`: `load_inputs.py`, `hib_run.py`, `scan_inputs.py`, `make_manifest.py`, `run_stdout.txt`, `run_stderr.txt` (empty).
