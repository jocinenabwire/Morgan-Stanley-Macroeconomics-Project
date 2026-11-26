# DRY RUN on training data only (window 2020-06-30..2022-06-30) -- not the final test

Origin 2020-03-31 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `0d0466476caadc6687532bbb1d3e671b0d012eb9cf96c1b5a5347e6f1b17c7d8`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 28.722% vs repeat-last 44.472% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 1.3272 vs repeat-last 2.0243 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 0d0466476caadc6687532bbb1d3e671b0d012eb9cf96c1b5a5347e6f1b17c7d8 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2020-06-30 | 4.534 | 2.551 | -1.983 | -2.103 | -0.180 | -1.802 |
| 2020-09-30 | 3.485 | 2.800 | -0.685 | -1.054 | -0.109 | -0.576 |
| 2020-12-31 | 4.297 | 2.887 | -1.410 | -1.866 | -0.462 | -0.948 |
| 2021-03-31 | 5.127 | 3.051 | -2.076 | -2.696 | -0.600 | -1.477 |
| 2021-06-30 | 4.592 | 3.176 | -1.416 | -2.161 | -0.799 | -0.617 |
| 2021-09-30 | 4.930 | 3.312 | -1.618 | -2.499 | -0.670 | -0.948 |
| 2021-12-31 | 4.891 | 3.421 | -1.470 | -2.460 | -0.570 | -0.901 |
| 2022-03-31 | 4.709 | 3.531 | -1.178 | -2.278 | -0.588 | -0.589 |
| 2022-06-30 | 3.533 | 3.642 | 0.109 | -1.102 | -0.899 | 1.008 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 1.327 | 2.024 | -1.303 | -2.024 | 28.72 | 44.47 |
| NII | 0.542 | 0.615 | -0.542 | -0.615 | 21.85 | 24.82 |
| NNI | 0.985 | 1.409 | -0.761 | -1.409 | n/a | n/a |
| NIR | 2.688 | 3.656 | -2.688 | -3.656 | 22.50 | 30.80 |
| NIE | 1.926 | 2.247 | -1.926 | -2.247 | 19.71 | 23.04 |
| II | 1.589 | 1.041 | 1.589 | 0.995 | 56.83 | 37.75 |
| IE | 2.130 | 1.610 | 2.130 | 1.610 | 510.75 | 392.74 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 28.37 | Actual 40.10 | Error -11.73 (-29.2% of actual) | Repeat-last error -18.22

Signed contribution to cumulative PPNR error (forecast minus actual): NII -4.88, NIR_minus_NIE -6.85, NIR -24.19, minus_NIE 17.34, II 14.30, minus_IE -19.17, check_sum_NII_plus_NNI -11.73, repeat_last_NII -5.54, repeat_last_NIR_minus_NIE -12.68

Quarters where model |error| < repeat-last |error|: 9 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
