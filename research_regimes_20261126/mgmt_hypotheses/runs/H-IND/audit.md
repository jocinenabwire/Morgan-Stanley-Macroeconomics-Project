# H-IND audit — training-period run (common peer capital-markets cycle)

**Status:** training outputs only. No 2024 Q3+ data was read or scored. No winner was selected or frozen. No promotion decision is made here (coordinator). Nothing committed. Brief: `briefs/15_H_IND.md`.

## 1. Model that ran
- Claude Haiku 5.5 (`claude-haiku-5-5`), single agent, no subagents.
- Code: `code/gate.py` (firewall gate), `code/hind_lib.py` (loaders, factor, ridge, HAC, bootstrap helpers), `code/run_hind.py` (driver). Run as `python3 run_hind.py` from `code/`; exit 0, empty stderr. Log: `run_stdout.txt`.
- Python 3.9.6, numpy 2.0.2, scipy 1.13.1. Statsmodels used only as a one-off cross-check (not in outputs).

## 2. Files read
- Governing: `PROGRAM.md`, `USEFULNESS_CRITERIA.md`, `briefs/15_H_IND.md`, `hypotheses.csv`.
- D00 (training content, gated to ≤2024 Q2): `data/ms/ms_y9c_training.csv`, `data/ms/f_train.csv` (saved F training grid only), `data/ms/ms_clock.csv`, `data/ms/checksums.sha256`, `data/ms/scripts/gate_util.py` (read as code; not executed).
- D01 (gated): `data/peers/peer_capital_markets_training.csv`, `exclusion_register.csv`, `definition_breaks.csv`, `source_definitions.csv`, `build_metadata.csv`, `checksums.sha256`. `data/peers/availability.csv` read only for the EVE timing comparison (§7).
- Not read or used: `f_path_2024q2.csv`, `s2_reproduce_F.R`, any file with periods after 2024 Q2, `feature_coverage.csv`, `coverage.md` (coverage recomputed from the panel instead), D01 build scripts, and the completed H-COMP/H-TRD/H-NII run outputs (only their folder listings were seen).

## 3. Files written (`runs/H-IND/`)
`audit.md`, `input_hashes.csv`, `output_hashes_sha256.txt`, `run_summary.json`, `run_stdout.txt`, `run_stderr.txt`, `explanatory_coefficients.csv`, `explanatory_rows.csv`, `explanatory_post2017_era_descriptive.csv`, `factor_series.csv`, `peer_coverage_recomputed.csv`, `fit.csv`, `forecasts.csv`, `grid_counts.csv`, `scores.csv`, `raw_p.csv`, `path_cumulative.csv`, `path_by_lead_PPNR_MAE.csv`, `path_guardrails.csv`, `eve_release_gap_diagnostic.csv`, `eve_stale_factor_sensitivity.csv`, `F_h1_reference_on_EVE_dates_descriptive.csv`, `definition_break_sensitivity_descriptive.csv`. Code in `code/`.

