# Lagged Hamilton gap in the non-interest-income block: reconstruction and test

Pre-registration: `PREREGISTRATION.md` (written before any candidate was computed). Training evidence (sections 1–5) was fixed before the informational run. Section 6 is **informational only: the 2024 Q3 – 2026 Q3 test period was already spent**.

## 1. Numbers first

**Model that ran.** Frozen NIR equation of `forecast_nir_from_gdp` (32-quarter window, as-of ALFRED controls, equity future = 0), with the GDP term replaced by a Hamilton (2018) gap (h = 8, p = 4) on the origin's own GDP vintage. Specs: no gap (S0); lag 1–4 quarters before the target (S1–S4); distributed-lag average of lags 1–4 (S5). Benchmark: frozen model F, i.e. the GDP-gap average of the 2%-gap and Hamilton equations, which is the existing NIR slot.

**Training, 20 origins (2017 Q2 – 2022 Q1), leads 1–9.** Units: NIR MAE in USD bn per quarter.

| Specification | NIR MAE | vs no gap: diff [95% origin bootstrap] | origins better / worse vs no gap | vs frozen F: diff [bootstrap] | origins better / worse vs F |
|---|---|---|---|---|---|
| S0 no gap | 1.374 | – | – | +0.196 | 3 / 17 |
| **S1 lag 1 (= frozen model's Hamilton equation)** | **1.249** | **−0.126 [−0.227, −0.042]** | **14 / 6** | **+0.070 [0.007, 0.136]** | **6 / 14** |
| S2 lag 2 | 1.741 | +0.367 [−0.114, 1.227] | 11 / 9 | +0.563 [0.088, 1.400] | 4 / 16 |
| S3 lag 3 | 1.720 | +0.346 [0.012, 0.888] | 9 / 11 | +0.542 [0.197, 1.080] | 5 / 15 |
| S4 lag 4 | 1.591 | +0.217 [0.001, 0.500] | 8 / 12 | +0.413 [0.196, 0.682] | 4 / 16 |
| S5 distributed lag 1–4 | 1.778 | +0.403 [−0.067, 1.092] | 9 / 11 | +0.599 [0.163, 1.256] | 6 / 14 |
| **F: frozen NIR slot (GDP-gap average)** | **1.178** | −0.196 [−0.303, −0.097] | 17 / 3 | – | – |
| Diagnostic: 2%-gap equation alone (not pre-registered) | 1.175 | −0.199 | 12 / 8 | F − 2%-only: +0.003 | 11 / 9 |
| Repeat-last NIR | 1.603 | +0.228 [0.053, 0.398] | 4 / 16 | +0.424 [0.235, 0.616] | 1 / 19 |

**PPNR effect when the candidate is plugged into the frozen NIR slot** (PPNR = II − IE + NIR − NIE, with the frozen cost algebra; training, leads 1–9).

| Specification | PPNR MAE (USD bn/qtr) | PPNR MAPE | MAE vs F: diff [bootstrap] | origins better vs F |
|---|---|---|---|---|
| **F (frozen)** | **0.690** | **19.16%** | – | – |
| S0 no gap | 0.802 | 21.20% | +0.112 [0.031, 0.203] | 5 / 15 |
| **S1 lag 1** | **0.722** | **19.32%** | **+0.031 [−0.014, 0.079]** | **7 / 13** |
| S2 lag 2 | 1.148 | 31.30% | +0.458 | 6 / 14 |
| S3 lag 3 | 1.126 | 31.10% | +0.436 | 6 / 14 |
| S4 lag 4 | 0.995 | 27.60% | +0.304 | 5 / 15 |
| S5 distributed lag | 1.177 | 32.63% | +0.486 | 8 / 12 |

The F row reproduces the saved training score (0.690386 bn; 19.1557%) to rounding.

**Ratio targets** (MAE in basis points of quarter-end total assets, leads 1–9; no-gap baseline in parentheses).

| Target | No gap | Lag 1 | Lag 1 origins better / worse | DL (S5) |
|---|---|---|---|---|
| NIR / TA | 7.84 | 8.57 | 9 / 11 | 13.55 |
| A220 (trading) / TA | 8.93 | 9.46 | 9 / 11 | 10.47 |
| C888 (investment banking & advisory fees) / TA | 6.04 | 7.11 | 12 / 8 | 8.57 |
| C886 (brokerage) / TA | 1.18 | 1.59 | 9 / 11 | 2.58 |

Dollar MAE with realized assets (oracle, labelled), lag 1 vs no gap: NIR/TA 0.902 vs 0.816; A220 1.002 vs 0.940; C888 0.797 vs 0.671; C886 0.174 vs 0.125 (USD bn per quarter). The gap makes the line equations worse on average.

**Decision rule (pre-registered, section 7 of the prereg).** Best-by-rule X = S1, the lowest all-origin NIR MAE among S1–S5.

| Rule | Result | Pass |
|---|---|---|
| R1: NIR MAE below no gap | −0.126 | yes |
| R2: ≥ 13 of 20 origins better than no gap | 14 | yes |
| R3: PPNR MAE below frozen F | +0.031 (7 of 20 origins better) | **no** |
| R4: better in ≥ 2 regime groups, worse in ≤ 1 | 6 eligible groups, 6 better, 0 worse (see section 3 caveat) | yes, weakly |
| R5: better in both lead blocks 1–4 and 5–9 | −0.151 and −0.106 | yes |

**Verdict on training evidence: the lagged gap does not belong in the 2024 Q2 model as an addition to F.** It beats no gap, but the frozen model already contains that same Hamilton equation, and averaging it with the 2%-gap equation is what does the work. R3 fails.

**Informational test (section 6).** Best-by-rule X = S1 run once from 2024 Q2. It is slightly worse than F on the spent test period (PPNR MAPE 40.86% vs 40.33%) and worse than the no-gap model on NIR. Both models under-forecast cumulative NIR by about $30bn. Not a clean test; not a basis for selection.

## 2. Method and validation

- **Gap** (`hamilton_gap_lib.R::gap_series`): the Hamilton block of `gdp_driver()`, applied to each origin's own vintage (no revisions). The gap at quarter t uses coefficients estimated on quarters before t. Quarters after the vintage are projected by the frozen AR(2) on GDP growth; **realized GDP after the origin is never used**.
- **Lag convention:** lag k for target quarter t is the gap at t − k. Lag 1 is the gap the frozen model uses for its Hamilton equation.
- **Validation** (`validation_output.txt`, `validate_replication.R`), all 20 origins:
  - F's NIR and PPNR match `alfred_control_forecasts.csv`: max difference 5e−14.
  - My lag-1 equation matches the frozen model's Hamilton-only forecast exactly (difference 0). So lag 1 is the Hamilton equation already inside F.
  - The PPNR identity holds in the training file (max residual 2e−15).
  - Total assets in `ms_lines_quarterly` and `Morgan_Stanley_Balance_Sheet.csv` agree exactly (max difference 0), so the ratio denominators are consistent.
- **Plug-in algebra.** Only the cost term depends on NIR (NIE = .75·compact + .25·[share·(NIR+n) + other·inflation]), so PPNR_c = PPNR_F + (1 − .25·share)·(NIR_c − NIR_F). Checked term by term against `origin_model.R::precompute`; not re-run through a modified copy.

## 3. Regimes (training, NIR MAE vs no gap, leads 1–9; PPNR MAE vs F)

Definitions are fixed at the origin (prereg section 6). Groups with fewer than four origins have no verdict.

| Regime | Origins (n) | Lag 1 − no gap, NIR (better/worse) | Lag 1 − F, PPNR (better/worse) |
|---|---|---|---|
| Rate falling (3M down > 0.5 pp over 4 quarters) | 2019 Q4 – 2021 Q1 (6) | −0.227 (6 / 0) | +0.060 (1 / 5) |
| Rate stable | (6) | −0.183 (5 / 1) | +0.036 (2 / 4) |
| Rate rising (> +0.5 pp) | (8) | −0.006 (3 / 5) | +0.005 (4 / 4) |
| Equity up (trailing 4q ≥ 0) | (18) | −0.120 (12 / 6) | +0.018 (7 / 11) |
| Equity down | 2 origins, no verdict | −0.175 (2 / 0) | +0.145 (0 / 2) |
| Gap at origin negative | 2017 Q3, 2020 Q2 – 2021 Q4 (8) | −0.133 (6 / 2) | −0.025 (4 / 4) |
| Gap at origin positive | (12) | −0.121 (8 / 4) | +0.069 (3 / 9) |

**Caveat on "more than one regime".** The NIR gain is negative in every eligible group, but the groups overlap heavily. The falling-rate group is exactly the six pandemic-era origins. Most of the negative-gap group is 2020 Q2 – 2021 Q4. The rising-rate group is a tie. Against F, the gap never clearly beats the frozen model in any group. So there is evidence of a gain over no gap across regimes, but it is essentially one episode-type plus a small pre-2020 sample, not an independent regime check.

## 4. Reconciliation with the other session's claims

Reconciliation numbers come from `reconciliation_checks.csv`, computed from the saved forecasts (no new specifications).

| Claim (other session) | Their figure | What we get on training data | Status |
|---|---|---|---|
| C1: lagged Hamilton gap cut four-quarter NIR MAE | −35% | Lag 1 vs no gap at lead 4: **−9.9%** (10 of 20 origins better). Lag 1 vs F at lead 4: about +4%. | Direction reproduced vs no gap; magnitude not. Not better than F. |
| C2: distributed gap cut four-quarter investment-banking MAE | −33% | DL on C888 at lead 4: **+7.0%** (12 of 20 origins better, mean worse; spikes). Lag 1 on C888 at lead 4: −9.1% (13 of 20). | **Not reproduced.** The DL version is worse. |
| C3: recent MAPE 9.27% → 8.84% over 36 forecasts from 8 quarters | −0.43 pp | Not testable on training. The eight target quarters lie in 2024 Q3 – 2026 Q3, which is the spent test period. | **Cannot reproduce; contaminated period.** |
| C4: standalone gap reduced four-quarter NIR error in both target eras and on recent origins | yes | Lead 4, lag 1 vs no gap: 2017 Q2 – 2020 Q3 (14 origins) −9.8% (6 of 14 better); 2020 Q4 – 2022 Q1 (6) −10.1% (4 of 6). All leads, vs F: +7.2% (2017 Q2 – 2020 Q3) and +2.2% (2020 Q4 – 2022 Q1). | Partly: beats no gap in both eras, with weak origin counts at lead 4. Not beyond F. |

**Likely cause of the gap between claims and our numbers.** Their "lagged" gap is not defined in the text. For leads beyond the lag, a lagged Hamilton gap needs GDP after the origin. In our design that is projected; if the other session used realized GDP there, that would be look-ahead. We cannot confirm this from the text. C3 uses the spent test window, so it is contaminated by construction.

## 5. Mechanism: why lags 2–4 and DL fail, and what that says about lag 1

- The Hamilton filter (h = 8) puts large weight on lag 8 (≈ +1.6 at the 2022 Q1 origin). So a shock 8 quarters back moves today's gap.
- **Pandemic spike.** The historical gap at 2020 Q2 is −11.8 (log points × 100, from the 2020 Q3 origin's newest vintage quarter). Eight quarters later, at 2022 Q2, the projected gap is +17.9. That is the 2020 Q2 trough entering through the lag-8 term, not a forecast of activity.
- At the 2022 Q1 origin, the projected lag-1 gap is 2.97, 17.9, 2.58, 0.47, 3.76, 1.49, 2.20, 0.73, 1.62 for leads 1–9 (`diagnose_projection.R`, `diagnose_lags.R`). Lags 2–4 and DL pull these spikes into different leads. That explains why their long-lead errors blow up (NIR MAE at leads 5–9 is 1.7–2.9 bn for lags 2–4 and DL, vs about 1.5 bn for no gap).
- Lag 1 is the least exposed (it is the gap that enters the frozen model), but it is still the spike at lead 2 that drives its forecast drop at the 2022 Q1 origin.

## 6. Informational test — test period already spent

**INFORMATIONAL — test period already spent.** Best-by-rule X = S1, run once from origin 2024 Q2 and scored on `test_y9c_outcomes_2024Q3_2026Q3.csv`. Nothing was changed after seeing the result. Validation: frozen F's test forecasts match the saved file (max difference 4e−14), and its PPNR MAPE of 40.33% matches the final-test record. The test file has no line items, so ratio specs are not scored here.

| Model (informational) | NIR forecast Σ 9 quarters (bn) | Actual Σ | NIR MAE per quarter | PPNR Σ forecast | PPNR actual Σ | PPNR MAE per quarter | PPNR MAPE |
|---|---|---|---|---|---|---|---|
| F (frozen, GDP-gap average) | 104.25 | 133.72 | 3.273 | 30.23 | 52.89 | 2.518 | 40.33% |
| X = S1 lag 1 (best-by-rule) | 103.93 | 133.72 | 3.310 | 29.94 | 52.89 | 2.550 | 40.86% |
| S0 no gap | 103.57 | 133.72 | 3.350 | 29.62 | 52.89 | 2.586 | 41.46% |
| Repeat-last NIR (PPNR via frozen cost algebra) | 105.73 | 133.72 | 3.109 | 31.55 | 52.89 | 2.372 | 37.76% |

The repeat-last row is not the protocol's own benchmark, which carries PPNR forward flat and scored 27.2% in the 2026-11-26 final test. We did not recompute that benchmark here.

Reading: the shortfall is on the NIR side, consistent with the earlier final test. The best-by-rule spec does not change it. Equity future returns are set to zero, which probably contributes; not tested here.

## 7. Limitations

1. Twenty origins overlap heavily (28 distinct target quarters). Origin counts and bootstrap intervals are not independent-sample evidence, and the bootstrap understates dependence.
2. Gaps beyond the vintage are AR(2) projections. Their information content is mostly GDP trend extrapolation, and their spikes come from the 2020 shock (section 5).
3. Equity future returns are zero (the frozen convention), so the equity channel is not forecast and the equity regime cannot be used forward.
4. Ratio-target dollar results use realized assets (oracle). They isolate the ratio equation and are optimistic.
5. Regime groups overlap heavily. The falling-rate and negative-gap groups are mostly 2020–2021, so they are not independent regimes.
6. The other session's exact lag definition and GDP treatment are not available. Reconciliation is partial by construction.
7. Only the lag-1 result has been tested on the spent period, and only informationally. Lags 2–4 and DL were not run on the test period: the rule chose S1.
8. The test window is a single rate episode with nine serially dependent quarters, and it is spent. No conclusion about the model can rest on it.

## 8. Decision question

Given that the frozen 2024 Q2 model already contains the lag-1 Hamilton equation, and that this equation adds nothing over the 2%-gap equation it is averaged with, should the 2024 Q2 model keep the NIR slot F unchanged and close the "add a Hamilton gap" idea? Or should I pre-register one different gap design (origin-known lags with no GDP projection) for a training-only test before anything else?

## Files

In `research_regimes_20261126/hamilton_gap/`:
- Pre-registration: `PREREGISTRATION.md`.
- Scripts: `hamilton_gap_lib.R` (library, also sets the working directory to the project root), `validate_replication.R`, `run_training.R`, `run_informational.R`, `reconcile_numbers.R`, `diagnose_lags.R`, `diagnose_projection.R`, `diagnostic_2pct_equation.R`.
- Outputs: `gap_series_by_origin.csv`, `scores_training.csv`, `scores_by_regime.csv`, `informational_test.csv`, `forecasts_training_long.csv`, `regime_variables_by_origin.csv`, `decision_rule_check.csv`, `reconciliation_checks.csv`, `diagnostic_2pct_equation.csv`.
- Logs: `validation_output.txt`, `training_run_output.txt`, `reconcile_numbers_output.txt`.

Read-only inputs: the files in the prereg section 0.2. No existing file was modified, and nothing was committed.
