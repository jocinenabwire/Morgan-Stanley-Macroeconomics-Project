# H-FEE training audit (claude-haiku-5-5, high effort)

Brief: `briefs/12_H_FEE.md` under `PROGRAM.md` and `USEFULNESS_CRITERIA.md`. Target: SEC WM asset-management revenue (USD bn per quarter). Subline-only: the D00 bridge verdict is `unbridged`, so no NIR, PPNR or aggregate revision was built. Training period only: no row with a period after 2024 Q2 was materialised, scored or frozen. No test period was scored and nothing was promoted, so there is no frozen winner and no SHA-256 freeze. The coordinator holds the training decision (`training_decision.md`, hash in `training_decision.sha256`) and the test unlock.

**Bottom line.** H-FEE is unscorable on the registered design in this snapshot. The explanatory claim has 4 usable rows (the brief needs at least 12 and 6 residual df). The predictive claim block (the flow feature) is structurally unavailable at every issue, so the augmented fit never runs. No utility slot passes coverage, and zero promotions result.

## 1. Models that ran

- **Explanatory (ran only to the gate; not estimated).** Target Δy_t of WM revenue on intercept, three quarter-of-year dummies, prior change Δy_{t−1}, and the claim block: M_t = 0.5·k_{t−1}·A_{t−1}·expm1(R_t) (market) and G_t = 0.5·k_{t−1}·f_t (realised target flow), with k_{t−1} = y_{t−1}/mean(A_{t−2}, A_{t−1}). Windows touching 2020 Q4 or 2021 Q1 are excluded. Rows were built, counted and rank-checked. No coefficients, HAC intervals or Wald statistics were estimated because the gate was not met. This is a deliberate stop, not an omission of computed results.
- **Predictive.** Level forecasts for origins 2017 Q2–2022 Q1 at h=1…9 (180 cells) and EVE targets 2018 Q1–2024 Q2 (26 cells). Base B = A_a × k_s (last-asset × last-yield, with break and eligibility rules from the brief). Benchmarks: RL (latest public target), SR (latest public same-calendar-quarter target), B, and the fitted no-claim model. Candidate = augmented direct ridge (λ=1 on standardised slopes, unpenalised intercept and three season dummies, latest 24 complete matured rows, minimum 16), with fallback to B when a fit or issue feature is unavailable. The fit code was run on the real grid: no fit was possible (see §4). It was checked for correctness on a synthetic matrix only (closed-form agreement, zero-variance column flagged), not on any outcome data.
- **Path.** Not run. The path slot requires a validated regulatory bridge, which does not exist (D00 `bridge_check.md`: unbridged).
- **Software.** Python 3.9.6, numpy 2.0.2, pandas not used, statsmodels not used. Code: `code/load_inputs.py` (gate) and `code/hfee_run.py` (run). Re-run with `python3 code/hfee_run.py` from `runs/H-FEE/`.

## 2. Files read and written

Read (all gated on the leading quarter key before parsing; record-aware gate handles quoted multi-line fields):

| File | Use | Records passed | Out-of-period skipped | SHA-256 |
|---|---|---|---|---|
| `data/drivers/fee_training.csv` (D02) | fee-based assets, flows, WM revenue (USD mn), public-by and provenance | 62 | 0 | f1e249ad903a25da9739375fe08022e71293c729b2b6034b9fb6e4ba94143864 |
| `data/drivers/market_quarter_training.csv` (D02) | Nasdaq quarter log change | 66 | 0 | a1806f102b89ab5cb9de43ea502f672517bee508f96b4bf5bee3a8d39261c4b5 |
| `data/ms/ms_sec_training.csv` (D00) | WM asset-management revenue gap-fill (metric filter) | 588 (42 for WM) | 0 | c0b7038b9125f9823b0be56d3aa83671d6ec89917e4e2d134d6938047f66925d |
| `data/ms/ms_clock.csv` (D00) | EVE cutoffs (day before MS results) | 62 | 0 | 7b5b2c78208605b3f3455dda7e3a1d8a718788ab507951589783f2fcc41d6968 |

Header line only (schema, no rows parsed): `data/ms/f_train.csv`, `data/ms/f_path_2024q2.csv`. F is not used because H-FEE has no aggregate translation and F has no WM forecast. `s2_reproduce_F.R` was not run.

