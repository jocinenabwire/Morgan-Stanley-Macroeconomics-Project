# P1.1 — Filing-based PPNR control: pre-registration

Written 2026-11-27, before any score for this brief was computed. Brief: `research_regimes_20261126/chatgpt_models_audit/rebuild_plan.md` §P1.1 and "Shared protocol". Model version: **P1.1-RR-v1.0** (transparent operating run-rate control). Candidate C2 is added per the requester's instruction and scored under the same rule.

## 0. What is and is not being tested

- The external model's code bundle is not in the workspace. This is therefore **not** a reproduction of the external filing model. P1.1 is the transparent run-rate control that the brief specifies when no bundle is supplied. Any exact-reproduction claim is out of scope.
- The SEC fee and banking series (P0.2) are not used. No P0.2 issue dates exist, and the brief allows them only with the external bundle's definitions.
- The P1.2 NIR bridge (the "separate candidate" in P1.1) is **not** run. It depends on P1.2, which has not qualified.
- Model ID: this run was executed by Claude Haiku 5.5 (claude-haiku-5-5) at the brief's high-effort setting, as a single agent without subagents.

## 1. Inputs (exact)

| Use | File | Rows used | Notes |
|---|---|---|---|
| Y-9C gross lines, ranking and origin history | `data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv` | all 62 rows, 2009-03-31 to 2024-06-30 | USD thousands; converted to USD bn (÷1e6). Loader asserts the last date is 2024-06-30. |
| Frozen F PPNR and component cells (ranking) | `research_regimes_20261126/model_2024Q2/k_test/cells_F_K_2017Q3_2024Q2.csv` | all 180 rows | Columns used: `PPNR_F`, `II`, `IE`, `NIR`, `NIE_F` (F forecasts) and `II_A`, `IE_A`, `NIR_A`, `NIE_A`, `PPNR_A` (actuals). Actuals are cross-checked against the training file. |
| Derived line-level cross-check | `research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv` | **first 63 lines only** (header + 2009Q1–2024Q2) | The full file contains 2024Q3–2026Q3 rows. The loader reads only the first 63 lines and checks that `II`, `IE`, `NIR`, `NIE` match the training file. |

**Locked until the decision is written and hashed (§9):** `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv`, `final_test_protocol/FINAL_*`, any `*informational*` file, `research_regimes_20261126/model_2024Q2/k_test/frozen_F_2024Q2.csv`, and `research_training_20261122/followup/frozen_forecasts_2024Q2.csv`. None of these is opened by the ranking stage.

**Not used:** `Morgan_Stanley_Balance_Sheet.csv`, the SEC fee/banking series, the peer panel (P0.1), and any file that contains post-2024Q2 values.

## 2. Origins, leads and targets

Quarters are indexed by calendar quarter-end. Origin o is the last observed quarter. Lead h targets quarter t = o + h.

- **D1 — primary ranking design (fixed path, nine leads).** Origins 2017Q2 … 2022Q1 (20 origins), leads 1–9, all targets ≤ 2024Q2. This gives **180 cells** and **28 distinct target quarters** (2017Q3–2024Q2). This is the grid on which F, C2 and all naive benchmarks are matched.
- **D2 — h1 rolling design (secondary).** Origins 2018Q3 … 2024Q1 (23 origins), lead 1, targets 2018Q4–2024Q2, per the shared protocol. F is available only for origins 2018Q3–2022Q1 (its lead-1 cells in the D1 grid). The **F-matched h1 subset is 15 origins** (targets 2018Q4–2022Q2). Origins 2022Q2–2024Q1 have **no F coverage**; they are reported as "F not covered", not as a comparison. D2 verdicts are descriptive only.

The 2024Q2 origin with leads 1–9 (targets 2024Q3–2026Q3) is the **fixed path**. Its forecasts are produced in the ranking stage from training data, and frozen to disk (`forecasts_2024Q2_origin_frozen.csv`) before any outcome is read. Its scoring is informational only (§9).

## 3. Cutoff and availability convention

