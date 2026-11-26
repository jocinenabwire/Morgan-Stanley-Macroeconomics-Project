# DRY RUN on training data only (window 2019-03-31..2021-03-31) -- not the final test

Origin 2018-12-31 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `562820edf6d4a4701fc7ac3933e952fc3c1bb9a14ee46d9150da8ec8528c8859`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 22.065% vs repeat-last 42.407% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.8765 vs repeat-last 1.5873 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 562820edf6d4a4701fc7ac3933e952fc3c1bb9a14ee46d9150da8ec8528c8859 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2019-03-31 | 2.971 | 2.308 | -0.663 | -1.102 | 0.073 | -0.736 |
| 2019-06-30 | 2.858 | 2.372 | -0.486 | -0.989 | -0.621 | 0.134 |
| 2019-09-30 | 2.718 | 2.438 | -0.280 | -0.849 | -0.176 | -0.105 |
| 2019-12-31 | 2.686 | 2.542 | -0.144 | -0.817 | -0.387 | 0.242 |
| 2020-03-31 | 2.431 | 2.618 | 0.187 | -0.562 | -0.364 | 0.551 |
| 2020-06-30 | 4.534 | 2.717 | -1.817 | -2.665 | -0.557 | -1.259 |
| 2020-09-30 | 3.485 | 2.795 | -0.690 | -1.616 | -0.484 | -0.206 |
| 2020-12-31 | 4.297 | 2.867 | -1.430 | -2.428 | -0.844 | -0.586 |
| 2021-03-31 | 5.127 | 2.936 | -2.191 | -3.258 | -0.984 | -1.207 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.876 | 1.587 | -0.835 | -1.587 | 22.07 | 42.41 |
| NII | 0.499 | 0.552 | -0.483 | -0.549 | 24.64 | 27.18 |
| NNI | 0.558 | 1.038 | -0.352 | -1.038 | n/a | n/a |
| NIR | 1.773 | 2.635 | -1.760 | -2.635 | 16.12 | 24.83 |
| NIE | 1.408 | 1.597 | -1.408 | -1.597 | 15.84 | 18.14 |
| II | 1.539 | 1.031 | 1.369 | 0.722 | 53.13 | 34.99 |
| IE | 1.900 | 1.386 | 1.851 | 1.271 | 334.02 | 249.14 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 23.59 | Actual 31.11 | Error -7.51 (-24.2% of actual) | Repeat-last error -14.29

Signed contribution to cumulative PPNR error (forecast minus actual): NII -4.34, NIR_minus_NIE -3.17, NIR -15.84, minus_NIE 12.67, II 12.32, minus_IE -16.66, check_sum_NII_plus_NNI -7.51, repeat_last_NII -4.94, repeat_last_NIR_minus_NIE -9.34

Quarters where model |error| < repeat-last |error|: 9 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
