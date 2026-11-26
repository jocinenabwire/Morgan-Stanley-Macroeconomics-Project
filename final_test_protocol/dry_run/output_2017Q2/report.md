# DRY RUN on training data only (window 2017-09-30..2019-09-30) -- not the final test

Origin 2017-06-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `b4c8ef3c8bf1fb1f96008e9c5e9019af101bbd97fb4df38f21c46357fea4536a`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 12.581% vs repeat-last 13.503% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.3143 vs repeat-last 0.3536 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed b4c8ef3c8bf1fb1f96008e9c5e9019af101bbd97fb4df38f21c46357fea4536a |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2017-09-30 | 2.484 | 2.496 | 0.012 | 0.151 | 0.240 | -0.228 |
| 2017-12-31 | 2.443 | 2.549 | 0.106 | 0.192 | 0.213 | -0.106 |
| 2018-03-31 | 3.439 | 2.654 | -0.785 | -0.804 | 0.125 | -0.910 |
| 2018-06-30 | 3.049 | 2.732 | -0.317 | -0.414 | -0.135 | -0.182 |
| 2018-09-30 | 2.848 | 2.800 | -0.048 | -0.213 | -0.147 | 0.100 |
| 2018-12-31 | 1.869 | 2.858 | 0.989 | 0.766 | 0.374 | 0.615 |
| 2019-03-31 | 2.971 | 2.918 | -0.053 | -0.336 | 0.360 | -0.414 |
| 2019-06-30 | 2.858 | 3.018 | 0.160 | -0.223 | -0.278 | 0.437 |
| 2019-09-30 | 2.718 | 3.077 | 0.359 | -0.083 | 0.158 | 0.201 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.314 | 0.354 | 0.047 | -0.107 | 12.58 | 13.50 |
| NII | 0.225 | 0.231 | 0.101 | 0.101 | 14.91 | 15.26 |
| NNI | 0.355 | 0.318 | -0.054 | -0.208 | n/a | n/a |
| NIR | 0.508 | 0.659 | -0.178 | -0.519 | 5.97 | 7.60 |
| NIE | 0.274 | 0.388 | -0.124 | -0.311 | 3.78 | 5.30 |
| II | 0.440 | 1.131 | -0.334 | -1.113 | 9.95 | 24.42 |
| IE | 0.448 | 1.214 | -0.435 | -1.214 | 15.42 | 42.43 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 25.10 | Actual 24.68 | Error 0.42 (1.7% of actual) | Repeat-last error -0.96

Signed contribution to cumulative PPNR error (forecast minus actual): NII 0.91, NIR_minus_NIE -0.49, NIR -1.60, minus_NIE 1.12, II -3.00, minus_IE 3.91, check_sum_NII_plus_NNI 0.42, repeat_last_NII 0.91, repeat_last_NIR_minus_NIE -1.88

Quarters where model |error| < repeat-last |error|: 7 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
