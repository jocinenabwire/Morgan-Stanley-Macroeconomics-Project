# FINAL TEST (SECONDARY) -- sealed period 2024Q3-2026Q3

Origin 2024-06-30 | model `Variant S: GDP, credit and labor vintages + NII ensemble D` | role secondary | forecast SHA-256 `42ac8465902755f7b6cd9d0a61255505e40768f20739df4d6e3f8f59dda8358d`

## Verdict: SECONDARY - informational only, no acceptance verdict (criteria below are for reference)

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | FAIL | model 41.007% vs repeat-last 27.233% |
| (b) mean |PPNR error| bn/qtr < repeat-last | FAIL | model 2.5458 vs repeat-last 1.7241 |
| (c) cumulative PPNR inside pre-computed 80% range | FAIL | actual 52.89 in [24.46, 35.50]? False; range point 29.9822 == forecast cumulative 29.9822 |
| (d) accounting identity in forecast file | PASS | cumulative PPNR matches pinned value (29.982235038) |
| (e) forecast file hash == expected | PASS | computed 42ac8465902755f7b6cd9d0a61255505e40768f20739df4d6e3f8f59dda8358d |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2024-09-30 | 4.318 | 3.667 | -0.651 | -0.165 | 0.138 | -0.789 |
| 2024-12-31 | 5.019 | 3.617 | -1.402 | -0.866 | 0.071 | -1.473 |
| 2025-03-31 | 5.685 | 3.519 | -2.166 | -1.532 | 0.074 | -2.240 |
| 2025-06-30 | 4.839 | 3.431 | -1.408 | -0.686 | -0.148 | -1.261 |
| 2025-09-30 | 6.063 | 3.336 | -2.727 | -1.910 | 0.009 | -2.736 |
| 2025-12-31 | 5.788 | 3.256 | -2.532 | -1.635 | -0.105 | -2.427 |
| 2026-03-31 | 7.133 | 3.145 | -3.988 | -2.980 | -0.250 | -3.737 |
| 2026-06-30 | 7.425 | 3.054 | -4.371 | -3.272 | -0.729 | -3.642 |
| 2026-09-30 | 6.624 | 2.957 | -3.667 | -2.471 | -0.709 | -2.957 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 2.546 | 1.724 | -2.546 | -1.724 | 41.01 | 27.23 |
| NII | 0.248 | 0.314 | -0.183 | -0.144 | 6.62 | 8.67 |
| NNI | 2.363 | 1.580 | -2.363 | -1.580 | n/a | n/a |
| NIR | 3.273 | 3.109 | -3.273 | -3.109 | 21.11 | 19.99 |
| NIE | 0.911 | 1.529 | -0.911 | -1.529 | 6.97 | 11.78 |
| II | 2.684 | 1.178 | -2.630 | -0.968 | 16.42 | 7.24 |
| IE | 2.485 | 0.955 | -2.447 | -0.824 | 19.60 | 7.58 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 29.98 | Actual 52.89 | Error -22.91 (-43.3% of actual) | Repeat-last error -15.52

Signed contribution to cumulative PPNR error (forecast minus actual): NII -1.65, NIR_minus_NIE -21.26, NIR -29.46, minus_NIE 8.20, II -23.67, minus_IE 22.03, check_sum_NII_plus_NNI -22.91, repeat_last_NII -1.30, repeat_last_NIR_minus_NIE -14.22

Quarters where model |error| < repeat-last |error|: 0 of 9

## Identity / consistency notes

- cumulative PPNR matches pinned value (29.982235038)
