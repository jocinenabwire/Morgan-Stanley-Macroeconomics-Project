# Decision — N1 (direct NNI forecast with F's driver set) vs frozen model F (2024 Q2 model, training test)

Date: 2026-11-27. Preregistration: `PREREGISTRATION.md` (SHA-256 `2569b79f349c2cda962dedf0a3abbe66eb42f6de92fd2bf4d9c34de87c68da1e`, written before any N1 result). Parent spec: `../SPEC_V2.md` (SHA-256 `9d7e9de3f7e91a925b75b46076f2fcc98c9e00a31179148a7fc38209c1fa8f0e`).
Run script: `scripts/run_nni_test.R` (uses `scripts/nni_n1_functions.R`). Output: `reproduction_checks.txt`, `scores_pooled.csv`, `scores_by_origin.csv`, `scores_by_lead.csv`, `leave_one_year_out.csv`, `regime_descriptive.csv`, `cells_N1_F_2017Q3_2024Q2.csv`, `rule_result.txt`.
Information convention: reporting-quarter pseudo-real-time replay (`CUTOFF_LOG.md`). A retrospective decision on a dependent training panel, not a real-time result.

## Verdict

**F is retained. N1 is not selected.** Model F = `GDP, credit and labor vintages` (Checkpoint 13).

Rule (PREREGISTRATION §5), applied mechanically on the same 180 paired cells:

| Criterion | F | N1 | Result |
|---|---|---|---|
| (a) pooled PPNR MAE, USD bn/qtr | 0.690385708 | 0.851206869 | **FAIL** (N1 higher by +0.160821) |
| (b) pooled PPNR MAPE, % | 19.1557144742 | 26.9730796868 | **FAIL** (N1 higher by +7.817365 pts) |
| (c) leave-one-target-year-out, MAE diff N1 − F, every omitted year negative | — | — | **FAIL** (positive in all 8 omitted years) |

Leave-one-target-year-out (no refit), MAE diff N1 − F: omit 2017 +0.15853; 2018 +0.16444; 2019 +0.11184; 2020 +0.20652; 2021 +0.28384; 2022 +0.09327; 2023 +0.09052; 2024 +0.18365. The smallest is still positive. Criterion (c) is reported for completeness; (a) and (b) already fail.

## Paired results (180 cells, 20 origins 2017 Q2 – 2022 Q1, leads 1–9)

