# DRY RUN on training data only (window 2022-03-31..2024-03-31) -- not the final test

Origin 2021-12-31 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `2a0f47157250f4191665b0ee8d1b3402f23110185408c410add8a4e45d00bfc9`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 16.700% vs repeat-last 48.271% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.5654 vs repeat-last 1.4156 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 2a0f47157250f4191665b0ee8d1b3402f23110185408c410add8a4e45d00bfc9 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2022-03-31 | 4.709 | 4.188 | -0.521 | 0.182 | 0.008 | -0.530 |
| 2022-06-30 | 3.533 | 3.944 | 0.411 | 1.358 | -0.315 | 0.726 |
| 2022-09-30 | 3.419 | 3.498 | 0.079 | 1.472 | -0.441 | 0.521 |
| 2022-12-31 | 2.907 | 3.444 | 0.537 | 1.984 | -0.178 | 0.715 |
| 2023-03-31 | 4.025 | 3.286 | -0.739 | 0.866 | -0.249 | -0.490 |
| 2023-06-30 | 2.948 | 3.124 | 0.176 | 1.943 | -0.140 | 0.317 |
| 2023-09-30 | 3.293 | 3.037 | -0.256 | 1.598 | -0.106 | -0.151 |
| 2023-12-31 | 2.107 | 2.930 | 0.823 | 2.784 | 0.239 | 0.584 |
| 2024-03-31 | 4.338 | 2.793 | -1.545 | 0.553 | 0.056 | -1.601 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.565 | 1.416 | -0.115 | 1.416 | 16.70 | 48.27 |
| NII | 0.192 | 0.229 | -0.125 | -0.203 | 7.14 | 8.43 |
| NNI | 0.626 | 1.618 | 0.010 | 1.618 | n/a | n/a |
| NIR | 0.726 | 1.231 | -0.135 | 1.050 | 6.39 | 11.67 |
| NIE | 0.333 | 0.583 | -0.145 | -0.569 | 3.23 | 5.55 |
| II | 6.446 | 7.153 | -6.446 | -7.153 | 56.90 | 62.43 |
| IE | 6.321 | 6.951 | -6.321 | -6.951 | 80.63 | 85.84 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 30.25 | Actual 31.28 | Error -1.03 (-3.3% of actual) | Repeat-last error 12.74

Signed contribution to cumulative PPNR error (forecast minus actual): NII -1.12, NIR_minus_NIE 0.09, NIR -1.22, minus_NIE 1.31, II -58.01, minus_IE 56.89, check_sum_NII_plus_NNI -1.03, repeat_last_NII -1.82, repeat_last_NIR_minus_NIE 14.57

Quarters where model |error| < repeat-last |error|: 7 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
