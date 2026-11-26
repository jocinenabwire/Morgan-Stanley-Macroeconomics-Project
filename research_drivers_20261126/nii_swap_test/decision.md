# Decision: Variant S (NII ensemble D swapped into the frozen candidate)

Pre-registration: `PREREGISTRATION.md` (written before scoring). Script: `run_nii_swap.R`. Training data only, 2009 Q1 to 2024 Q2, 20 origins (2017 Q2 to 2022 Q1).

## Outcome: the frozen candidate stays

Variant S fails all three rules. Rules were applied mechanically with the saved, unrounded frozen values. The rounded thresholds give the same result.

| Rule | Variant S | Frozen (saved) | Test | Pass |
|---|---|---|---|---|
| 1. All-20 PPNR MAE (bn) | 0.703830 | 0.690386 | < | no |
| 2. All-20 PPNR MAPE (%) | 20.4714 | 19.1557 | < | no |
| 3. Later-seven Q7-9 PPNR MAPE (%) | 24.6229 | 20.4861 | <= | no |

## Scores (training, 20 origins)

PPNR, USD bn (MAE, RMSE, bias) and MAPE (%):

| Scope | Variant S | Frozen | Repeat-last |
|---|---|---|---|
| All-20, h1-9 | 0.7038 / 0.8476 / -0.031 / 20.47 | 0.6904 / 0.8712 / -0.250 / 19.16 | 1.0185 / 1.2749 / -0.157 / 28.69 |
| All-20, h1-4 | 0.6826 / 0.8500 / -0.193 / 19.41 | 0.7023 / 0.8814 / -0.312 / 19.53 | 0.7511 / 0.9645 / -0.099 / 21.91 |
| All-20, h5-9 | 0.7208 / 0.8456 / +0.098 / 21.32 | 0.6808 / 0.8630 / -0.201 / 18.86 | 1.2324 / 1.4770 / -0.204 / 34.11 |
| All-20, Q7-9 | 0.7725 / 0.8819 / +0.149 / 22.76 | 0.7142 / 0.8850 / -0.189 / 19.74 | 1.2940 / 1.5547 / -0.240 / 36.03 |
| Later-seven, h1-9 | 0.7672 / 0.9013 / -0.209 / 20.52 | 0.7657 / 0.9307 / -0.447 / 19.30 | 1.1064 / 1.3135 / +0.751 / 34.20 |
| Later-seven, Q7-9 | 0.7322 / 0.8494 / +0.197 / 24.62 | 0.6601 / 0.8216 / -0.178 / 20.49 | 1.2928 / 1.5603 / +1.288 / 46.67 |

NII, USD bn (MAE, RMSE, bias): ensemble D 0.2594 / 0.3149 / -0.012; damped margin (frozen) 0.3269 / 0.4090 / -0.230; repeat-last 0.3683 / 0.4594 / -0.287.

Paired by origin, all-20 h1-9 (origin-level MAE, 20 origins):
- Variant S vs frozen: mean difference +0.013 bn; S lower in 9 of 20; t = +0.51 (not significant).
- Variant S vs repeat-last: mean difference -0.315 bn; S lower in 13 of 20; t = -3.45 (significant at 5%).
- Frozen vs repeat-last: mean difference -0.328 bn; frozen lower in 17 of 20; t = -3.78.
- Origin-level PPNR MAPE, Variant S vs frozen: mean difference +1.32 pp; S lower in 6 of 20; t = +1.75.
- NII, D vs damped margin: lower in 14 of 20; t = -1.99 (not significant). D vs repeat-last NII: lower in 14 of 20; t = -2.71 (significant).

## Reading the result

- The NII swap does what it was built to do: NII MAE falls from 0.327 to 0.259 bn, and the all-20 PPNR bias falls from -0.250 to -0.031 bn.
- The gain is horizon-specific. Variant S has lower PPNR MAE at h1-4 (0.683 vs 0.702) and higher MAE at h5-9 (0.721 vs 0.681) and at Q7-9 (0.773 vs 0.714).
- PPNR RMSE also improves (0.871 to 0.848 bn). MAE and MAPE do not. The rule is MAE/MAPE-based, so the swap fails.
- The MAE increase is not explained by the simple cancellation mechanism I tested. The NII errors of D are nearly uncorrelated with the frozen NNI-implied errors (corr -0.006). The damped margin's errors show a small negative correlation (-0.07). The component summary is in `diagnostic_error_components.csv`. I did not identify the full mechanism; this is descriptive.

## Final-origin frozen forecast (written whichever way the decision goes)

Source: the "GDP, credit and labor vintages" rows of `frozen_macro_vintage_forecasts_2024Q2.csv`, with Δ = D (estimated at 2024 Q2) minus the archived damped NII.

- Frozen cumulative PPNR, 2024 Q3 to 2026 Q3: 30.2325 bn (archived 30.2324527; check passed).
- Variant S cumulative PPNR: 29.9822 bn (change -0.2502 bn). Cumulative NII: 29.1315 bn vs 29.3817 bn frozen.
- Empirical 80% range for Variant S cumulative PPNR (Checkpoint 21 method, 20 calibration paths): 24.46 to 35.50 bn.
- The same method rebuilt for the frozen candidate reproduces the archived 22.13 to 38.34 bn exactly (max diff 4.6e-14 bn).

Files: `frozen_variant_S_forecasts_2024Q2.csv`, `frozen_variant_S_totals_2024Q2.csv`, `variant_S_empirical_range_2024Q2.csv`, `frozen_range_rebuilt_2024Q2.csv`, `frozen_sha256.txt`.

## Caveats

- Variant S applies a declared Δ split (half to II, half to IE). It leaves PPNR unchanged, so no PPNR metric depends on the split.
- D forecasts its own rate path. The frozen candidate uses the archived SPF path. This is inherited from the prior test and is not corrected. Part of the 2024 Q3 NII gap (about -0.17 bn) is probably this difference.
- The empirical bands use 20 overlapping calibration paths. They are descriptive, not guaranteed coverage.
- Paired t-tests are uncorrected. The NII and PPNR comparisons are one pre-registered variant, not a search.
