# P1.2 decision — Wealth Management fee engine (training pass)

Date: 2026-11-27. Governing document: `PREREGISTRATION.md` (written before any score; script hash in `sha256_freeze_before_training.txt`).

## Verdict under the frozen rule

**FAIL → candidate A is not promoted and is not adopted.** Retain the benchmark. The informational file (`informational/`) carries zero selection weight and does not change this decision.

- Candidate A (fee engine, point path, zero future equity return) fails all three conditions of §9 on the primary h1 sample (17 cells). Its MAE is 11% above repeat-last and 2.1× the last-assets × last-yield control.
- The strongest comparator in the sample is the **last-assets × last-effective-yield control (CTRL)**, not repeat-last or seasonal as the §9 FAIL wording says. That wording slip is recorded under Deviations. It does not change the outcome, because A fails against every comparator.

## Model that ran

- `wm_fee_engine_v1.0` (`scripts/wm_fee_engine.py`, stdlib Python 3.9, deterministic, `-I` isolated). Post-processing: `scripts/summarise_training.py`.
- Series: primary (fee-asset WM revenue, warm-up and Q4 gap-fill from the fee-bridge file, 9 labels filled; 21 overlapping rows matched exactly). Sensitivity S1 (fee-asset values only) ran too.
- Issue clock: origin quarter's 10-Q/10-K filing date (filing-cutoff next-quarter estimate). Only this clock is implemented.
- Equity proxy: NASDAQCOM. SP500 starts 2016-11-28 and does not cover the origin span.
- Training firewall: fee CSVs read up to the first `after_2024Q2 = TRUE` row, which is not parsed; targets through 2024 Q2 only.

## Results — primary series, training sample (USD bn per quarter; forecast minus actual)

**H1 complete case (17 cells, 17 target quarters, 6 target years, 2019 Q2–2024 Q2)**

| model | MAE | MAPE | bias | RMSE | R² vs repeat-last |
|---|---:|---:|---:|---:|---:|
| **A — fee engine (candidate)** | **0.156** | 4.7% | +0.155 | 0.194 | **−0.47** |
| B — lagged equity (challenger) | 0.164 | 5.0% | +0.151 | 0.197 | −0.51 |
| C — advisory-rate numerator (challenger) | 0.576 | 17.4% | −0.576 | 0.584 | −12.3 |
| Repeat-last (same clock) | 0.140 | 4.3% | −0.070 | 0.160 | 0 |
| Seasonal repeat | 0.381 | 10.7% | −0.272 | 0.553 | −10.9 |
| **Last-assets × last-yield control** | **0.073** | 2.2% | −0.020 | 0.092 | **+0.67** |

**Paired target-block intervals, A minus comparator (MAE, USD bn; 95%; 6 year-blocks; 10,000 draws)**

| comparator | point | 95% interval |
|---|---:|---|
| repeat-last | +0.015 | [−0.085, +0.110] |
| seasonal | −0.226 | [−0.597, +0.016] |
| control | +0.083 | [+0.024, +0.139] |
| B | −0.008 | [−0.030, +0.006] |
| C | −0.420 | [−0.508, −0.323] |

**Rule checks (§9)**

| condition | result | status |
|---|---|---|
| sample: ≥12 quarters and ≥4 years | 17 quarters, 6 years | met |
| MAE ≤ 0.95 × min(repeat-last, seasonal) | ratio 1.11 | fail |
| MAE ≤ 0.95 × control | ratio 2.14 | fail |
| R² vs repeat-last > 0 | −0.47 | fail |
| robust to omitting each target year | fails in all six omissions | fail |

**All-cell sample by lead (A, RL-same, SN, CTRL where available; descriptive)**

| lead | cells | A MAE (R²) | RL-same MAE | SN MAE | CTRL MAE (R²) | RL-roll MAE (later information, descriptive) |
|---:|---:|---|---:|---:|---|---:|
| 1 | 17 | 0.156 (−0.47) | 0.140 | 0.381 | 0.073 (+0.67) | 0.140 |
| 4 | 17 | 0.335 (+0.07) | 0.335 | 0.335 | 0.316 (+0.12) | 0.142 |
| 9 | 11 | 0.419 (+0.60) | 0.591 | 0.997 | 0.536 (+0.08) | 0.140 |
| all | 132 | 0.345 (+0.23) | 0.352 | 0.493 | 0.331 (+0.07) | 0.137 |

Equal-origin and equal-target weighting over all 132 cells (20 origins and 20 targets) gives the same order: A 0.307 and 0.361, CTRL 0.308 and 0.313, repeat-last 0.340 and 0.335, seasonal 0.475 and 0.451.

