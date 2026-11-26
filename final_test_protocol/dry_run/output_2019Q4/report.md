# DRY RUN on training data only (window 2020-03-31..2022-03-31) -- not the final test

Origin 2019-12-31 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `a76ca526e33d27cd06a321e458dbf9d34ca0ca29c0b5eee40b82ef2b8e781bf6`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 24.934% vs repeat-last 37.149% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 1.1186 vs repeat-last 1.7036 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed a76ca526e33d27cd06a321e458dbf9d34ca0ca29c0b5eee40b82ef2b8e781bf6 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2020-03-31 | 2.431 | 2.874 | 0.443 | 0.255 | 0.010 | 0.433 |
| 2020-06-30 | 4.534 | 2.883 | -1.651 | -1.848 | -0.169 | -1.482 |
| 2020-09-30 | 3.485 | 3.086 | -0.399 | -0.799 | -0.101 | -0.298 |
| 2020-12-31 | 4.297 | 3.200 | -1.097 | -1.611 | -0.453 | -0.645 |
| 2021-03-31 | 5.127 | 3.324 | -1.803 | -2.441 | -0.595 | -1.209 |
| 2021-06-30 | 4.592 | 3.455 | -1.137 | -1.906 | -0.791 | -0.346 |
| 2021-09-30 | 4.930 | 3.572 | -1.358 | -2.244 | -0.664 | -0.693 |
| 2021-12-31 | 4.891 | 3.669 | -1.222 | -2.205 | -0.563 | -0.658 |
| 2022-03-31 | 4.709 | 3.752 | -0.957 | -2.023 | -0.599 | -0.358 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 1.119 | 1.704 | -1.020 | -1.647 | 24.93 | 37.15 |
| NII | 0.438 | 0.486 | -0.436 | -0.481 | 18.10 | 20.09 |
| NNI | 0.680 | 1.218 | -0.584 | -1.166 | n/a | n/a |
| NIR | 2.118 | 2.603 | -1.939 | -2.380 | 17.89 | 21.99 |
| NIE | 1.438 | 1.385 | -1.355 | -1.214 | 14.77 | 14.31 |
| II | 1.492 | 1.410 | 1.492 | 1.410 | 53.81 | 50.95 |
| IE | 1.928 | 1.891 | 1.928 | 1.891 | 479.42 | 470.11 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 29.81 | Actual 39.00 | Error -9.18 (-23.5% of actual) | Repeat-last error -14.82

Signed contribution to cumulative PPNR error (forecast minus actual): NII -3.92, NIR_minus_NIE -5.26, NIR -17.45, minus_NIE 12.20, II 13.42, minus_IE -17.35, check_sum_NII_plus_NNI -9.18, repeat_last_NII -4.33, repeat_last_NIR_minus_NIE -10.49

Quarters where model |error| < repeat-last |error|: 8 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
