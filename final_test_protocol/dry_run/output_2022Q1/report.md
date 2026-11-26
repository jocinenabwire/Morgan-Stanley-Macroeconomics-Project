# DRY RUN on training data only (window 2022-06-30..2024-06-30) -- not the final test

Origin 2022-03-31 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `cb83d3523cba109b4753f1a45cae33cad82d581e85ece394927d3d957ad88aa1`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 21.218% vs repeat-last 44.241% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.7209 vs repeat-last 1.2953 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed cb83d3523cba109b4753f1a45cae33cad82d581e85ece394927d3d957ad88aa1 |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2022-06-30 | 3.533 | 4.258 | 0.725 | 1.176 | -0.310 | 1.034 |
| 2022-09-30 | 3.419 | 3.647 | 0.228 | 1.290 | -0.452 | 0.680 |
| 2022-12-31 | 2.907 | 3.625 | 0.718 | 1.802 | -0.188 | 0.906 |
| 2023-03-31 | 4.025 | 3.480 | -0.545 | 0.684 | -0.253 | -0.293 |
| 2023-06-30 | 2.948 | 3.248 | 0.300 | 1.761 | -0.158 | 0.458 |
| 2023-09-30 | 3.293 | 3.135 | -0.158 | 1.416 | -0.120 | -0.038 |
| 2023-12-31 | 2.107 | 2.973 | 0.866 | 2.602 | 0.219 | 0.647 |
| 2024-03-31 | 4.338 | 2.847 | -1.491 | 0.371 | 0.036 | -1.527 |
| 2024-06-30 | 4.153 | 2.697 | -1.456 | 0.556 | -0.725 | -0.731 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.721 | 1.295 | -0.090 | 1.295 | 21.22 | 44.24 |
| NII | 0.273 | 0.301 | -0.217 | -0.269 | 9.59 | 10.50 |
| NNI | 0.702 | 1.564 | 0.126 | 1.564 | n/a | n/a |
| NIR | 0.932 | 1.486 | 0.361 | 1.449 | 8.60 | 14.11 |
| NIE | 0.278 | 0.457 | 0.235 | -0.115 | 2.82 | 4.43 |
| II | 6.849 | 8.333 | -6.849 | -8.333 | 57.19 | 69.49 |
| IE | 6.632 | 8.064 | -6.632 | -8.064 | 74.86 | 91.61 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 29.91 | Actual 30.72 | Error -0.81 (-2.6% of actual) | Repeat-last error 11.66

Signed contribution to cumulative PPNR error (forecast minus actual): NII -1.95, NIR_minus_NIE 1.14, NIR 3.25, minus_NIE -2.12, II -61.64, minus_IE 59.69, check_sum_NII_plus_NNI -0.81, repeat_last_NII -2.42, repeat_last_NIR_minus_NIE 14.08

Quarters where model |error| < repeat-last |error|: 7 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
