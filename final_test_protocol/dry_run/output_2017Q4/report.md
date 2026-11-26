# DRY RUN on training data only (window 2018-03-31..2020-03-31) -- not the final test

Origin 2017-12-31 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `497a6c8b8ea94d8161b3ab5f7d5525fbc3f023bcce2b8f3bbba3bcda3c272517`

## Verdict: DRY RUN (mechanics only): NOT ACCEPTED (failed: (a))

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | FAIL | model 17.083% vs repeat-last 16.191% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.4449 vs repeat-last 0.4504 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 497a6c8b8ea94d8161b3ab5f7d5525fbc3f023bcce2b8f3bbba3bcda3c272517 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2018-03-31 | 3.439 | 2.494 | -0.945 | -0.996 | -0.092 | -0.853 |
| 2018-06-30 | 3.049 | 2.503 | -0.546 | -0.606 | -0.354 | -0.191 |
| 2018-09-30 | 2.848 | 2.608 | -0.240 | -0.405 | -0.379 | 0.139 |
| 2018-12-31 | 1.869 | 2.696 | 0.827 | 0.574 | 0.130 | 0.696 |
| 2019-03-31 | 2.971 | 2.784 | -0.187 | -0.528 | 0.145 | -0.332 |
| 2019-06-30 | 2.858 | 2.868 | 0.010 | -0.415 | -0.519 | 0.529 |
| 2019-09-30 | 2.718 | 2.950 | 0.232 | -0.275 | -0.089 | 0.321 |
| 2019-12-31 | 2.686 | 3.031 | 0.345 | -0.243 | -0.297 | 0.642 |
| 2020-03-31 | 2.431 | 3.104 | 0.673 | 0.012 | -0.276 | 0.949 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.445 | 0.450 | 0.019 | -0.320 | 17.08 | 16.19 |
| NII | 0.254 | 0.262 | -0.192 | -0.205 | 14.52 | 14.94 |
| NNI | 0.517 | 0.330 | 0.211 | -0.115 | n/a | n/a |
| NIR | 0.609 | 0.644 | -0.147 | -0.464 | 7.16 | 7.39 |
| NIE | 0.432 | 0.427 | -0.358 | -0.349 | 5.73 | 5.67 |
| II | 0.747 | 1.351 | -0.638 | -1.351 | 16.47 | 29.67 |
| IE | 0.656 | 1.146 | -0.445 | -1.146 | 23.57 | 39.61 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 25.04 | Actual 24.87 | Error 0.17 (0.7% of actual) | Repeat-last error -2.88

Signed contribution to cumulative PPNR error (forecast minus actual): NII -1.73, NIR_minus_NIE 1.90, NIR -1.32, minus_NIE 3.22, II -5.74, minus_IE 4.01, check_sum_NII_plus_NNI 0.17, repeat_last_NII -1.84, repeat_last_NIR_minus_NIE -1.04

Quarters where model |error| < repeat-last |error|: 6 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
