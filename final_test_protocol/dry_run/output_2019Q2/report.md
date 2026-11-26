# DRY RUN on training data only (window 2019-09-30..2021-09-30) -- not the final test

Origin 2019-06-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `0d330bc086e4c37164c7d5d3c2cc3558b00689fb46a3a0a69e38dfa0302cbffa`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 18.002% vs repeat-last 26.846% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.5774 vs repeat-last 1.1729 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 0d330bc086e4c37164c7d5d3c2cc3558b00689fb46a3a0a69e38dfa0302cbffa |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2019-09-30 | 2.718 | 3.213 | 0.495 | 0.140 | 0.363 | 0.132 |
| 2019-12-31 | 2.686 | 3.473 | 0.787 | 0.172 | 0.209 | 0.578 |
| 2020-03-31 | 2.431 | 3.708 | 1.277 | 0.427 | 0.220 | 1.056 |
| 2020-06-30 | 4.534 | 3.984 | -0.550 | -1.676 | 0.051 | -0.601 |
| 2020-09-30 | 3.485 | 4.254 | 0.769 | -0.627 | 0.124 | 0.645 |
| 2020-12-31 | 4.297 | 4.530 | 0.233 | -1.439 | -0.218 | 0.450 |
| 2021-03-31 | 5.127 | 4.764 | -0.363 | -2.269 | -0.343 | -0.021 |
| 2021-06-30 | 4.592 | 5.014 | 0.422 | -1.734 | -0.535 | 0.956 |
| 2021-09-30 | 4.930 | 5.232 | 0.302 | -2.072 | -0.397 | 0.699 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.577 | 1.173 | 0.375 | -1.009 | 18.00 | 26.85 |
| NII | 0.273 | 0.318 | -0.058 | -0.096 | 12.92 | 14.85 |
| NNI | 0.571 | 0.955 | 0.433 | -0.912 | n/a | n/a |
| NIR | 1.305 | 2.457 | -1.031 | -2.415 | 11.37 | 21.04 |
| NIE | 1.473 | 1.507 | -1.463 | -1.503 | 15.38 | 15.72 |
| II | 2.392 | 2.209 | 2.392 | 2.209 | 82.42 | 76.05 |
| IE | 2.450 | 2.305 | 2.450 | 2.305 | 533.56 | 505.60 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 38.17 | Actual 34.80 | Error 3.37 (9.7% of actual) | Repeat-last error -9.08

Signed contribution to cumulative PPNR error (forecast minus actual): NII -0.53, NIR_minus_NIE 3.90, NIR -9.27, minus_NIE 13.17, II 21.53, minus_IE -22.05, check_sum_NII_plus_NNI 3.37, repeat_last_NII -0.87, repeat_last_NIR_minus_NIE -8.21

Quarters where model |error| < repeat-last |error|: 5 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