Documentation read: `PROGRAM.md`, `USEFULNESS_CRITERIA.md`, `briefs/12_H_FEE.md`, `hypotheses.csv`, `data/ms/{data_dictionary.md,coverage.md,bridge_check.md,checksums.sha256}`, `data/drivers/{coverage_report.md,hashes.json}`. Pattern only: `runs/H-COMP/{raw_p.csv,explanatory.csv,gates_local.csv,audit.md (head),manifest.csv (head)}` and `runs/H-COMP/code/load_inputs.py` (head). No H-COMP forecast or score file was opened.

Written (`runs/H-FEE/`): `code/load_inputs.py`, `code/hfee_run.py`, `fit.csv`, `forecasts.csv`, `scores.csv`, `raw_p.csv`, `audit.md`, `explanatory.csv`, `explanatory_rows.csv`, `grid_counts.csv`, `fallback_cells.csv`, `gates_local.csv`, `run_summary.json`, `run_stdout.txt`, `manifest.csv`, `training_decision.md`, `training_decision.sha256`.

## 3. Inputs, provenance and clocks

| Variable | Source and rule | Public-by / vintage | Maturity rule |
|---|---|---|---|
| WM revenue y_t (USD bn) | D02 verified (16 non-Q4 quarters, 2019Q2–2024Q2); D00 gap-fill for 10 non-Q4 quarters (2014Q1–Q3, 2015Q1–Q3, 2018Q1–Q3, 2019Q1) | SEC filing date (late bound). D02 original-filing proof where present | label matured only when public-by ≤ issue cutoff |
| Fee-based client assets A (USD bn) | D02, 33 quarters 2014Q2–2024Q2 (Q4 from 10-K, proved) | Filing date (late bound) | as above |
| Comparable fee-based net flows f (USD bn) | D02, 25 quarters, **all Q1–Q3** | Filing date | as above |
| Nasdaq quarter log change R | D02 daily-close history | D02 public-by is "unknown". Observation = quarter-end close (16:00 NY on quarter end), which precedes the EVE cutoff | used only at EVE (the Q clock fixes the market term at 0) |
| EVE cutoff | D00 `ms_clock.csv`, 23:59:59 NY on the day before the MS results date (calendar source) | Calendar date; MS results date documented | EVE targets 2018 Q1–2024 Q2 (26) |

Excluded by rule: 2020 Q4 and 2021 Q1 (perimeter transitions) from all yield/flow windows and from differences that cross them. D00 derived Q4 values (2014 Q4, 2021 Q4, 2022 Q4) and 2023 Q4 are excluded from the primary target, because D02 found the local 2023 Q4 values point to a later comparative column, and D00 derived Q4 values have no original-filing proof (D00 gate G9 open). The overlap check holds: the 16 D02/D00 overlapping quarters agree exactly (max |diff| 0.0 USD bn).

No Y-9C input is used, so no assumption-based EVE cells arise. EVE cells are strict under the SEC late-bound rule (see deviation 2).

## 4. Explanatory results (not estimated)

| Sample | Rows | Parameters | Residual df | Claim rank | Status |
|---|---|---|---|---|---|
| Primary 2009Q1–2024Q2 | 4 (2015 Q3, 2020 Q3, 2022 Q3, 2023 Q3) | 7 | −3 | 4 | insufficient support (n < 12, df < 6). Market and flow terms not separately identified |
| Sensitivity (adds D00 derived Q4, except 2023 Q4) | 10 | 7 | 3 | 6 | insufficient support; rank-deficient augmented design |
| Era 2009Q1–2016Q4 | 1 | 7 | −6 | | unavailable (only 2014–2015 WM history, with the Q4 gaps) |
| Era 2017Q1–2024Q2 | 3 | 7 | −4 | | unavailable |

Why the sample is so thin: D02 flows have no Q4 values in any year, D02 WM revenue has no Q4 values, and the 2021 Q1 break removes a further run of quarters. Each explanatory row needs three consecutive revenue quarters, a yield window and a flow at the target. No sign, coefficient or stability statement is supported. The equity sensitivity (+10% quarter at fixed yield and flows) requires the explanatory fit and is therefore not produced.

## 5. Predictive grid: fits, fallbacks and counts

- Candidate and no-claim fits: **0 of 206 issues fitted.** Reason: the augmented block needs G (the median of four consecutive released flows). The D02 snapshot has zero four-quarter windows of flows (2009Q1–2024Q2), because every window includes a Q4 and Q4 flows are absent in every year. G is therefore never available, and the fit sample is empty.
- 176 issues had B but fewer than 16 complete matured augmented rows (n=0). 30 issues had no eligible B: Q origins 2021 Q1–Q3 (27 cells) and EVE targets 2021 Q1–Q3 (3 cells). For these, the asset anchor or the yield match straddles the 2020 Q4 / 2021 Q1 perimeter break, so no eligible pair exists.
- Every candidate and no-claim forecast therefore equals B. Candidate − no-claim differences are exactly zero on all cells.

