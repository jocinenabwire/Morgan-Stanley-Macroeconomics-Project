# Decision — specification D (fee bridge), training comparison through 2024 Q2

Date: 2026-11-27. Governing spec: `SPEC_D_FINAL.md` (hashes in `sha256_spec.txt`). Written before any Step 5 action and before any informational score.
Scripts: `scripts/s1_cutoff_log.R`, `scripts/s2_reproduce_F.R`, `scripts/s3_build_D_CF.R`, `scripts/s4_score_decision.R`. Console outputs: `s1_cutoff_log_console.txt`, `s2_reproduction_checks.txt`, `s3_build_console.txt`, `s4_score_console.txt`.

## Decision

**F is retained. D is not selected.** The SPEC_D_FINAL §11 rule, applied mechanically by `s4_score_decision.R`, fails on all four conditions.

| # | Condition (§11) | Result | Value | Verdict |
|---|---|---|---|---|
| 1 | Pooled PPNR MAE_D < 0.690385708155218 bn | 0.832637078 bn | — | FAIL |
| 2 | Pooled PPNR MAPE_D < 19.1557144742054 % | 23.467427 % | — | FAIL |
| 3 | MAE_D − MAE_F strictly negative with each target year 2017–2024 omitted in turn (no refit) | diff is +0.095 to +0.175 bn in all 8 omissions | — | FAIL |
| 4 | MAE_D < MAE_CF and MAPE_D < MAPE_CF | 0.832637 vs 0.822237; 23.467 % vs 22.620 % | — | FAIL |

Selected for the Step 5 freeze: **F** (Checkpoint 13, cost weight 0.25), the frozen operational reference.

## Reproduction gate (Step 2): passed

- Copy of `precompute` changes only the return statement (lines 83–85 of the frozen file); its Forecast is identical to the original at origins 34, 53 and 62.
- R1c: NIR call with `income = NIR` is bitwise equal to F's NIR at origins 34, 53, 62.
- R2: 180 of 180 saved "As-of credit and labor" cells matched. Max |NIR diff| 5.0e-14 bn; max |PPNR diff| 5.3e-15 bn.
- R3: nine 2024 Q2 components vs the "GDP, credit and labor vintages" freeze. Max |diff| ≤ 5.0e-14 bn.
- Pooled F reproduced: PPNR MAE 0.690385708155217 bn; MAPE 19.1557144742053 %. Stated references 0.690385708155218 and 19.1557144742054 agree to 1e-15.

## Pooled scores (180 cells, 20 origins, leads 1–9)

| Model | PPNR MAE (bn) | PPNR MAPE (%) | PPNR bias (bn) |
|---|---|---|---|
| F | 0.690386 | 19.1557 | −0.250048 |
| D | 0.832637 | 23.4674 | −0.261403 |
| CF | 0.822237 | 22.6203 | −0.350729 |
| D − F | +0.142251 | +4.3117 | −0.011355 |
| CF − F | +0.131851 | +3.4646 | −0.100681 |
| D − CF | +0.010400 | +0.8472 | +0.089326 |

## Descriptive items (cannot change the decision)

**CF vs F.** CF is worse than F pooled (MAE +0.132 bn; MAPE +3.46 pp). CF has lower PPNR MAE than F at 5 of 20 origins and lower MAPE at 6 of 20. D has lower PPNR MAE than F at 3 of 20 origins (2019 Q1, 2019 Q2, 2021 Q2) and lower MAPE at 2 of 20.

**D − CF on primary origins** (15 origins, 135 cells): PPNR MAE +0.01387 bn (D worse); PPNR MAPE +1.13 pp. C888 MAE: D minus CF = −0.0767 bn (D closer to actual C888 on these origins).

**Fallback origins** (2020 Q4, 2021 Q1–Q4; 45 cells), reported separately: D and CF are identical. PPNR and C888 differences are exactly 0. Against F, the fallback subset has F MAE 0.7141 bn and D = CF MAE 0.8527 bn.

**Leads.**

