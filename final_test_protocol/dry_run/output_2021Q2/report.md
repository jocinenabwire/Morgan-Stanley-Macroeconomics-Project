# DRY RUN on training data only (window 2021-09-30..2023-09-30) -- not the final test

Origin 2021-06-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `11dfc995241a6575de7da11a888b658c21bc8720665748882c6de6f8299921ab`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 17.674% vs repeat-last 27.445% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.7556 vs repeat-last 0.9090 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 11dfc995241a6575de7da11a888b658c21bc8720665748882c6de6f8299921ab |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2021-09-30 | 4.930 | 3.292 | -1.638 | -0.338 | 0.109 | -1.747 |
| 2021-12-31 | 4.891 | 3.512 | -1.379 | -0.299 | 0.222 | -1.601 |
| 2022-03-31 | 4.709 | 3.515 | -1.194 | -0.117 | 0.205 | -1.399 |
| 2022-06-30 | 3.533 | 3.462 | -0.071 | 1.059 | -0.105 | 0.034 |
| 2022-09-30 | 3.419 | 2.853 | -0.566 | 1.173 | -0.237 | -0.329 |
| 2022-12-31 | 2.907 | 2.963 | 0.056 | 1.685 | 0.033 | 0.024 |
| 2023-03-31 | 4.025 | 2.880 | -1.145 | 0.567 | -0.036 | -1.109 |
| 2023-06-30 | 2.948 | 2.797 | -0.151 | 1.644 | 0.071 | -0.222 |
| 2023-09-30 | 3.293 | 2.693 | -0.600 | 1.299 | 0.107 | -0.707 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.756 | 0.909 | -0.743 | 0.741 | 17.67 | 27.44 |
| NII | 0.125 | 0.126 | 0.041 | -0.016 | 4.77 | 4.75 |
| NNI | 0.797 | 1.035 | -0.784 | 0.758 | n/a | n/a |
| NIR | 0.757 | 1.014 | -0.242 | 0.886 | 6.62 | 9.67 |
| NIE | 0.542 | 0.319 | 0.542 | 0.129 | 5.51 | 3.22 |
| II | 4.298 | 4.538 | -4.162 | -4.460 | 42.26 | 43.85 |
| IE | 4.227 | 4.444 | -4.203 | -4.444 | 62.80 | 65.38 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 27.97 | Actual 34.66 | Error -6.69 (-19.3% of actual) | Repeat-last error 6.67

Signed contribution to cumulative PPNR error (forecast minus actual): NII 0.37, NIR_minus_NIE -7.06, NIR -2.17, minus_NIE -4.88, II -37.46, minus_IE 37.83, check_sum_NII_plus_NNI -6.69, repeat_last_NII -0.15, repeat_last_NIR_minus_NIE 6.82

Quarters where model |error| < repeat-last |error|: 5 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