- **Convention: reporting-quarter pseudo-real-time (RQPRT).** Origin o uses only Y-9C observations whose report date is ≤ o, and no market data.
- **Labelled as such.** The P0.2 issue-date bridge does not exist, so no calendar issue date is claimed. The `available_date` column is set to the origin quarter-end, with the label `RQPRT_origin_quarter_end (not an issue date)`. `issue_date_calendar` is NA for every row.
- The shared-protocol filing-cutoff variant (prior-quarter Y-9C first public date) is **not** run. The public date is unverified. This is the same convention as the F decision (`model_2024Q2/k_test/CUTOFF_LOG.md`).
- For lead 1, the target quarter may have started at the filing date. Under RQPRT this is not addressed; it is a stated limitation.

## 4. P1.1 formulas (exact)

For each gross line g ∈ {II, IE, NIR, NIE} (USD bn) and origin o with calendar quarter index:

1. **Seasonal mean** for target t with calendar quarter c(t): let s1 = the latest quarter ≤ o with calendar quarter c(t), and s2 = s1 − 4. Then SM_g(o,t) = ½·[y_g(s1) + y_g(s2)]. Both quarters lie in the 8-quarter window (o−7 … o). This is the mean of the two same-calendar-quarter observations in the window.
2. **Local level shift** Δ_g(o) = mean(y_g over o−3 … o) − mean(y_g over o−7 … o−4). Each line gets its own shift, using one common formula.
3. **Retention** φ_h = 0.5 for h ∈ {1,2,3,4}; φ_h = 0 for h ∈ {5,…,9}.
4. **Line forecast** ŷ_g(o,h) = SM_g(o,t) + φ_h · Δ_g(o).
5. **PPNR forecast** P̂PNR(o,h) = Ŷ_II − Ŷ_IE + Ŷ_NIR − Ŷ_NIE. The identity is enforced; PPNR is not forecast separately.

The window is eight quarters at every origin. No parameter is estimated, so no fitting occurs at any origin. The rule is the same at every lead. Only φ_h changes with lead.

**Reading of the brief.** "Relative to the recent same-quarter observation" is read as describing the retention schedule, with the base being the seasonal mean in step 4. The alternative reading, base = y_g(s1) + φ_h·Δ_g(o), is **not run**. It is raised as a decision question in the report. "Common" in "common local level shift" is read as "the same formula for every line", not as one shared number across lines.

## 5. Benchmarks and candidates (exact)

| Id | Definition | Lines | Design |
|---|---|---|---|
| **RL** | same-clock repeat-last: ŷ = y_o for every lead | all | D1, D2 |
| **SR** | seasonal repeat: ŷ = y(s1), the latest same-calendar-quarter observation ≤ o | all | D1, D2 |
| **RL-roll** | rolling repeat-last: ŷ = y_{t−1}, using later information. **Descriptive only.** | PPNR | D1 (leads ≥2) |
| **F** | frozen model F, PPNR_F and component cells from the K-test file (identical for F and K on II, IE, NIR) | all | D1, D2-matched |
| **P1.1** | candidate, §4 | all | D1, D2 |
| **C2** | 50/50 average of F's PPNR path and RL PPNR: ŷ = 0.5·PPNR_F + 0.5·PPNR_RL | PPNR only | D1 |
| **C2-s25 / C2-s75** | labelled sensitivities: 0.25·F + 0.75·RL, and 0.75·F + 0.25·RL | PPNR only | D1. **Not eligible for promotion.** |
| **MajSign** | direction benchmark: the sign of the most frequent PPNR quarterly change in the history up to o (ties → +), applied to every lead | direction only | D1 |

"Stronger matched naive" = min(MAE_RL, MAE_SR) on the same cells, for each line and for PPNR.

## 6. Metrics (exact)

For a set of cells with forecast ŷ, actual y, and benchmark b:

