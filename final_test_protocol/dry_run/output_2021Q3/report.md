# DRY RUN on training data only (window 2021-12-31..2023-12-31) -- not the final test

Origin 2021-09-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `2999ca2c5fa0270c9a2ff0c0c994051b5290dabdaf2556ef9ca3c9efa25e78ec`

## Verdict: DRY RUN (mechanics only): INCOMPLETE - criterion not evaluated (acceptable only in a dry run)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | PASS | model 18.780% vs repeat-last 48.025% |
| (b) mean |PPNR error| bn/qtr < repeat-last | PASS | model 0.5773 vs repeat-last 1.3931 |
| (c) cumulative PPNR inside pre-computed 80% range | NOT EVALUATED | no range file supplied (allowed only in sealed dry run) |
| (d) accounting identity in forecast file | PASS | expected cumulative PPNR not supplied: cumulative check skipped |
| (e) forecast file hash == expected | PASS | computed 2999ca2c5fa0270c9a2ff0c0c994051b5290dabdaf2556ef9ca3c9efa25e78ec |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2021-12-31 | 4.891 | 4.176 | -0.715 | 0.039 | 0.132 | -0.847 |
| 2022-03-31 | 4.709 | 4.244 | -0.465 | 0.221 | 0.107 | -0.572 |
| 2022-06-30 | 3.533 | 4.118 | 0.585 | 1.397 | -0.197 | 0.782 |
| 2022-09-30 | 3.419 | 3.689 | 0.270 | 1.511 | -0.332 | 0.602 |
| 2022-12-31 | 2.907 | 3.715 | 0.808 | 2.023 | -0.059 | 0.867 |
| 2023-03-31 | 4.025 | 3.641 | -0.384 | 0.905 | -0.128 | -0.256 |
| 2023-06-30 | 2.948 | 3.520 | 0.572 | 1.982 | -0.020 | 0.591 |
| 2023-09-30 | 3.293 | 3.466 | 0.173 | 1.637 | 0.017 | 0.156 |
| 2023-12-31 | 2.107 | 3.332 | 1.225 | 2.823 | 0.361 | 0.863 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 0.577 | 1.393 | 0.230 | 1.393 | 18.78 | 48.03 |
| NII | 0.150 | 0.187 | -0.013 | -0.108 | 5.79 | 6.99 |
| NNI | 0.615 | 1.512 | 0.243 | 1.501 | n/a | n/a |
| NIR | 0.868 | 1.288 | 0.604 | 1.248 | 8.18 | 12.30 |
| NIE | 0.363 | 0.380 | 0.361 | -0.253 | 3.71 | 3.67 |
| II | 5.495 | 5.876 | -5.432 | -5.857 | 49.74 | 52.79 |
| IE | 5.431 | 5.748 | -5.419 | -5.748 | 70.13 | 75.05 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 33.90 | Actual 31.83 | Error 2.07 (6.5% of actual) | Repeat-last error 12.54

Signed contribution to cumulative PPNR error (forecast minus actual): NII -0.12, NIR_minus_NIE 2.19, NIR 5.43, minus_NIE -3.25, II -48.89, minus_IE 48.77, check_sum_NII_plus_NNI 2.07, repeat_last_NII -0.97, repeat_last_NIR_minus_NIE 13.51

Quarters where model |error| < repeat-last |error|: 7 of 9

## Identity / consistency notes

- expected cumulative PPNR not supplied: cumulative check skipped
