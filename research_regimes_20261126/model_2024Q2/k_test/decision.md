# Decision — candidate K vs frozen model F (SPEC_V2, 2024 Q2 model)

Date: 2026-11-27. Specification: `research_regimes_20261126/model_2024Q2/SPEC_V2.md` (SHA-256 `9d7e9de3f7e91a925b75b46076f2fcc98c9e00a31179148a7fc38209c1fa8f0e`, checked before the run).
Run script: `run_k_test.R` (this folder). Output: `reproduction_checks.txt`, `scores_pooled.csv`, `scores_by_origin.csv`, `scores_by_lead.csv`, `leave_one_year_out.csv`, `regime_descriptive.csv`, `cells_F_K_2017Q3_2024Q2.csv`, `cutoff_inputs_by_origin.csv`, `rule_result.txt`.
Information convention: **reporting-quarter pseudo-real-time replay** (see `CUTOFF_LOG.md`). This is a retrospective decision on a dependent training panel. It is not a real-time result.

## Verdict

**F is retained. K is not selected.** Model F = `GDP, credit and labor vintages` (Checkpoint 13, `frozen_macro_vintage_forecasts_2024Q2.csv`).

Rule (SPEC_V2 Sol 6), applied mechanically: K replaces F only if (a) pooled PPNR MAE and (b) pooled PPNR MAPE are both strictly lower than F's unrounded values, and (c) the pooled MAE difference K − F stays strictly negative when each target calendar year is omitted in turn.

| Criterion | F | K (weight 1.00) | Result |
|---|---|---|---|
| (a) pooled PPNR MAE, USD bn (180 cells) | 0.690385708 | 0.727407365 | **FAIL** (K higher by +0.037022) |
| (b) pooled PPNR MAPE, % | 19.1557145 | 20.2377272 | **FAIL** (K higher by +1.082013 pts) |
| (c) leave-one-target-year-out, MAE diff K − F | — | — | **FAIL** (diff positive for all 8 omitted years) |

Leave-one-target-year-out (no refit; same predictions), MAE diff K − F: omit 2017 +0.03725; 2018 +0.04080; 2019 +0.05429; 2020 +0.03822; 2021 +0.02729; 2022 +0.02176; 2023 +0.02719; 2024 +0.04761. The smallest is still positive. Rule (c) fails in every omitted year, and it fails even though (c) is only needed when (a) and (b) hold.

## Paired results (all 180 cells, 20 origins, leads 1–9)

| Metric | F | K | K − F |
|---|---|---|---|
| PPNR MAE (USD bn/qtr) | 0.690386 | 0.727407 | +0.037022 |
| PPNR MAPE (%) | 19.1557 | 20.2377 | +1.0820 |
| PPNR bias (USD bn/qtr) | −0.25005 | −0.24505 | +0.00500 |
| NIE MAE / bias (USD bn/qtr) | 0.85525 / −0.60197 | 0.77175 / −0.60697 | −0.08350 / −0.00500 |
| NIR MAE / bias | 1.17850 / −0.62163 | same | 0 |
| II MAE / bias | 2.30981 / −0.98193 | same | 0 |
| IE MAE / bias | 2.36967 / −0.75154 | same | 0 |
| NII MAE / bias | 0.32692 / −0.23039 | same | 0 |

II, IE and NIR paths are identical between F and K. So PPNR_K − PPNR_F = NIE_F − NIE_K exactly, and the quarterly PPNR comparison reduces to the NIE comparison.

**Origin wins (K better than F):** PPNR MAE 10 of 20 origins; PPNR MAPE 10 of 20 origins.

**Lead splits (PPNR):**

| Leads | F MAE | K MAE | K − F MAE | F MAPE | K MAPE | K − F MAPE |
|---|---|---|---|---|---|---|
| 1–4 (80 cells) | 0.70231 | 0.63059 | −0.07172 | 19.53 | 17.88 | −1.64 |
| 5–9 (100 cells) | 0.68085 | 0.80486 | +0.12401 | 18.86 | 22.12 | +3.26 |
| 1–9 (180 cells) | 0.69039 | 0.72741 | +0.03702 | 19.16 | 20.24 | +1.08 |