- **MAE** (USD bn/quarter) = mean |ŷ − y|
- **MAPE** (%) = 100 · mean |ŷ − y| / |y|
- **Bias** (USD bn) = mean (ŷ − y). Positive values mean over-forecasting.
- **RMSE** (USD bn) = √mean (ŷ − y)²
- **R² vs RL** = 1 − Σ(ŷ − y)² / Σ(y_RL − y)², over the same cells
- **Direction hit rate** = share of cells with sign(ŷ − y_o) = sign(y − y_o). A zero prediction (RL) counts as a miss. Also reports the number of distinct target quarters.
- **Weights:** pooled (every cell equal), **equal-origin** (mean of each origin's cell errors, then averaged over origins), and **equal-target** (mean over each target quarter's cells, then averaged over targets).
- **Cuts:** by lead (1–9), by component (II, IE, NIR, NIE, PPNR), and by era (E1 = targets 2017Q3–2019Q4; E2 = 2020Q1–2021Q4; E3 = 2022Q1–2024Q2).
- Net PPNR error = P̂PNR − PPNR; signed error and direction are reported pooled and by lead.

## 7. Promotion rule (applied to PPNR on D1, mechanically)

A candidate **passes the historical screen** only if all of the following hold on D1:

- **R1.** MAE_cand ≤ 0.95 × min(MAE_RL, MAE_SR).
- **R2.** MAE_cand ≤ 0.95 × MAE_F.
- **R3.** R²_RL > 0.
- **R4.** R1–R3 all still hold after omitting each target calendar year 2017, …, 2024, in turn. Each omission reruns every criterion on the remaining cells.
- **R5 (reported, not a gate).** Paired target-block 95% interval for the MAE difference (candidate − stronger naive) and (candidate − F). Blocks = target quarters. Statistic = mean over cells of (|e_cand| − |e_bench|). Percentile bootstrap over blocks, 10,000 replicates, seed **20261127**. The interval is published even with 28 blocks. An interval that includes zero qualifies the verdict; it does not overturn the mechanical result.

The PPNR line is judged on its own forecast results, not on component sums. Component lines pass or fail R1–R4 against their own naive and F components. This is reported per component and is not a gate for PPNR.

**Passing the historical screen does not grant promotion.** It admits a candidate to prospective validation only, per the shared protocol. A candidate that fails R1–R4 is not promoted. C2 is scored by the identical rule.

D2 is reported with the same criteria, restricted to the F-matched subset where F exists, and its verdict is **descriptive only**.

## 8. Fallbacks

No fallbacks are expected. All origins have at least 30 quarters of history, and the seasonal and level-shift rules are fully defined. The code asserts that each `(o, h)` has every input. Any missing input would be logged with `fallback_reason` and excluded, and no cell would be silently dropped.

## 9. Outputs, hashing and the informational step

Ranking stage (no test file opened):
1. `p1_1_rank.py` writes `predictions_train_long.csv` (one row per origin × lead × target, D1 and D2 flags, all candidate and benchmark predictions, source ids, available date, cutoff, model version, fallback reason). It also writes `forecasts_2024Q2_origin_frozen.csv` (P1.1, RL, SR forecasts for the fixed path, with no outcomes).
2. `scorecard_*.csv` and `scorecard_summary.md` are written from D1 and D2 scores.
3. `decision.md` gives the verdicts against §7.
4. `sha256.txt` hashes the script, this pre-registration, the inputs used, the outputs, and the frozen forecast file.

Informational stage (only after 1–4 are on disk):
5. `p1_1_informational.py` reads the locked test file and the frozen F file, and scores P1.1, C2, F, RL and SR once on 2024Q3–2026Q3. It writes `INFORMATIONAL_previously_used_period_2024Q3_2026Q3.md` with the header **"Informational — previously used period"**. It has **zero selection weight** and does not change the §7 verdict.

Any error found after freezing is recorded in an errata file, not by editing frozen files.

## 10. Known limitations (stated before scoring)

- RQPRT is not a real-time result. Y-9C first-public dates are unverified.
- The h1 F coverage is partial (15 of 23 origins), so the h1 comparison is small.
- The 180 D1 cells are overlapping and come from 20 origins and 28 target quarters. Pooled uncertainty is understated, so the target-block interval is the reported uncertainty.
- The D1 grid and the F decision share the same training panel. Any pass is development evidence, not a clean test.
- The 2024Q3–2026Q3 window has already been used for a final test (repository history: "Record one-time final test results"). It cannot give a clean result here.
