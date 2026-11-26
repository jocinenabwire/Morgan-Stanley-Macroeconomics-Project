# DRY RUN on training data only (window 2019-06-30..2021-06-30) -- not the final test

Origin 2019-03-31 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `87812cf03c6725cacb9426264c30778cc5c33bb7afd724280e5c7c7155cd3764`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 15.604% vs repeat-last 22.613% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.6154 vs repeat-last 0.9301 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 87812cf03c6725cacb9426264c30778cc5c33bb7afd724280e5c7c7155cd3764 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2019-06-30 | 2.858 | 2.760 | -0.098 | 0.113 | -0.655 | 0.557 |
| 2019-09-30 | 2.718 | 2.817 | 0.099 | 0.253 | -0.223 | 0.321 |
| 2019-12-31 | 2.686 | 3.002 | 0.316 | 0.285 | -0.427 | 0.743 |
| 2020-03-31 | 2.431 | 3.133 | 0.702 | 0.540 | -0.398 | 1.100 |
| 2020-06-30 | 4.534 | 3.298 | -1.236 | -1.563 | -0.594 | -0.643 |
| 2020-09-30 | 3.485 | 3.424 | -0.061 | -0.514 | -0.517 | 0.456 |
| 2020-12-31 | 4.297 | 3.545 | -0.752 | -1.326 | -0.877 | 0.125 |
| 2021-03-31 | 5.127 | 3.663 | -1.464 | -2.156 | -1.012 | -0.452 |
| 2021-06-30 | 4.592 | 3.782 | -0.810 | -1.621 | -1.214 | 0.404 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.615 | 0.930 | -0.367 | -0.665 | 15.60 | 22.61 |
| NII | 0.657 | 0.708 | -0.657 | -0.708 | 30.83 | 33.23 |
| NNI | 0.533 | 0.637 | 0.290 | 0.043 | n/a | n/a |
| NIR | 1.405 | 1.690 | -1.094 | -1.192 | 12.38 | 15.10 |
| NIE | 1.384 | 1.237 | -1.384 | -1.235 | 14.78 | 12.98 |
| II | 1.494 | 1.261 | 1.313 | 1.046 | 51.59 | 43.38 |
| IE | 2.006 | 1.799 | 1.970 | 1.754 | 408.08 | 369.65 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 29.42 | Actual 32.73 | Error -3.31 (-10.1% of actual) | Repeat-last error -5.99

Signed contribution to cumulative PPNR error (forecast minus actual): NII -5.92, NIR_minus_NIE 2.61, NIR -9.85, minus_NIE 12.46, II 11.81, minus_IE -17.73, check_sum_NII_plus_NNI -3.31, repeat_last_NII -6.38, repeat_last_NIR_minus_NIE 0.39

Quarters where model |error| < repeat-last |error|: 7 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
