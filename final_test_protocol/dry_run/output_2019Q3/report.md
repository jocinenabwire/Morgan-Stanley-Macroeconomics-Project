# DRY RUN on training data only (window 2019-12-31..2021-12-31) -- not the final test

Origin 2019-09-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `3eb5f9607c43b30f6ffd95169b633e93fee1087c94e0375951aa006700d15d91`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 12.578% vs repeat-last 32.100% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.4287 vs repeat-last 1.4610 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 3eb5f9607c43b30f6ffd95169b633e93fee1087c94e0375951aa006700d15d91 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2019-12-31 | 2.686 | 3.178 | 0.492 | 0.032 | -0.124 | 0.616 |
| 2020-03-31 | 2.431 | 3.444 | 1.013 | 0.287 | -0.119 | 1.132 |
| 2020-06-30 | 4.534 | 3.733 | -0.801 | -1.816 | -0.292 | -0.509 |
| 2020-09-30 | 3.485 | 4.006 | 0.521 | -0.767 | -0.217 | 0.738 |
| 2020-12-31 | 4.297 | 4.268 | -0.029 | -1.579 | -0.569 | 0.541 |
| 2021-03-31 | 5.127 | 4.424 | -0.703 | -2.409 | -0.730 | 0.027 |
| 2021-06-30 | 4.592 | 4.674 | 0.082 | -1.874 | -0.910 | 0.992 |
| 2021-09-30 | 4.930 | 4.859 | -0.071 | -2.212 | -0.786 | 0.715 |
| 2021-12-31 | 4.891 | 5.038 | 0.147 | -2.173 | -0.677 | 0.824 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.429 | 1.461 | 0.072 | -1.390 | 12.58 | 32.10 |
| NII | 0.492 | 0.619 | -0.492 | -0.619 | 20.98 | 26.74 |
| NNI | 0.677 | 0.932 | 0.564 | -0.771 | n/a | n/a |
| NIR | 1.321 | 2.650 | -1.038 | -2.548 | 11.47 | 22.50 |
| NIE | 1.617 | 1.777 | -1.602 | -1.777 | 16.87 | 18.53 |
| II | 1.761 | 1.653 | 1.761 | 1.653 | 62.83 | 59.07 |
| IE | 2.252 | 2.273 | 2.252 | 2.273 | 545.98 | 542.47 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 37.62 | Actual 36.97 | Error 0.65 (1.8% of actual) | Repeat-last error -12.51

Signed contribution to cumulative PPNR error (forecast minus actual): NII -4.43, NIR_minus_NIE 5.08, NIR -9.34, minus_NIE 14.42, II 15.85, minus_IE -20.27, check_sum_NII_plus_NNI 0.65, repeat_last_NII -5.57, repeat_last_NIR_minus_NIE -6.94

Quarters where model |error| < repeat-last |error|: 7 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
