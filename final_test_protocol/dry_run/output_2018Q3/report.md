# DRY RUN on training data only (window 2018-12-31..2020-12-31) -- not the final test

Origin 2018-09-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `f1c67e866b5efc2d786c64e041cc918565ca5bd2ab2c94905cdd42dab6095232`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 18.925% vs repeat-last 19.336% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.5666 vs repeat-last 0.6214 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed f1c67e866b5efc2d786c64e041cc918565ca5bd2ab2c94905cdd42dab6095232 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2018-12-31 | 1.869 | 2.819 | 0.950 | 0.979 | 0.517 | 0.433 |
| 2019-03-31 | 2.971 | 2.929 | -0.042 | -0.123 | 0.542 | -0.584 |
| 2019-06-30 | 2.858 | 2.948 | 0.090 | -0.010 | -0.117 | 0.206 |
| 2019-09-30 | 2.718 | 3.027 | 0.309 | 0.130 | 0.321 | -0.012 |
| 2019-12-31 | 2.686 | 3.061 | 0.375 | 0.162 | 0.119 | 0.256 |
| 2020-03-31 | 2.431 | 3.120 | 0.689 | 0.417 | 0.150 | 0.539 |
| 2020-06-30 | 4.534 | 3.172 | -1.362 | -1.686 | -0.045 | -1.317 |
| 2020-09-30 | 3.485 | 3.230 | -0.255 | -0.637 | 0.031 | -0.286 |
| 2020-12-31 | 4.297 | 3.269 | -1.028 | -1.449 | -0.328 | -0.700 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.567 | 0.621 | -0.031 | -0.246 | 18.92 | 19.34 |
| NII | 0.241 | 0.245 | 0.132 | 0.077 | 15.49 | 15.40 |
| NNI | 0.482 | 0.556 | -0.163 | -0.324 | n/a | n/a |
| NIR | 1.034 | 1.325 | -0.615 | -1.137 | 10.45 | 13.09 |
| NIE | 0.615 | 0.893 | -0.452 | -0.813 | 7.30 | 10.65 |
| II | 1.556 | 0.874 | 1.468 | 0.615 | 52.69 | 29.63 |
| IE | 1.528 | 1.037 | 1.336 | 0.538 | 236.06 | 149.68 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 27.57 | Actual 27.85 | Error -0.28 (-1.0% of actual) | Repeat-last error -2.22

Signed contribution to cumulative PPNR error (forecast minus actual): NII 1.19, NIR_minus_NIE -1.47, NIR -5.53, minus_NIE 4.07, II 13.21, minus_IE -12.02, check_sum_NII_plus_NNI -0.28, repeat_last_NII 0.69, repeat_last_NIR_minus_NIE -2.91

Quarters where model |error| < repeat-last |error|: 5 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
