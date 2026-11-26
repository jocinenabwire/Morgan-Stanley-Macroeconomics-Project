# DRY RUN on training data only (window 2017-12-31..2019-12-31) -- not the final test

Origin 2017-09-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `b33f6572c6e811671a1849a91ae51bfdefaf0574189c28b8bf079d7690fb199d`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 15.256% vs repeat-last 15.475% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.3973 vs repeat-last 0.4263 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed b33f6572c6e811671a1849a91ae51bfdefaf0574189c28b8bf079d7690fb199d |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2017-12-31 | 2.443 | 2.374 | -0.069 | 0.041 | -0.033 | -0.037 |
| 2018-03-31 | 3.439 | 2.500 | -0.939 | -0.955 | -0.127 | -0.812 |
| 2018-06-30 | 3.049 | 2.589 | -0.460 | -0.565 | -0.391 | -0.069 |
| 2018-09-30 | 2.848 | 2.695 | -0.153 | -0.364 | -0.418 | 0.266 |
| 2018-12-31 | 1.869 | 2.775 | 0.906 | 0.615 | 0.099 | 0.806 |
| 2019-03-31 | 2.971 | 2.869 | -0.102 | -0.487 | 0.088 | -0.190 |
| 2019-06-30 | 2.858 | 2.981 | 0.123 | -0.374 | -0.567 | 0.690 |
| 2019-09-30 | 2.718 | 3.076 | 0.358 | -0.234 | -0.135 | 0.493 |
| 2019-12-31 | 2.686 | 3.152 | 0.466 | -0.202 | -0.341 | 0.806 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.397 | 0.426 | 0.014 | -0.281 | 15.26 | 15.47 |
| NII | 0.244 | 0.258 | -0.203 | -0.224 | 13.87 | 14.59 |
| NNI | 0.463 | 0.301 | 0.217 | -0.056 | n/a | n/a |
| NIR | 0.676 | 0.802 | -0.505 | -0.668 | 7.76 | 9.19 |
| NIE | 0.722 | 0.624 | -0.722 | -0.612 | 9.58 | 8.28 |
| II | 0.513 | 1.343 | -0.414 | -1.343 | 11.29 | 29.31 |
| IE | 0.402 | 1.119 | -0.211 | -1.119 | 14.38 | 38.09 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 25.01 | Actual 24.88 | Error 0.13 (0.5% of actual) | Repeat-last error -2.52

Signed contribution to cumulative PPNR error (forecast minus actual): NII -1.82, NIR_minus_NIE 1.95, NIR -4.54, minus_NIE 6.50, II -3.72, minus_IE 1.90, check_sum_NII_plus_NNI 0.13, repeat_last_NII -2.02, repeat_last_NIR_minus_NIE -0.51

Quarters where model |error| < repeat-last |error|: 5 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
