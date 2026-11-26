# DRY RUN on training data only (window 2021-06-30..2023-06-30) -- not the final test

Origin 2021-03-31 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `a0c054165496b16285491ae0dd289e3dfbd1bbf64a3b192076acf4fc3695e0b5`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 14.648% vs repeat-last 33.565% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.6364 vs repeat-last 1.1321 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed a0c054165496b16285491ae0dd289e3dfbd1bbf64a3b192076acf4fc3695e0b5 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2021-06-30 | 4.592 | 3.988 | -0.604 | 0.535 | -0.197 | -0.408 |
| 2021-09-30 | 4.930 | 3.620 | -1.310 | 0.197 | -0.066 | -1.244 |
| 2021-12-31 | 4.891 | 3.717 | -1.174 | 0.236 | 0.036 | -1.211 |
| 2022-03-31 | 4.709 | 3.661 | -1.048 | 0.418 | 0.026 | -1.074 |
| 2022-06-30 | 3.533 | 3.617 | 0.084 | 1.594 | -0.287 | 0.371 |
| 2022-09-30 | 3.419 | 3.186 | -0.233 | 1.708 | -0.416 | 0.183 |
| 2022-12-31 | 2.907 | 3.304 | 0.397 | 2.220 | -0.147 | 0.544 |
| 2023-03-31 | 4.025 | 3.280 | -0.745 | 1.102 | -0.211 | -0.535 |
| 2023-06-30 | 2.948 | 3.080 | 0.132 | 2.179 | -0.105 | 0.237 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.636 | 1.132 | -0.500 | 1.132 | 14.65 | 33.56 |
| NII | 0.166 | 0.228 | -0.152 | -0.228 | 6.03 | 8.29 |
| NNI | 0.645 | 1.360 | -0.349 | 1.360 | n/a | n/a |
| NIR | 0.814 | 1.847 | 0.027 | 1.847 | 7.33 | 17.09 |
| NIE | 0.422 | 0.498 | 0.376 | 0.487 | 4.31 | 5.10 |
| II | 3.259 | 3.368 | -3.236 | -3.351 | 34.30 | 35.56 |
| IE | 3.134 | 3.183 | -3.084 | -3.123 | 57.59 | 59.28 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 31.45 | Actual 35.95 | Error -4.50 (-12.5% of actual) | Repeat-last error 10.19

Signed contribution to cumulative PPNR error (forecast minus actual): NII -1.37, NIR_minus_NIE -3.14, NIR 0.24, minus_NIE -3.38, II -29.12, minus_IE 27.76, check_sum_NII_plus_NNI -4.50, repeat_last_NII -2.05, repeat_last_NIR_minus_NIE 12.24

Quarters where model |error| < repeat-last |error|: 5 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
