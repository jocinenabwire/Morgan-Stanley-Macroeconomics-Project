# Step 5 — informational score (previously used period, 2024 Q3–2026 Q3)

**Label: Informational — previously used period.** Not a training result. It does not change the training decision in `decision.md` (F retained, D not selected). Written after the Step 5 freeze (`sha256.txt`). Hashes of this run: `sha256_informational.txt`.

Metric definitions: `final_test_protocol/TEST_PROTOCOL.md` §5 (errors = forecast − actual, USD bn; MAPE = mean of nine APEs; MAE = mean absolute error; bias = mean signed error; cumulative error = Σ forecast − Σ actual). Realized PPNR from `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv` (USD thousands converted to bn; identity PPNR = II − IE + NIR − NIE holds to 3.6e-15 bn).

## A. Selected model F — cited, not re-scored

F is the selected training model, so its informational result is taken from the existing primary final-test report: [`final_test_protocol/FINAL_primary/report.md`](/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/final_test_protocol/FINAL_primary/report.md). That report is the single official unsealing run (`UNSEAL_LOCK_primary.json`). Its verdict is **NOT ACCEPTED** (failed (a), (b), (c)). It is cited unedited.

| Quantity (from report.md) | F (cited) |
|---|---|
| PPNR MAPE over 9 quarters | 40.328 % (repeat-last 27.233 %) |
| PPNR mean absolute error | 2.518 bn/qtr (repeat-last 1.724) |
| Cumulative PPNR forecast / actual / error | 30.23 / 52.89 / −22.66 bn (−42.8 %) |
| Quarters with |error| below repeat-last | 0 of 9 |

## B. Descriptive section — D and CF (informational, not a verdict)

D and CF were frozen as the 2024 Q2 paths in `s5_2024Q2_paths_F_D_CF.csv` before this read. They are scored once here, using the same protocol metrics and the same realized PPNR. They have no acceptance verdict. The empirical 80 % range check (criterion (c)) is not computed for D or CF, since no range file was built for them.

| PPNR, 2024 Q3–2026 Q3 | D | CF | Repeat-last (benchmark) |
|---|---|---|---|
| MAE (bn/qtr) | 2.2339 | 2.6074 | 1.7241 |
| MAPE (%) | 35.249 | 41.794 | 27.233 |
| Bias (bn/qtr) | −2.2339 | −2.6074 | −1.7241 |
| Cumulative forecast (bn) | 32.789 | 29.428 | 37.377 |
| Realized cumulative (bn) | 52.894 | 52.894 | 52.894 |
| Cumulative error (bn) | −20.105 | −23.466 | −15.517 |
| Cumulative error (% of actual) | −38.0 % | −44.4 % | −29.3 % |
| Quarters with |error| below repeat-last | 1 of 9 | 0 of 9 | — |

Per-quarter detail (`s5b_informational_DCF_per_quarter.csv`, USD bn):

| Quarter | Actual | D forecast | D error | CF forecast | CF error |
|---|---|---|---|---|---|
| 2024 Q3 | 4.318 | 4.182 | −0.136 | 3.808 | −0.510 |
| 2024 Q4 | 5.019 | 4.009 | −1.010 | 3.635 | −1.384 |
| 2025 Q1 | 5.685 | 3.916 | −1.769 | 3.542 | −2.143 |
| 2025 Q2 | 4.839 | 3.779 | −1.060 | 3.405 | −1.434 |
| 2025 Q3 | 6.063 | 3.650 | −2.413 | 3.276 | −2.787 |
| 2025 Q4 | 5.788 | 3.528 | −2.260 | 3.154 | −2.634 |
| 2026 Q1 | 7.133 | 3.377 | −3.756 | 3.004 | −4.129 |
| 2026 Q2 | 7.425 | 3.244 | −4.181 | 2.871 | −4.554 |
| 2026 Q3 | 6.624 | 3.105 | −3.519 | 2.731 | −3.893 |

**Reading.** On this window D is better than CF on every summary (MAE, MAPE, cumulative error). Both forecasts are below actual in every quarter. The gap to realized PPNR is large for D and CF, and for F in the cited report, and the absolute percentage error broadly widens over the horizon. The C888 and REST mechanisms were not tested here. The result is descriptive, comes from a single nine-quarter realization, and cannot change the training decision.

## C. Status and limits

- This run is the single informational score allowed by the spec for the descriptive pair. F was not re-scored. `score_final_test.py` (the official unseal script) was **not** run, so the primary unseal lock is untouched.
- The protocol's re-selection and re-tuning prohibitions (TEST_PROTOCOL §9) apply. Nothing here feeds back into the specification or the decision.
- Errata written after the freeze: `errata_after_freeze.md`.
