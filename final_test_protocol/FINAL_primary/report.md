# FINAL TEST (PRIMARY) -- sealed period 2024Q3-2026Q3

Origin 2024-06-30 | model `GDP, credit and labor vintages` | role primary | forecast SHA-256 `0ef10b368c0bdb50338814c4880571d7fb581b89610861111d00b1f6dcdc63fd`

## Verdict: NOT ACCEPTED (failed: (a), (b), (c))

| Criterion | Result | Detail |
|---|---|---|
| (a) PPNR MAPE < repeat-last | FAIL | model 40.328% vs repeat-last 27.233% |
| (b) mean |PPNR error| bn/qtr < repeat-last | FAIL | model 2.5179 vs repeat-last 1.7241 |
| (c) cumulative PPNR inside pre-computed 80% range | FAIL | actual 52.89 in [22.13, 38.34]? False; range point 30.2325 == forecast cumulative 30.2325 |
| (d) accounting identity in forecast file | PASS | cumulative PPNR matches pinned value (30.232452698) |
| (e) forecast file hash == expected | PASS | computed 0ef10b368c0bdb50338814c4880571d7fb581b89610861111d00b1f6dcdc63fd |

## PPNR, USD bn per quarter

| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |
|---|---|---|---|---|---|---|
| 2024-09-30 | 4.318 | 3.840 | -0.478 | -0.165 | 0.311 | -0.789 |
| 2024-12-31 | 5.019 | 3.692 | -1.327 | -0.866 | 0.146 | -1.473 |
| 2025-03-31 | 5.685 | 3.597 | -2.088 | -1.532 | 0.153 | -2.240 |
| 2025-06-30 | 4.839 | 3.475 | -1.364 | -0.686 | -0.103 | -1.261 |
| 2025-09-30 | 6.063 | 3.360 | -2.703 | -1.910 | 0.034 | -2.736 |
| 2025-12-31 | 5.788 | 3.255 | -2.533 | -1.635 | -0.106 | -2.427 |
| 2026-03-31 | 7.133 | 3.121 | -4.012 | -2.980 | -0.275 | -3.737 |
| 2026-06-30 | 7.425 | 3.006 | -4.419 | -3.272 | -0.777 | -3.642 |
| 2026-09-30 | 6.624 | 2.886 | -3.738 | -2.471 | -0.781 | -2.957 |

## Components (model vs repeat-last at origin)

| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |
|---|---|---|---|---|---|---|
| PPNR | 2.518 | 1.724 | -2.518 | -1.724 | 40.33 | 27.23 |
| NII | 0.298 | 0.314 | -0.155 | -0.144 | 8.17 | 8.67 |
| NNI | 2.363 | 1.580 | -2.363 | -1.580 | n/a | n/a |
| NIR | 3.273 | 3.109 | -3.273 | -3.109 | 21.11 | 19.99 |
| NIE | 0.911 | 1.529 | -0.911 | -1.529 | 6.97 | 11.78 |
| II | 2.679 | 1.178 | -2.617 | -0.968 | 16.38 | 7.24 |
| IE | 2.491 | 0.955 | -2.461 | -0.824 | 19.65 | 7.58 |

## Cumulative 9-quarter PPNR (USD bn)

Forecast 30.23 | Actual 52.89 | Error -22.66 (-42.8% of actual) | Repeat-last error -15.52

Signed contribution to cumulative PPNR error (forecast minus actual): NII -1.40, NIR_minus_NIE -21.26, NIR -29.46, minus_NIE 8.20, II -23.55, minus_IE 22.15, check_sum_NII_plus_NNI -22.66, repeat_last_NII -1.30, repeat_last_NIR_minus_NIE -14.22

Quarters where model |error| < repeat-last |error|: 0 of 9

## Identity / consistency notes

- cumulative PPNR matches pinned value (30.232452698)
