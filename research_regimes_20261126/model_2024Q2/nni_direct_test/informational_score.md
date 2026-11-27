# Informational — previously used period

**Informational — previously used period.** The 2024 Q3 – 2026 Q3 window was already used by the sealed final test (`final_test_protocol/`). Nothing below changes the training decision in `decision.md` (N1 not selected; F retained). No specification, threshold or selection was changed after seeing this.

## Procedure (SPEC_V2 Sol 5, decision.md)

1. Selected model: **F** (`GDP, credit and labor vintages`). Its frozen 2024 Q2 path is `frozen_F_2024Q2.csv` (identical to `../k_test/frozen_F_2024Q2.csv`). **F is not re-scored.** Per the spec, the existing result is cited.
2. Freeze before scoring: `frozen_N1_2024Q2.csv` (N1, descriptive section only) and `sha256.txt` (14 hashes, including `PREREGISTRATION.md` and `decision.md`). All 14 hashes were re-checked before the outcome file was read.
3. One read of `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv` (USD thousands, converted to USD bn as in `TEST_PROTOCOL.md` §1). Outcome file SHA-256 `83ecbe70d8616baca5a117dc4cddece769bcedd8f744e4814d969be7c1159be8`, which matches the value recorded in `final_test_protocol/FINAL_primary/results.json`. The accounting identity holds (max diff 2.7e-15 bn).
4. Metric definitions: `final_test_protocol/TEST_PROTOCOL.md` §5. Errors are forecast minus actual. APE = 100·|f/a − 1|. MAPE is the mean of nine APEs. MAE and bias are over nine quarters. NNI reports MAE and bias only. Repeat-last benchmarks are 2024 Q2 values carried forward, from the training file.

## A. Selected model F — cited, not re-scored

Source: `final_test_protocol/FINAL_primary/report.md` (SHA-256 `924a479d65d64a81fcd012b5f3f02dabbf861b45d508c9a459671bf32066b079`).

- **Verdict: NOT ACCEPTED.** Failed (a), (b) and (c). (d) and (e) passed.
- (a) PPNR MAPE over 9 quarters: model 40.328% vs repeat-last 27.233%.
- (b) Mean absolute PPNR error: model 2.5179 vs repeat-last 1.7241 USD bn/qtr.
- (c) Cumulative PPNR: model 30.2325 bn, realised 52.89 bn. The realised value lies outside the model's 80% range [22.13, 38.34] bn.
- Cumulative error −22.66 bn (−42.8% of actual).

As the protocol states, this is one nine-quarter window and makes no claim of general accuracy.

---

## B. Descriptive only — candidate N1 (NOT selected; cannot change the decision)

**Informational — previously used period. Descriptive; N1 was not selected and this section has no verdict.** Single scoring of the frozen path `frozen_N1_2024Q2.csv`. Source numbers: `informational_N1_2024Q3_2026Q3.csv` (per quarter) and `informational_inputs.txt`.

### B1. PPNR, USD bn per quarter

| Quarter | Actual | N1 forecast | N1 error | Repeat-last error | N1 smaller abs error? |
|---|---|---|---|---|---|
| 2024-09-30 | 4.318 | 4.266 | −0.052 | −0.165 | yes |
| 2024-12-31 | 5.019 | 4.057 | −0.962 | −0.866 | no |
| 2025-03-31 | 5.685 | 4.157 | −1.528 | −1.532 | yes (by 0.004) |
| 2025-06-30 | 4.839 | 4.038 | −0.801 | −0.686 | no |
| 2025-09-30 | 6.063 | 4.072 | −1.991 | −1.910 | no |
| 2025-12-31 | 5.788 | 4.011 | −1.777 | −1.635 | no |
| 2026-03-31 | 7.133 | 4.020 | −3.113 | −2.980 | no |
| 2026-06-30 | 7.425 | 3.978 | −3.447 | −3.272 | no |
| 2026-09-30 | 6.624 | 3.971 | −2.653 | −2.471 | no |

Errors are forecast minus actual (USD bn). Source: `informational_N1_2024Q3_2026Q3.csv`.

| Metric | N1 | Repeat-last | Note |
|---|---|---|---|
| PPNR MAPE (%) | 28.6045 | 27.2333 | N1 higher |
| PPNR MAE (bn/qtr) | 1.8137 | 1.7241 | N1 higher |
| PPNR bias (bn/qtr) | −1.8137 | −1.7241 | both under-forecast |
| Cumulative PPNR forecast (bn) | 36.5711 | 37.3770 | |
| Actual cumulative PPNR (bn) | 52.8940 | 52.8940 | |
| Cumulative error (bn, % of actual) | −16.3229 (−30.9%) | −15.5170 (−29.3%) | |
| Quarters where N1 |error| < repeat-last |error| | 2 of 9 | | |

### B2. Components (MAE / MAPE / bias)

| Series | N1 MAE (bn) | N1 MAPE (%) | N1 bias (bn) |
|---|---|---|---|
| NNI (NIR − NIE) | 1.6583 | n/a | −1.6583 |
| NII (II − IE) | 0.2983 | 8.17 | −0.1554 |
| NIR | 3.2734 | 21.11 | −3.2734 |
| NIE | 1.6152 | 12.54 | −1.6152 |
| II | 2.6786 | 16.38 | −2.6165 |
| IE | 2.4907 | 19.65 | −2.4612 |

Repeat-last NNI MAE is 1.5801 bn (bias −1.5801). N1's NNI error is smaller than F's NNI-implied error in the final-test report (F NNI MAE 2.363 bn). It is still larger than repeat-last NNI.

### B3. Cumulative contributions (N1)

- NII contribution to cumulative PPNR error: −1.3983 bn.
- NNI contribution: −14.9246 bn. The two sum to −16.3229 bn.

### B4. 80% cumulative range, N1

Calibrated from N1's own 20 training origins (same method as `research_training_20261122/followup/estimate_error_bands.R`). Half-width 10.2950 bn, so the range is **[26.28, 46.87] bn**. The realised cumulative 52.89 bn lies **outside** it.

Method check: applying the same calibration to F reproduces F's saved half-width (8.1026 bn, range [22.13, 38.34]). The method is consistent with the protocol's range.

### B5. Reading the descriptive numbers (no verdict)

- N1's cumulative PPNR error (−16.3 bn) is smaller in size than F's (−22.7 bn, from the report). The difference is in NNI: N1's NNI forecast is higher than F's implied NNI (N1 NNI error −1.66 bn vs F −2.36 bn over the same window). Its PPNR MAPE (28.6%) sits between F's 40.3% and repeat-last's 27.2%, but it is still above repeat-last.
- Over nine quarters the NNI path is the difference. NII is almost identical for F and N1.
- Repeat-last matches the report's values exactly (27.233% MAPE, 1.7241 MAE), which confirms the benchmark construction.
- One nine-quarter window cannot separate these candidates. This section does not change any decision.

## C. What this run does not claim

- It does not re-open or re-select anything in the final test. F's result stays the sealed-period result.
- It is not an acceptance test for N1. N1 was never selected, and the protocol has no acceptance route for a model that is not primary.
- The training decision (`decision.md`) is unchanged.
