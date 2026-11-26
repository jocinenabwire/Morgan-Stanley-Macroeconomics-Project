# DRY RUN on training data only (window 2018-09-30..2020-09-30) -- not the final test

Origin 2018-06-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `27bac27bfaae0e25b2e32aed8a7626bcc6254bfb18ca40a5faa9cb1ae8f2e5b4`

## Verdict: DRY RUN (mechanics only): NOT ACCEPTED (failed: (a), (b))

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | FAIL | model 22.579% vs repeat-last 19.542% |
| (b) mean |PPNR error| bn/qtr < repeat-last | FAIL | model 0.5905 vs repeat-last 0.5426 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 27bac27bfaae0e25b2e32aed8a7626bcc6254bfb18ca40a5faa9cb1ae8f2e5b4 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2018-09-30 | 2.848 | 2.886 | 0.038 | 0.201 | -0.038 | 0.076 |
| 2018-12-31 | 1.869 | 2.980 | 1.111 | 1.180 | 0.488 | 0.623 |
| 2019-03-31 | 2.971 | 3.093 | 0.122 | 0.078 | 0.508 | -0.385 |
| 2019-06-30 | 2.858 | 3.235 | 0.377 | 0.191 | -0.150 | 0.527 |
| 2019-09-30 | 2.718 | 3.342 | 0.624 | 0.331 | 0.286 | 0.338 |
| 2019-12-31 | 2.686 | 3.453 | 0.767 | 0.363 | 0.084 | 0.682 |
| 2020-03-31 | 2.431 | 3.561 | 1.130 | 0.618 | 0.114 | 1.016 |
| 2020-06-30 | 4.534 | 3.672 | -0.862 | -1.485 | -0.081 | -0.781 |
| 2020-09-30 | 3.485 | 3.767 | 0.282 | -0.436 | -0.006 | 0.288 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.590 | 0.543 | 0.399 | 0.116 | 22.58 | 19.54 |
| NII | 0.195 | 0.195 | 0.134 | 0.098 | 13.14 | 12.95 |
| NNI | 0.524 | 0.485 | 0.265 | 0.018 | n/a | n/a |
| NIR | 0.854 | 0.908 | 0.391 | -0.073 | 9.89 | 9.97 |
| NIE | 0.536 | 0.533 | 0.126 | -0.091 | 7.05 | 6.79 |
| II | 1.119 | 0.705 | 0.944 | 0.075 | 36.73 | 21.06 |
| IE | 1.140 | 0.842 | 0.810 | -0.022 | 126.13 | 74.15 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 29.99 | Actual 26.40 | Error 3.59 (13.6% of actual) | Repeat-last error 1.04

Signed contribution to cumulative PPNR error (forecast minus actual): NII 1.20, NIR_minus_NIE 2.38, NIR 3.52, minus_NIE -1.14, II 8.49, minus_IE -7.29, check_sum_NII_plus_NNI 3.59, repeat_last_NII 0.88, repeat_last_NIR_minus_NIE 0.16

Quarters where model |error| < repeat-last |error|: 4 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
