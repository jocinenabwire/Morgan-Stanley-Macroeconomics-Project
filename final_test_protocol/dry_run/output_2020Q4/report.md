# DRY RUN on training data only (window 2021-03-31..2023-03-31) -- not the final test

Origin 2020-12-31 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `2a3f03d6905d897e4e5b45bf1e7ff42e6a547c7c714bbe1b76192b8d9ac1d749`

## Verdict: DRY RUN (mechanics only): NOT ACCEPTED (failed: (a), (b))

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | FAIL | model 22.651% vs repeat-last 17.581% |
| (b) mean |PPNR error| bn/qtr < repeat-last | FAIL | model 1.0358 vs repeat-last 0.6742 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 2a3f03d6905d897e4e5b45bf1e7ff42e6a547c7c714bbe1b76192b8d9ac1d749 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2021-03-31 | 5.127 | 3.559 | -1.568 | -0.830 | -0.134 | -1.434 |
| 2021-06-30 | 4.592 | 3.373 | -1.219 | -0.295 | -0.333 | -0.887 |
| 2021-09-30 | 4.930 | 3.394 | -1.536 | -0.633 | -0.203 | -1.333 |
| 2021-12-31 | 4.891 | 3.265 | -1.626 | -0.594 | -0.102 | -1.524 |
| 2022-03-31 | 4.709 | 3.227 | -1.482 | -0.412 | -0.115 | -1.367 |
| 2022-06-30 | 3.533 | 3.150 | -0.383 | 0.764 | -0.428 | 0.045 |
| 2022-09-30 | 3.419 | 3.092 | -0.327 | 0.878 | -0.559 | 0.232 |
| 2022-12-31 | 2.907 | 3.023 | 0.116 | 1.390 | -0.291 | 0.406 |
| 2023-03-31 | 4.025 | 2.960 | -1.065 | 0.272 | -0.355 | -0.710 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 1.036 | 0.674 | -1.010 | 0.060 | 22.65 | 17.58 |
| NII | 0.280 | 0.350 | -0.280 | -0.350 | 10.37 | 12.99 |
| NNI | 0.882 | 0.795 | -0.730 | 0.410 | n/a | n/a |
| NIR | 1.616 | 1.054 | -1.616 | -0.369 | 13.21 | 9.09 |
| NIE | 0.886 | 0.778 | -0.886 | -0.778 | 8.76 | 7.70 |
| II | 2.308 | 2.438 | -2.308 | -2.438 | 28.62 | 31.10 |
| IE | 2.072 | 2.125 | -2.028 | -2.088 | 45.47 | 47.32 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 29.04 | Actual 38.13 | Error -9.09 (-23.8% of actual) | Repeat-last error 0.54

Signed contribution to cumulative PPNR error (forecast minus actual): NII -2.52, NIR_minus_NIE -6.57, NIR -14.54, minus_NIE 7.97, II -20.77, minus_IE 18.25, check_sum_NII_plus_NNI -9.09, repeat_last_NII -3.15, repeat_last_NIR_minus_NIE 3.69

Quarters where model |error| < repeat-last |error|: 3 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
