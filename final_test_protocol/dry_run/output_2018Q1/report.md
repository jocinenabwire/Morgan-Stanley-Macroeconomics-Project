# DRY RUN on training data only (window 2018-06-30..2020-06-30) -- not the final test

Origin 2018-03-31 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `a7e52cbf8c7272f9a57d6f54446ecb2579e3e2eca971c2ad181866ea0b68d352`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 25.604% vs repeat-last 30.422% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.6572 vs repeat-last 0.7974 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed a7e52cbf8c7272f9a57d6f54446ecb2579e3e2eca971c2ad181866ea0b68d352 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2018-06-30 | 3.049 | 2.903 | -0.146 | 0.390 | -0.266 | 0.120 |
| 2018-09-30 | 2.848 | 2.968 | 0.120 | 0.591 | -0.284 | 0.405 |
| 2018-12-31 | 1.869 | 3.116 | 1.247 | 1.570 | 0.228 | 1.020 |
| 2019-03-31 | 2.971 | 3.233 | 0.262 | 0.468 | 0.249 | 0.013 |
| 2019-06-30 | 2.858 | 3.365 | 0.507 | 0.581 | -0.415 | 0.921 |
| 2019-09-30 | 2.718 | 3.466 | 0.748 | 0.721 | 0.018 | 0.730 |
| 2019-12-31 | 2.686 | 3.567 | 0.881 | 0.753 | -0.189 | 1.070 |
| 2020-03-31 | 2.431 | 3.670 | 1.239 | 1.008 | -0.161 | 1.400 |
| 2020-06-30 | 4.534 | 3.768 | -0.766 | -1.095 | -0.362 | -0.404 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.657 | 0.797 | 0.455 | 0.554 | 25.60 | 30.42 |
| NII | 0.241 | 0.257 | -0.131 | -0.160 | 13.99 | 14.76 |
| NNI | 0.676 | 0.865 | 0.586 | 0.714 | n/a | n/a |
| NIR | 1.045 | 1.307 | 0.662 | 0.843 | 12.34 | 15.40 |
| NIE | 0.491 | 0.545 | 0.076 | 0.129 | 6.42 | 7.14 |
| II | 0.833 | 1.045 | -0.280 | -0.887 | 21.21 | 23.69 |
| IE | 0.853 | 0.978 | -0.148 | -0.727 | 54.11 | 44.97 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 30.06 | Actual 25.96 | Error 4.09 (15.8% of actual) | Repeat-last error 4.99

Signed contribution to cumulative PPNR error (forecast minus actual): NII -1.18, NIR_minus_NIE 5.27, NIR 5.96, minus_NIE -0.68, II -2.52, minus_IE 1.34, check_sum_NII_plus_NNI 4.09, repeat_last_NII -1.44, repeat_last_NIR_minus_NIE 6.43

Quarters where model |error| < repeat-last |error|: 6 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