| Leads | Cells | F MAE | D MAE | CF MAE | D − F | D − CF |
|---|---|---|---|---|---|---|
| 1–4 | 80 | 0.7023 | 0.8221 | 0.8048 | +0.1198 | +0.0173 |
| 5–9 | 100 | 0.6809 | 0.8410 | 0.8362 | +0.1602 | +0.0049 |

Single-lead MAE (D − CF) ranges from −0.0111 (lead 9) to +0.0480 (lead 1). See `s4_by_lead.csv`.

**Regimes** (origin-observable RATE_O and EQ_O, as in `REGIMES.md` §1a–b and `k_test/run_k_test.R` §4). Overlapping windows over 20 origins. Descriptive only.

| Axis | Level | Origins | F MAE | D MAE | CF MAE | Origins where D < F | Origins where CF < F |
|---|---|---|---|---|---|---|---|
| RATE_O | rising | 8 | 0.5578 | 0.6088 | 0.5631 | 1 | 2 |
| RATE_O | little change | 6 | 0.6042 | 0.7171 | 0.6884 | 2 | 2 |
| RATE_O | falling | 6 | 0.9533 | 1.2466 | 1.3016 | 0 | 1 |
| EQ_O | bull | 14 | 0.6749 | 0.8555 | 0.8509 | 1 | 2 |
| EQ_O | bear | 2 | 1.1018 | 1.1725 | 1.0962 | 0 | 1 |
| EQ_O | neutral | 4 | 0.5387 | 0.5828 | 0.5848 | 2 | 2 |

**Components** (MAE / bias, bn; `s4_components.csv`).

| Component | F | D | CF |
|---|---|---|---|
| NIR | 1.1785 / −0.6216 | 1.3407 / −0.6344 | 1.3504 / −0.7350 |
| NIE | 0.8553 / −0.6020 | 0.8693 / −0.6034 | 0.8732 / −0.6147 |
| C888 | — | 0.9872 / −0.5017 | 1.0447 / −0.6024 |
| REST (same forecast for D and CF) | — | 0.8639 / −0.1327 | 0.8639 / −0.1327 |
| II | 2.3098 / −0.9819 | — | — |
| IE | 2.3697 / −0.7515 | — | — |
| NII | 0.3269 / −0.2304 | — | — |

The C888 level improves for D against its actuals (MAE 0.987 vs 1.045 bn for CF). That gain does not carry through to NIR or PPNR: NIR MAE is higher for D than for F.

**Cumulative 9-quarter error** (mean over 20 origins of the absolute sum, bn). C888: D 8.228, CF 8.855. NIE: F 6.963, D 7.070, CF 7.116.

## Notes on the rule and deviations

- **Step 0 placement.** The review's replacement blocks were inserted once, at the first named location in document order. Other named locations for the same finding were removed. This is the literal reading of "replace X, Y and Z with the following". The mapping appears in the appendix of `SPEC_D_FINAL.md`.
- **Branch assignment.** 15 origins are primary, and 5 are fallback (2020 Q4, 2021 Q1–Q4). This matches the review's expected split. The SEC admissibility check (filing date ≤ T_SEC(o)) passed for all 20 origins, so the fallback comes only from the acquisition rule.
- **Y-9C vintages.** Public availability of the Y-9C inputs is unverified, as stated in the spec. No issue-date claim is made.
- **Firewall.** The training scripts read the fee-bridge CSV and the Y-9C source with a bounded streaming reader that stops on the 2024-06-30 record (42 and 62 records). F's frozen loaders (origin_model.R, alfred_control_inputs.R) are unchanged and were run as they are. They read some macro files in full, or to a fixed row count, and may contain rows after 2024 Q2. The training indices are asserted in code, and no outcome after 2024 Q2 is read in Steps 1–4.
- **Not in scope for this decision.** The informational scoring in Step 5 (below) is separate and does not change this decision.

## Step 5 status

F is selected, so the informational score for the selected path is cited from `final_test_protocol/FINAL_primary/report.md`. D and CF are scored once as a separate descriptive section, labelled "Informational — previously used period". See `informational_section.md` (written after the freeze).