## 4. Construction (as run)
- **Peer panel.** 336 records (4 banks × 2 metrics × 2014 Q1–2024 Q2). Usable = status in {candidate_unverified, *_rounded, spot_checked_match, *_rounded}, not in the exclusion register, with amount and SEC acceptance time present. Result: **287 usable rows**. The 49-row exclusion register matches the 49 `missing` rows exactly. Values are used as delivered (lead decision): 29 of 287 spot-checked, 249 candidate_unverified.
- **Factor.** For bank b, M = equity + ib (USD bn) in quarter u and u−4, both metrics required in both quarters, both sums positive. Factor = equal-weight mean of log(M_u/M_{u−4}) over eligible banks; requires ≥2 banks. Roster: GS, JPM, BAC, C (Citi).
- **Timing.** Q clock: latest u ≤ origin o with a factor public by 23:59:59 NY on the origin's quarter-end. Lag was 1 quarter for all 20 primary origins. EVE clock: target-quarter releases with SEC acceptance ≤ the MS EVE cutoff from `ms_clock.csv`. Prior-quarter Y-9C is treated as deadline-assumed (`assumption_based_eve`; every EVE cutoff is at least 57.96 days after the prior Y-9C deadline). Strict EVE is not verified for any quarter. Label maturity at EVE requires the Y-9C deadline of the training target to be on or before the fit's EVE cutoff, which the code checks.
- **Explanatory.** ΔNIR_t on intercept, three target-quarter dummies, ΔNIR_{t−1} (control), and the same-quarter factor (no timing filter: earliest verified values). HAC is Newey–West Bartlett, lag 4, using only pairs exactly 1–4 calendar quarters apart, with finite-sample correction n/(n−k). Reported 95% intervals and p use t(n−k).
- **Predictive.** Ridge on (actual − B) with unpenalized intercept and three seasonal dummies. Continuous columns (last ΔNIR control; factor for the augmented fit) are standardized on the fit sample (population SD), with penalty λ=1 on their slopes. Latest 24 complete, matured rows (minimum 16). Both fits use identical rows. Factor unavailable at issue, fewer than 16 rows, or unidentified seasonals → both predictions = B (logged).
- **Benchmarks.** RL = NIR_o (Q) or NIR_{t−1} (EVE). SR = latest same-quarter-of-year (Q) or NIR_{t−4} (EVE). No-claim fit. F NIR and F PPNR for Q from `f_train.csv` only.
- **Aggregate translation.** NIR candidate = augmented level forecast. PPNR candidate = aggregate base + (augmented − no-claim). Base = F components at Q, and Y-9C RL components at EVE. Y-9C PPNR reconciles to II−IE+NIR−NIE with max error 2.2e-15.
- **Scoring.** Equal weight per target quarter (path: split across leads). Paired circular moving-block bootstrap, 10,000 draws, seed 20261127, length 4 for EVE/h1/h4 and 9 for path, full spine with empty slots kept. Raw p = (1 + #{D*−D̂ ≤ D̂})/(1 + valid). Degenerate or duplicate contrasts → p = NA.

## 5. Explanatory results (claim = same-quarter peer factor)
| Item | Result |
|---|---|
| Sample | n = 34, 2015 Q1–2024 Q2 (the four 2015–16 quarters with ≥2 banks are the only pre-2017 rows) |
| Claim coefficient | **+2.132** USD bn per unit log growth (≈ +0.21 bn per 0.10 log change); sign as designated (+) |
| HAC 95% CI | [0.688, 3.577] |
| Claim p (registry) | **0.0053** (t, 28 df). Normal-approximation alternative 0.0025 (statsmodels cross-check; not the registry value) |
| Adjusted R² | 0.534 with claim vs 0.405 without (Δ +0.128); raw R² 0.604 vs 0.478 |
| Controls | ΔNIR_{t−1} −0.56; Q3 −1.77; Q4 −1.26; Q2 −1.00 (ns) |
| Stability | **Unavailable.** Pre-2017 era n = 4 < 12 (minimum), so the pooled interaction test is not estimable. Registry p = 1. Post-2017 era (n = 30, descriptive only): +2.097, CI [0.555, 3.640], p 0.0098 |
| Definition breaks removed (descriptive) | +2.105, p 0.0080, n = 33 |

Association only, conditional on the controls. This is not causal evidence.

## 6. Predictive results and raw p (native contrasts; all USD bn)
Each slot's registry p is the maximum over its applicable, non-duplicate contrasts. Duplicates are NA (design flaw).

**EVE (targets 2018 Q1–2024 Q2, 26; revision operational on 12/26 = 46%)**
| Contrast | MAE cand | MAE bench | Gain | OOS R² [95% draws] | p raw |
|---|---|---|---|---|---|
| NIR vs RL | 0.937 | 1.043 | +10.2% | 0.09 [−0.16, 0.46] | 0.159 |
| NIR vs SR | 0.937 | 1.286 | +27.1% | 0.43 [−0.24, 0.79] | 0.077 |
| NIR vs no-claim | 0.937 | 0.935 | −0.15% | 0.10 [−0.49, 0.32] | 0.502 |
| PPNR vs aggregate base (RL comps) | 0.756 | 0.694 | −8.9% | −0.20 [−0.58, 0.03] | 0.888 |
| PPNR vs RL | — duplicate of aggregate base | | | | NA |
| PPNR vs SR | 0.756 | 0.832 | +9.2% | 0.10 [−1.11, 0.59] | 0.311 |
Slot raw p = **0.888**. The NIR gains over RL and SR are not attributable to the peer factor: the candidate is level with the no-claim model (within 0.15%). Feature-eligible gain vs no-claim is −0.003.

**H1 (targets 2017 Q3–2022 Q2, 20; revision 12/20 = 60%)**
| Contrast | MAE cand | MAE bench | Gain | p raw |
|---|---|---|---|---|
| NIR vs RL | 1.238 | 1.059 | −16.9% | 0.988 |
| NIR vs SR | 1.238 | 1.303 | +5.0% | 0.369 |
| NIR vs no-claim | 1.238 | 1.146 | −8.0% | 0.782 |
| NIR vs F | 1.238 | 0.955 | −29.6% | 0.948 |
| PPNR vs F (aggregate base) | 0.854 | 0.682 | −25.1% | 0.939 |
| PPNR vs RL | 0.854 | 0.573 | −48.9% | 0.907 |
| PPNR vs SR | 0.854 | 0.738 | −15.7% | 0.892 |
Slot raw p = **0.988**.

**H4 (targets 2018 Q2–2023 Q1, 20; revision 9/20 = 45%)**
| Contrast | MAE cand | MAE bench | Gain | p raw |
|---|---|---|---|---|
| NIR vs RL | 1.736 | 1.467 | −18.4% | 0.927 |
| NIR vs SR | — duplicate (SR = NIR_o = RL at h=4) | | | NA |
| NIR vs no-claim | 1.736 | 1.621 | −7.1% | 0.756 |
| NIR vs F | 1.736 | 1.138 | −52.6% | 0.999 |
| PPNR vs F | 0.963 | 0.651 | −47.9% | 0.897 |
| PPNR vs RL | 0.963 | 0.900 | −7.0% | 0.603 |
| PPNR vs SR | — duplicate of RL | | | NA |
Slot raw p = **0.9993** (max over non-NA contrasts; the duplicate flag does not change the max).

**PATH (28 target quarters, 180 cells from 20 origins × 9 leads; revision 72/180 = 40%; block 9 gives ≈3.1 effective blocks)**
| Contrast | MAE cand | MAE bench | Gain | OOS R² [95% draws] | p raw |
|---|---|---|---|---|---|
| PPNR vs F (aggregate base) | 0.786 | 0.677 | −16.0% | −0.40 [−0.76, −0.06] | 0.974 |
| PPNR vs RL | 0.786 | 0.971 | +19.1% | 0.32 [0.06, 0.47] | 0.023 |
| PPNR vs SR | 0.786 | 0.980 | +19.8% | 0.33 [−0.10, 0.45] | 0.029 |
Guardrail: NIR (F NIR + revision) MAE 1.271 vs F 1.179 = **+7.8%** (limit 10%, passes). NII and NIE are unchanged from F. Slot raw p = **0.974**. The path beats RL and SR but not F, the strongest aggregate base.

Full scoring rows (including LOTO detail, bootstrap intervals, valid draws, and duplicate/degenerate flags): `scores.csv`. Registry: `raw_p.csv`.

## 7. Local gate status (not a promotion decision)
- **Gate 1 (coverage and revision operational ≥75%):** fails in all four slots (EVE 46%, H1 60%, H4 45%, PATH 40%). Targets (≥16), years (≥5) and paired coverage (100%) pass.
- **Gate 2:** EVE passes vs RL and SR (gains, R², LOTO), but fails vs no-claim (−0.15%) and on PPNR. H1 and H4 fail every comparator. PATH passes vs RL and SR and the guardrail, but fails vs F.
- **BH/BY (coordinator):** every slot's raw p is above 0.10, so no slot can pass BH q ≤ 0.10 whatever the other 38 registry values are.
- **Zero-winner outcome.** Local result: no model is promoted.

**Timing check.** The provisional `availability.csv` EVE eligibility matches the recomputed EVE public-by test on 208 of 208 rows (2018 Q1–2024 Q2). Recomputation changes nothing for those rows.

## 8. Verdicts
- **Explanation (H-IND as association):** the claim has the designated sign (+). It is significant in the full sample (HAC p 0.0053) and raises adjusted R² by 0.13. Stability is unresolved because the pre-2017 sample is too short. Association only; not causal.
- **EVE nowcast:** not promoted. NIR gains over RL and SR are explained by the control structure, not the factor (candidate = no-claim within 0.15%). PPNR gains are absent.
- **H1 and H4 quarter-ahead:** not promoted. The candidate loses to RL, no-claim and F.
- **Path:** not promoted. The candidate beats RL and SR by about 19% but loses to F by 16%.

**Frozen winner:** none. No SHA-256 hash of a winner is produced, and no test-period scoring was done.

## 9. Deviations and decisions
1. Claim p is t(n−k) with 28 df (more conservative). The normal-approximation p (0.0025) is disclosed but not used.
2. Stability: per the minimum rule, the pooled test is not estimable (pre-2017 n = 4). Registry p = 1. The post-2017 era fit is reported descriptively only.
3. Duplicate contrasts are NA with the design-flaw flag: EVE PPNR vs RL (same as aggregate base); H4 NIR vs SR and H4 PPNR vs SR (SR = RL at h=4). Slot p is the max over non-NA contrasts. Duplicates equal another contrast, so the max is unchanged.
4. Lead decision applied: EVE uses deadline-assumed Y-9C availability. Q uses pseudo-real-time Y-9C. Both are flagged.
5. Definition-break sensitivity removes only the exact flagged (bank, metric, first_quarter) rows, not later persisting breaks. Descriptive only.
6. Secondary h1/h4 grids through later origins were not built ("may" in the brief; no promotion weight).
7. EVE release-gap diagnostic: all 22 EVE cells with a factor have peer releases within 7 days before the cutoff, so only one bucket is populated.
8. The explanatory fit uses the YoY factor against a quarter-on-quarter ΔNIR (as registered).
9. Stale-factor EVE (u = t−1) is descriptive, zero weight: MAE 1.006 (vs RL 1.043; vs no-claim 0.932).

## 10. Firewall
- No incidents. Every input passed `gate.py` before materialization. Kept/skipped: `ms_y9c_training` 62/0; `f_train` 180/0 (target ≤2024 Q2 asserted); `ms_clock` 62/0; peer panel 336/0; exclusion register 49/0; definition breaks 10/0.
- Caveat: for the peer panel the period key is the second field, so the gate tokenizes each record before testing the key. This is not raw-line keying. No out-of-window record existed, so no post-2024 Q2 row was ever held in memory.
- `availability.csv` (2018–2024 rows only, in-window) was read for the timing comparison in §7.

## 11. Limitations
- 249 of 287 peer values are unverified (candidate_unverified). Only 29 were spot-checked, and results depend on them.
- Y-9C labels are saved-vintage evaluation labels, not first-public vintages.
- BAC IB is missing for 30 of 42 quarters. The factor has ≥2 banks in only a few pre-2017 quarters (4 of 2015–2016), so the factor history is short.
- Revision availability is only 40–60%. Many cells fall back to B (rows <16), which dilutes the comparisons.
- Ridge fits use 16–24 rows with six parameters, and λ=1 barely shrinks them, so they are close to unpenalized OLS.
- Block bootstrap effective block counts are small (EVE/h1/h4 ≈5–6.5; path ≈3.1). p-values are unstable at this sample size.
- Q timing uses pseudo-real-time Y-9C, so Q results cannot establish deployability. EVE relies on assumed Y-9C availability and strict EVE is not verified. Only the prospective log can settle accuracy.
- Duplicate and degenerate contrasts reduce the number of informative comparisons.