K improves leads 1–4 and worsens leads 5–9. Per lead, K − F PPNR MAE is −0.078, −0.115, −0.068, −0.025, +0.026, +0.147, +0.165, +0.170, +0.112 for leads 1 through 9.

**Additional reporting (SPEC_V2 Sol 7):** mean across 20 origins of the absolute nine-quarter cumulative NIE error: **F 6.962532 bn, K 5.851852 bn (K is 15.95% lower)**. Lower NIE MAE for K at leads 2–9 (not at lead 1). This is the training evidence the review cited (−16%); it holds on this rerun, but the PPNR test is what decides.

## Regime rows (origin-observable labels only; descriptive, no votes)

| Axis | Level | Origins | K better (MAE) | K better (MAPE) | F pooled MAE | K pooled MAE |
|---|---|---|---|---|---|---|
| RATE_O | rising | 8 | 4 | 5 | 0.5578 | 0.6043 |
| RATE_O | little change | 6 | 2 | 1 | 0.6042 | 0.6964 |
| RATE_O | falling | 6 | 4 | 4 | 0.9533 | 0.9226 |
| EQ_O | bull | 14 | 9 | 8 | 0.6749 | 0.6557 |
| EQ_O | bear | 2 | 0 | 0 | 1.1018 | 1.2786 |
| EQ_O | neutral | 4 | 1 | 2 | 0.5387 | 0.7027 |
| BS_O | moderate | 16 | 8 | 9 | 0.6752 | 0.7229 |
| BS_O | fast expansion | 4 | 2 | 1 | 0.7513 | 0.7455 |

These rows supply no votes and do not change the decision (SPEC_V2 Sol 6). Realized (hindsight) labels are not used.

## Checks (all passed; full output in `reproduction_checks.txt`)

- Spec hash matched before any work.
- F reproduced: the 180 saved "As-of credit and labor" NIR and PPNR cells within 5.0e-14 bn (1e-8 required). The nine 2024 Q2 component forecasts from the "GDP, credit and labor vintages" freeze within 5.0e-14 bn. Cumulative 9Q PPNR 30.2324526978 bn.
- `precompute_w(cost_weight = .25)` is bitwise identical to the original `precompute` at origins 34, 53 and 62.
- K (weight 1.00) NIE agrees with the independent SPEC_V2 formula within 3.6e-15 bn. The share s(o,h) was recomputed independently and agrees within 1.1e-16.
- Units: C (BHCK4135, bn/qtr) between 2.08 and 6.79; C/NIE between 0.478 and 0.691; revenue denominator R = NIR + II − IE > 0 (min 3.15 bn). Training identity PPNR = II − IE + NIR − NIE holds to 2.2e-15 bn.
- All outputs finite; NIE_K > 0; actual PPNR nonzero (min |PPNR| 1.87 bn); 180 joined pairs.

## Method notes

- K = F's `precompute` with the frozen 0.25 cost weight replaced by a 1.00 argument. No other line changed. The text replacement is applied to a copy of the function body in memory. `origin_model.R` is not edited.
- No 2024 Q3+ outcome was used for this decision. The scripts do not read the outcome file. Disclosure: during setup, `head -3` printed the first two rows of `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv` (2024-09-30 and 2024-12-31). Those values were not used. D and K+D were not run.
- No new specification choices were made. Everything in this file follows SPEC_V2.

## Limitations

- Pseudo-real-time replay: first public availability of the Y-9C inputs is unverified, and Table 1A and the balance sheet carry no as-published vintages (see `CUTOFF_LOG.md` §5).
- Retrospective decision on a dependent panel: 20 overlapping origins, 28 target quarters, and the 2017–2024 target years all reused by F's development. The rule was applied as written, but the training panel was used repeatedly in model development.
- K's full-bridge evidence (NIE cumulative) improves, but the PPNR result does not. The spec's decision test is PPNR, so K is not selected.
- Lead 1 status (partly elapsed or complete) is unresolved because the issue date is unverified.