| Slot | Scheduled cells | Actual missing (Q4 targets) | B missing | RL missing | SR missing | Claim block operational | Intersection cells (distinct targets, years) |
|---|---|---|---|---|---|---|---|
| EVE | 26 | 6 | 3 | 0 | 6 | 0 / 26 | 17 (17, 6) |
| h1 | 20 | 6 | 3 | 0 | 5 | 0 / 20 | 12 (12, 5) |
| h4 | 20 | 5 | 3 | 0 | 5 | 0 / 20 | 12 (12, 5) |
| path | n/a | | | | | | inapplicable (unbridged) |

Gate 1 (coverage and claim revision on ≥75% of cells) fails in all three slots. Gates 2 and 3 are not reached.

## 6. Usefulness versus benchmarks (descriptive only, not registry)

Intersection cells per slot; MAE in USD bn; the candidate equals B.

| Slot | n | B = candidate = no-claim MAE | RL MAE | SR MAE | B − RL ΔMAE (95% block CI) | B − RL R² (95% CI) | B − SR ΔMAE (95% CI) |
|---|---|---|---|---|---|---|---|
| EVE | 17 | 0.186 | 0.131 | 0.242 | +0.054 (−0.049, 0.175) | −1.40 (−5.04, 0.45) | −0.056 (−0.204, 0.127) |
| h1 | 12 | 0.256 | 0.170 | 0.238 | +0.085 (0.013, 0.146) | −0.72 (−2.96, 0.08) | +0.017 (−0.103, 0.130) |
| h4 | 12 | 0.397 | 0.355 | 0.427 | +0.041 (−0.045, 0.125) | −0.09 (−1.83, 0.10) | −0.031 (−0.118, 0.094) |

Other metrics (candidate = B): EVE RMSE 0.247, ME +0.147, MAPE 6.86% (n=17). h1 RMSE 0.279, ME +0.161, MAPE 9.47% (n=12). h4 RMSE 0.487, ME −0.023, MAPE 13.13% (n=12). All actuals are ≥2 USD bn, so the PPNR-style |actual| ≥0.5 sensitivity is identical to the base MAPE and is not separately reported. Bootstrap: 10,000 circular block draws, seed 20261127, block length 4 quarters (EVE/h1/h4), all draws valid except one in h4 vs SR (9,999 of 10,000, above the 95% threshold). Effective independent blocks: 6.5 (EVE), 5.0 (h1, h4). Leave-one-target-year-out signs are in `scores.csv`.

Reading: in this snapshot the incumbent last-asset × last-yield control B did not beat repeat-last on any slot. Its MAE is higher than RL's, with the h1 interval excluding zero. B and SR are mixed and not significant. These are descriptive results on 12–17 targets. They are not multiplicity-adjusted and are not a candidate claim. Reconciliation with the earlier P1.2 result (h1 R² +0.67) was not attempted, because the earlier decision file was not opened (see §10).

## 7. Raw p-values for the central registry (`raw_p.csv`)

| Item | Raw p | Meaning |
|---|---|---|
| explanatory_claim | 1.000 | insufficient support (n=4 primary, rank 4 of 7); Wald not computed |
| explanatory_stability | 1.000 | insufficient support (era rows 1 and 3) |
| utility_EVE | NA | design flaw: candidate ≡ no-claim ≡ B on every cell (claim block structurally unavailable). Numeric max over zero-differential contrasts is 1.000, which is not a test |
| utility_h1 | NA | same design flaw |
| utility_h4 | NA | same design flaw |
| utility_path | 1.000 | inapplicable: no validated regulatory bridge (unbridged) |

Local gates are recorded in `gates_local.csv`. No BH or BY decision is made here; that belongs to the coordinator.

## 8. Verdict per hypothesis

- **H-FEE (SEC WM asset-management revenue, subline-only): not promoted; unscorable on the registered design.** Explanation and stability are insufficient (4 and 1+3 rows). The predictive claim block cannot be formed from the D02 snapshot because no four consecutive quarters of flows exist. Usefulness criteria §6 apply: "a short series … leave the claim unsettled." No sign, stability or predictive claim is made. The incumbent control B underperformed RL in this sample, descriptively only.
- Zero promotions. No winner, no SHA-256 freeze of a winner, and no test-period scoring. The H-FEE model would not enter the test period in any case, because it has no eligible utility slot.

