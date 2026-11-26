# DRY RUN on training data only (window 2020-12-31..2022-12-31) -- not the final test

Origin 2020-09-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `3a8d8a180b8f034a03e7d1dcf59a36ebcc5e058af0a13ce52a5005c84ed4f2eb`

## Verdict: DRY RUN (mechanics only): NOT ACCEPTED (failed: (a), (b))

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | FAIL | model 23.422% vs repeat-last 20.250% |
| (b) mean |PPNR error| bn/qtr < repeat-last | FAIL | model 1.0683 vs repeat-last 0.9253 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 3a8d8a180b8f034a03e7d1dcf59a36ebcc5e058af0a13ce52a5005c84ed4f2eb |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2020-12-31 | 4.297 | 3.101 | -1.196 | -0.812 | -0.343 | -0.854 |
| 2021-03-31 | 5.127 | 3.190 | -1.937 | -1.642 | -0.483 | -1.453 |
| 2021-06-30 | 4.592 | 3.222 | -1.370 | -1.107 | -0.676 | -0.694 |
| 2021-09-30 | 4.930 | 3.347 | -1.583 | -1.445 | -0.548 | -1.035 |
| 2021-12-31 | 4.891 | 3.388 | -1.503 | -1.406 | -0.444 | -1.058 |
| 2022-03-31 | 4.709 | 3.463 | -1.246 | -1.224 | -0.457 | -0.789 |
| 2022-06-30 | 3.533 | 3.509 | -0.024 | -0.048 | -0.768 | 0.744 |
| 2022-09-30 | 3.419 | 3.540 | 0.121 | 0.066 | -0.898 | 1.020 |
| 2022-12-31 | 2.907 | 3.541 | 0.634 | 0.578 | -0.629 | 1.263 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 1.068 | 0.925 | -0.900 | -0.782 | 23.42 | 20.25 |
| NII | 0.583 | 0.667 | -0.583 | -0.667 | 22.35 | 25.55 |
| NNI | 0.990 | 0.844 | -0.317 | -0.115 | n/a | n/a |
| NIR | 1.601 | 1.813 | -1.456 | -1.813 | 13.15 | 14.99 |
| NIE | 1.139 | 1.698 | -1.139 | -1.698 | 11.44 | 17.15 |
| II | 1.513 | 1.653 | -1.513 | -1.653 | 24.25 | 27.68 |
| IE | 1.245 | 1.263 | -0.930 | -0.986 | 69.40 | 65.81 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 30.30 | Actual 38.41 | Error -8.10 (-21.1% of actual) | Repeat-last error -7.04

Signed contribution to cumulative PPNR error (forecast minus actual): NII -5.25, NIR_minus_NIE -2.86, NIR -13.10, minus_NIE 10.25, II -13.61, minus_IE 8.37, check_sum_NII_plus_NNI -8.10, repeat_last_NII -6.00, repeat_last_NIR_minus_NIE -1.04

Quarters where model |error| < repeat-last |error|: 1 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