**Directions** (zero actual moves excluded; descriptive)
- H1: A 12/17 (71%); majority sign 11/17 (65%); seasonal sign 7/16 (44%). 17 distinct target quarters.
- All cells: A 95/132 (72%); majority 95/132 (72%); seasonal 59/120 (49%).
- Path origins (2021 Q1–2022 Q1): A 21/45 (47%).
- The directional score is not a promotion criterion. The forecast levels are too biased to convert into a usable dollar path.

**Components (H1)**
- Asset path: MAPE 4.1% for the forecast balance at target against the observed balance.
- Yield: the 8-quarter median has MAPE 5.8%. The last matched yield has 2.4%. The median is the main source of error. Its window includes the 2014–15 fee-bridge quarters (about 1.07–1.10%), and the effective yield fell to about 0.8% by 2023.

**Eras (H1, MAE)**: A pre-close 0.127 (n=4), post-close 0.164 (n=13). Repeat-last 0.184 and 0.127. Control 0.089 and 0.068.

**Sensitivity S1 (fee-asset values only, no warm-up or gap-fill):** 9 H1 cells, 9 distinct target quarters. The sufficiency condition fails, so the outcome is **INCONCLUSIVE**. Its numbers are not interpreted.

## What this does and does not show

- The engine as preregistered does not beat repeat-last or the control on h1. Its errors are a level bias of about +0.15 $bn per quarter, driven by the yield median lagging a declining yield.
- The control, which scales last quarter's revenue by asset growth, is the best same-clock forecast in this sample at h1, h4 and h9. Within this training window the simplest benchmark is the strongest. (The rolling repeat-last comparator uses later information and is excluded from this ranking.)
- The fee engine is not promoted for P1.1 or P1.3. The PPNR integration of a fee term is not tested here.
- The forecasts are filing-cutoff estimates. The target quarter has started by the issue date, and that lag is labelled in every row.

## Deviations (also see `RUN_LOG.md`)

1. **Exposure before registration.** A header inspection printed the nine 2024 Q3–2026 Q3 fee rows. The break compared against "2024Q2", but the file labels quarters "2024 Q2" with a space, so it never fired. The rows were not used. The informational period is therefore not a clean holdout (PREREGISTRATION §0).
2. **Sample size.** The h1 sample has 17 cells, fewer than my pre-run estimate of about 19. Three Q1 targets (2019 Q1, 2020 Q1, 2021 Q1) have no repeat-last because the Q4 origin lacks WM revenue. That follows from the rule and is not a bug.
3. **Path expectation was wrong.** PREREGISTRATION §8 expected "very few" complete paths, since the seasonal benchmark had no earlier Q4 2021 value. The rule actually finds Q4 2014, so five complete path origins (2021 Q1–2022 Q1; 45 cells) exist. The seasonal reference age is reported as descriptive strata.
4. **FAIL wording.** §9 says "retain the benchmark (RL-same or SN, whichever is better)". The strongest comparator here is CTRL. I read the rule as retaining the best comparator, which is CTRL. No threshold was changed.
5. **Warm-up and gap-fill from the fee-bridge file**, as §2 allows. Sensitivity S1 gives the fee-asset-only result.
6. **Y-9C target.** The shared protocol asks for regulatory targets. P1.2 names SEC WM revenue as its own target, so the component was scored on that target. Its PPNR qualification is not claimed.
7. **Clock.** Only the filing-cutoff clock is implemented, not the literal quarter-end clock.

## Limitations

- Low power: 17 cells, 6 year-blocks. Every interval against repeat-last spans zero.
- The seasonal benchmark can point to years-old values. In the H1 sample, one cell uses a reference older than 8 quarters; the all-cell sample has 20 such cells.
- The aggregate flow measure may not be definitionally stable across the 2025 Q3 disclosure change. Training uses 2014–2024 Q2 only.
- The flow median and the equity regression ignore the market. The equity coefficient in candidate B adds nothing measurable.
- Public-by dates are proxied by the filing date. First-public dates are unverified.
- Comparability of 2014–15 fee-bridge WM revenue with the later segment definition is unverified. The yield median depends on it.

## Decision question

Should I keep the last-assets × last-yield control as the WM revenue benchmark for the next PPNR components, given it is the strongest forecast here? Or should I register a new variant with a post-2018 yield window and no 2014–15 fill, to test whether the engine fails because of the warm-up? A new variant would need its own preregistration, and the same training period would be used again.