## 9. Deviations and interpretations

1. **Gap-fill rule.** The brief permits same-scope D00 gap-fill only at actual release. I used D00 values only for non-Q4 quarters, at their D00 filing date. D00 derived Q4 values were excluded (no original-filing proof, D00 G9 open, and D02 excluded all WM Q4 values). 2023 Q4 was excluded on D02's explicit comparative flag. A sensitivity with D00 derived Q4 (except 2023 Q4) was run and still fails the gate (n=10).
2. **EVE clock.** Only SEC late-bound filing dates and the quarter-end market close are used. The EVE cells are strict under that rule, with no Y-9C. The lead's assumption-based allowance was not needed and is not used.
3. **Explanatory HAC and Wald.** The gap-aware Newey–West and robust Wald were not coded, because no fit is permitted at n=4 or n=10. No coefficient, interval or p is reported for the explanatory claim.
4. **Flow feature.** The brief's "median of last four consecutive released flows" is undefined on the D02 snapshot (zero windows). I did not substitute another definition, did not tune, and did not reinterpret "consecutive". Any change would need an amended registration (new series).
5. **Break quarters.** 2020 Q4 and 2021 Q1 are excluded from windows and differences only. Their levels remain as RL/SR anchors and targets (the brief does not exclude levels). This is disclosed here, not hidden.
6. **Ridge code.** The predictive ridge was never executed on real data, because no fit reached 16 rows. Its correctness was checked only on a synthetic matrix.
7. **Path.** Not produced, because the path requires a bridge.
8. **Explanatory equity sensitivity.** Not produced (needs the explanatory fit).
9. **Issue timing for EVE 2024 Q2.** The issue cutoff is 2024-07-15 (the MS results date, day before). All inputs used have public dates ≤ 2024-06-30 (asserted in code; maximum used is 2024-06-30, the Nasdaq quarter-end). The target 2024 Q2 is a designated training label.

## 10. Firewall log

- Every input was gated on its leading quarter key before parsing. Out-of-period records skipped: 0 in each of the four files read, so no 2024 Q3+ row was materialised. A run-time assertion checks that every used input date is ≤ 2024-06-30.
- Two minor events on my side. (a) During gate debugging I printed 60 characters from two continuation lines (file lines 267 and 269) of `ms_sec_training.csv`. They were a URL fragment (`https://www.sec.gov/Archives/edgar/data/`), with no value fields. The enclosing record was later accepted by the gate, so its period is in-period. (b) I read the header line of `f_train.csv` and `f_path_2024q2.csv`. No rows were parsed.
- I read H-COMP training-stage files for pattern (see §2). I did not open H-COMP forecasts or scores, and I did not open `rebuild_P1_2/decision.md`, to avoid exposure to previously used test evidence.
- Upstream, not reproduced here. The D02 coverage report discloses two data-agent firewall incidents: a 2024 Q4 fee row was printed in a diagnostic, and 2025 workbook entries were printed while checking structure. D02 asks the coordinator to record both before any historical test release. I recommend that the coordinator do so.
- No historical test period has been unlocked, scored or frozen by this run.

## 11. Limitations

- **Sample support is the binding limit.** The primary target has 26 quarters, 16 with verified provenance and 10 gap-fill, and no Q4 values at all. Flows have no Q4 values. This is a property of the snapshot, not of the model. Any conclusion about H-FEE needs more verified WM revenue and flow history.
- **The registered flow feature cannot be formed on this snapshot.** This is a design flaw for the current snapshot (reported as NA), not a tested negative.
- **Incumbent baseline quality.** B uses stale anchors in 2017–2019 (yield from 2015 Q3 in 2018 origins), so its weakness versus RL is partly a property of the stale anchor. This is descriptive and not a formal verdict on the control.
- **Clock.** SEC values use late-bound filing dates, which is conservative and may make values look unavailable for a few weeks. The Nasdaq observation time is a quarter-end close, not a release-vintage proof.
- **Comparatives.** The 16 D02 values are URL-verified, but D00 gate G9 (restatement checks) is open. Undisclosed comparatives among them cannot be ruled out.
- **Not reconciled.** The earlier P1.2 fee control (h1 R² +0.67) was not reproduced or compared, because its decision file was not opened.
- **Scope.** SEC WM revenue only. No bridge, no NIR/PPNR revision, no F comparison, no path.