| Metric (USD bn/qtr unless %) | F | N1 | N1 − F |
|---|---|---|---|
| PPNR MAE | 0.690386 | 0.851207 | +0.160821 |
| PPNR MAPE (%) | 19.1557 | 26.9731 | +7.8174 |
| PPNR bias | −0.25005 | +0.31457 | +0.56462 |
| NNI MAE (F: NIR_F − NIE_F, "F-implied") | 0.654157 | 0.849225 | +0.195068 |
| NNI bias | −0.01966 | +0.54496 | +0.56462 |
| NIE MAE / bias | 0.85525 / −0.60197 | 1.19191 / −1.16659 | +0.33666 / −0.56462 |
| NIR, II, IE, NII | identical (F's own paths) | identical | 0 |

The F-implied NNI MAE reproduces the earlier descriptive value (0.654; `research_drivers_20261126/hypothesis_tests/RESULTS.md`). N1 does not improve on it at the NNI level.

**Origin wins (N1 better than F):** PPNR MAE 5 of 20 origins; PPNR MAPE 5 of 20 (the same five origins: 2018 Q4, 2019 Q2, 2019 Q4, 2020 Q3, 2020 Q4).

**Lead splits (PPNR):**

| Leads | F MAE | N1 MAE | N1 − F MAE | F MAPE | N1 MAPE | N1 − F MAPE |
|---|---|---|---|---|---|---|
| 1–4 (80 cells) | 0.70231 | 0.66149 | −0.04082 | 19.53 | 20.82 | +1.29 |
| 5–9 (100 cells) | 0.68085 | 1.00298 | +0.32214 | 18.86 | 31.90 | +13.04 |
| 1–9 (180 cells) | 0.69039 | 0.85121 | +0.16082 | 19.16 | 26.97 | +7.82 |

Per lead, N1 − F PPNR MAE = −0.108, −0.085, −0.043, +0.073, +0.208, +0.405, +0.448, +0.397, +0.153 for leads 1 through 9. N1 is better only at leads 1–3.

## Descriptive only (no votes; cannot change the decision)

- **NNI bias by lead** (N1): +0.02, +0.14, +0.31, +0.44, +0.59, +0.70, +0.84, +0.90, +0.98. Over-forecasting grows with horizon. F-implied NNI bias is near zero at every lead. This is the main source of N1's PPNR loss. It is descriptive: N1's NNI equation is F's NIR machinery re-targeted without tuning.
- **Regime groups** (origin-observable labels, `regime_descriptive.csv`; cells, F and N1 PPNR MAE, origin wins by MAE):

| Axis | Level | Origins | F MAE | N1 MAE | N1 wins (MAE) |
|---|---|---|---|---|---|
| RATE_O | rising | 8 | 0.5578 | 0.7912 | 1 |
| RATE_O | little change | 6 | 0.6042 | 0.8988 | 1 |
| RATE_O | falling | 6 | 0.9533 | 0.8836 | 3 |
| EQ_O | bull | 14 | 0.6749 | 0.8935 | 3 |
| EQ_O | bear | 2 | 1.1018 | 1.1245 | 1 |
| EQ_O | neutral | 4 | 0.5387 | 0.5665 | 1 |
| BS_O | moderate | 16 | 0.6752 | 0.8349 | 4 |
| BS_O | fast expansion | 4 | 0.7513 | 0.9164 | 1 |

N1 has a lower PPNR MAE than F only in the falling-rate group (0.884 vs 0.953). Realised (hindsight) labels are not used.

- **Mean across 20 origins of |cumulative 9-quarter NNI error|:** F-implied **3.508 bn**, N1 **6.231 bn**.

## Checks (all passed; full output in `reproduction_checks.txt`)

- Spec and preregistration hashes recorded before any N1 computation.
- F reproduced: the 180 saved "As-of credit and labor" NIR and PPNR cells within 5.0e-14 bn (1e-8 required); the nine 2024 Q2 component forecasts from the "GDP, credit and labor vintages" freeze within 5.0e-14 bn; cumulative 9Q PPNR 30.2324526978 bn.
- The NIR call with income = NIR (the same function N1 uses) reproduces F's NIR bitwise at origins 34, 53 and 62 (R1c).
- N1 accounting identity: PPNR_N1 = NII_F + NNI_N1 (max diff 0), and = II_F − IE_F + NIR_F − NIE_N1 (max diff 1.8e-15).
- Training identity PPNR = II − IE + NIR − NIE on the 180 actual cells: max diff 2.2e-15 bn.
- All N1 and F outputs finite; actual PPNR nonzero (min |PPNR| 1.87 bn); 180 joined pairs.
- No stop condition in PREREGISTRATION §9 was triggered. No `stopifnot` in the NNI path failed (lag coefficient |β| < 0.95 held at every origin).

## Method notes

- N1 = F's NIR call (`forecast_nir_from_gdp`, same regressors, window, equity term fixed at 0, sub-equation averaging and level anchor) with the income argument replaced by NNI = NIR − NIE. Nothing else in F was changed. `origin_model.R` and `gdp_revenue_model.R` are not edited.
- The NIE-specific part of F (AR path, compensation bridge) is not used by N1. NIE_N1 = NIR_F − NNI_N1 by the fixed accounting identity.
- No other variants, no tuning. The rule was applied as written.

## Disclosures

1. **Realised test values were visible during setup.** While reading the protocol, I printed the first 4,000 characters of `final_test_protocol/FINAL_primary/report.md`. That report is the earlier sealed-period scoring and contains the realised 2024 Q3 – 2026 Q3 PPNR by quarter and the cumulative realised value (52.89 bn). I did not open `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv`, and I did not run any scoring on the 2024 Q3 – 2026 Q3 period before step 5. The decision is a mechanical application of the rule to training scores. N1's training gap is large (0.851 vs 0.690 MAE), so no test-period information could plausibly have changed the outcome. The disclosure is recorded here so the record is complete.
2. The earlier K-test folder (`../k_test/informational_score.md`) records that its setup printed the first two rows of the outcome file. That was not done in this test. Nothing in this folder reads the outcome file before step 5.

## Limitations

- Pseudo-real-time replay: first public availability of the Y-9C inputs is unverified (`CUTOFF_LOG.md`).
- Retrospective decision on a dependent panel: 20 overlapping origins, 28 target quarters, reused across development of F and of the earlier candidates.
- N1 is a direct re-targeting, not an optimised NNI model. Its failure does not show that no NNI-specific specification would do better. It shows that F's NIR driver set, applied unchanged to NNI, does not.
- Lead 1 status (partly elapsed or complete) is unresolved because the issue date is unverified.
