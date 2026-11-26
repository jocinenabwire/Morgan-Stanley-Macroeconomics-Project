# DRY RUN on training data only (window 2020-09-30..2022-09-30) -- not the final test

Origin 2020-06-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `e783100a5b4429fe264d1b8b5e851517d581ea4332968db1cc5f25a3ee2d16be`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 14.088% vs repeat-last 14.271% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.5334 vs repeat-last 0.5534 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed e783100a5b4429fe264d1b8b5e851517d581ea4332968db1cc5f25a3ee2d16be |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2020-09-30 | 3.485 | 3.826 | 0.341 | 1.049 | 0.067 | 0.274 |
| 2020-12-31 | 4.297 | 4.033 | -0.264 | 0.237 | -0.281 | 0.018 |
| 2021-03-31 | 5.127 | 4.489 | -0.638 | -0.593 | -0.419 | -0.219 |
| 2021-06-30 | 4.592 | 4.598 | 0.006 | -0.058 | -0.614 | 0.620 |
| 2021-09-30 | 4.930 | 4.800 | -0.130 | -0.396 | -0.486 | 0.356 |
| 2021-12-31 | 4.891 | 4.914 | 0.023 | -0.357 | -0.383 | 0.406 |
| 2022-03-31 | 4.709 | 5.065 | 0.356 | -0.175 | -0.400 | 0.756 |
| 2022-06-30 | 3.533 | 4.976 | 1.443 | 1.001 | -0.709 | 2.151 |
| 2022-09-30 | 3.419 | 5.019 | 1.600 | 1.115 | -0.841 | 2.440 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.533 | 0.553 | 0.304 | 0.203 | 14.09 | 14.27 |
| NII | 0.467 | 0.530 | -0.452 | -0.516 | 18.00 | 20.44 |
| NNI | 0.804 | 0.749 | 0.756 | 0.718 | n/a | n/a |
| NIR | 0.921 | 0.989 | -0.035 | 0.127 | 8.17 | 8.95 |
| NIE | 0.825 | 0.795 | -0.791 | -0.591 | 8.29 | 8.18 |
| II | 0.555 | 0.683 | -0.355 | -0.610 | 11.75 | 14.13 |
| IE | 0.638 | 0.663 | 0.097 | -0.094 | 108.30 | 92.29 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 41.72 | Actual 38.98 | Error 2.74 (7.0% of actual) | Repeat-last error 1.82

Signed contribution to cumulative PPNR error (forecast minus actual): NII -4.07, NIR_minus_NIE 6.80, NIR -0.32, minus_NIE 7.12, II -3.20, minus_IE -0.87, check_sum_NII_plus_NNI 2.74, repeat_last_NII -4.64, repeat_last_NIR_minus_NIE 6.47

Quarters where model |error| < repeat-last |error|: 4 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
