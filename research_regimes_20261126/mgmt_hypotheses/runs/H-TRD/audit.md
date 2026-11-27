# H-TRD training audit (Haiku 5.5, high)

Scope: A220 (`NIR_trading_A220`, Y-9C) explained and forecast with Cboe shares per session and VIX mean. Training period only (labels ≤ 2024 Q2). No test scoring, no freeze (zero promotions). Decision file: `training_decision.md`. Raw registry: `raw_p.csv`.

## 1. Model that actually ran
- Explanatory: OLS as in the brief. Controls are intercept, Q2/Q3/Q4 dummies and Δ A220 at t−1. Claim block is Δlog shares and Δlog VIX at t, contemporaneous. Association only, because market public-by is unknown.
- Predictive: direct ridge on A_t − B. B = RL (latest A220 at origin, or prior-release A220 at EVE). Penalty λ = 1 on scaled continuous slopes. Unpenalised intercept and three target-quarter dummies. Standardisation uses fit-window mean and population SD. No winsorisation, tuning, or selection.
- Comparators: RL, SR (latest same-quarter-of-year ≤ origin), no-claim fit, F (frozen cells, Q only, for PPNR), RL/SR on PPNR, EVE prior-release components for PPNR.
- Aggregate translation: NIR_cand = F_NIR(o,h) + (augmented − no-claim) at Q. At EVE, the base is the prior-release Y-9C NIR_{T−1}. PPNR_cand = PPNR_base + the same delta. No other component moves.
- Bootstrap as in the brief: circular moving blocks, 10,000 draws, seed 20261127, block 4 for EVE/h1/h4 and 9 for path, holes kept on the full spine, one-sided centred p = (1 + #(D* − D ≤ D))/(1 + B_valid).

## 2. Files read
Governance and design (read in full): `PROGRAM.md`, `USEFULNESS_CRITERIA.md`, `briefs/10_H_TRD.md`, `hypotheses.csv`.

Input documentation: `data/ms/coverage.md`, `data/ms/data_dictionary.md`, `data/drivers/coverage_report.md`.

Template (H-COMP run, read for structure only): `runs/H-COMP/training_decision.md`, `runs/H-COMP/code/load_inputs.py`, `runs/H-COMP/code/hcomp_run.py`, `runs/H-COMP/manifest.csv`, `runs/H-COMP/training_decision.sha256`.

Header-only reads (one structural line): `data/drivers/market_quarter_training.csv`, `data/ms/ms_y9c_training.csv`, `data/ms/ms_clock.csv`, `data/ms/f_train.csv`, `data/drivers/evidence_coverage_register.csv`, `data/drivers/macro_activity_training.csv` (the last two were not used). `data/drivers/hashes.json`: first 600 bytes, plus a grep for the market-file hash line.

Gated data reads (leading-key gate, 0 records rejected in every file):
- `data/ms/ms_y9c_training.csv`: 62 rows. Used: II, IE, NIR, NIE, NII, PPNR, NIR_trading_A220.
- `data/ms/ms_clock.csv`: 62 rows. Used: quarter end, ms_results_date, eve_cutoff_ny, clock status, strict flag. 42 EVE target quarters, 2014 Q1 – 2024 Q2.
- `data/drivers/market_quarter_training.csv`: 66 rows (2008 Q1 – 2024 Q2). Used: shares_avg_session, vix_mean, cboe_observation_days, public_by. 2008 rows are used only to lag the 2009 tape.
- `data/drivers/cboe_no_volume_dates.csv`: 1,762 rows, gated on ISO date ≤ 2024-06-30. Used only to count weekday dates without a Cboe volume row per quarter.
- `data/ms/f_train.csv`: 180 frozen F cells (origins 2017 Q2–2022 Q1, leads 1–9). Used: II, IE, NIR, NIE, PPNR_F. `compact`, `other`, `n_NII`, `Share`, `Inflation_factor` not used.

Not read: `data/ms/f_path_2024q2.csv` (test-period F path). `s2_reproduce_F.R` not run. No SEC, peer, macro, or outcome file used.

## 3. Files written (`runs/H-TRD/`)
- `code/load_inputs.py`, `code/htrd_run.py`.
- `explanatory.csv`, `explanatory_coefficients.csv`, `explanatory_descriptives.csv`, `explanatory_rows.csv`, `explanatory_stability_pooled.csv`.
- `fit.csv` (per-cell fit metadata), `forecasts.csv` (219 cells, full columns), `scores.csv` (paired metrics, bootstrap intervals, LOYO), `raw_p.csv`, `gates_local.csv`, `grid_counts.csv`, `fallback_cells.csv` (header only, no fallbacks), `path_cumulative.csv` (20 complete origins), `tape_completeness_check.csv`, `run_summary.json`, `run_stdout.txt`, `run_stderr.txt`.
- `training_decision.md`, `training_decision.sha256`, `manifest.csv`, `audit.md` (this file).

## 4. Firewall log
- Every input is read through `load_inputs.gated_records`. Each raw record's leading key is tested before the record is split or stored. The run's gate counts were 0 rejected for all five inputs. No row after 2024 Q2 entered memory during the training run.
- **Deviation 1 (procedural, no content exposed):** early in the session I inspected `market_quarter_training.csv` with an ungated `DictReader` over all rows, printing the first and last four rows. The file turned out to contain only in-period rows (66 rows, 2008Q1–2024Q2; the gated loader rejected 0). So no post-cutoff record was materialised. I report it as an ungated read of an input, not as a leak.
- **Deviation 2 (metadata only):** I ran `wc -l` on the `data/ms` and `data/drivers` CSVs, including `f_path_2024q2.csv`, to confirm row counts. Only line counts were taken; no payload was parsed or printed. Its contents were not used.
- **Deviation 3 (procedural):** a stray shell command (`cat > /tmp/__probe_keys.py`) created an empty file in `/tmp` and hung briefly. I stopped it and deleted the empty file. No data was written.
- The PROGRAM text quotes previously published test-period results (MAPE 40.3% vs RL 27.2%). Those are design-time facts that the PROGRAM says cannot be erased. I did not score anything in the test period.
- Firewall incidents: none on the data path. The three deviations are documented above.

## 5. Input checks
- Y-9C identity II − IE + NIR − NIE = PPNR holds to < 1e-6 in every quarter. F cells satisfy the same identity to < 1e-6.
- Market tape completeness: for every quarter 2009 Q1 – 2024 Q2, weekdays − weekday no-volume dates = Cboe `observation_days` exactly (62/62, `tape_completeness_check.csv`). The largest weekday gap is 4 (2012 Q4, 2013 Q1, 2016 Q1, 2018 Q1, 2024 Q1). The working rule is: a quarter is complete when gap ≤ 4, shares and VIX are present, and the observation count reconciles. All 62 quarters pass, so the EVE and Q step-back fallbacks never triggered. Holiday and closure status is not independently verified (the Cboe file has no market-wide total row).
- Clock: all 42 EVE cutoffs fall after their target quarter's end, so the target-quarter tape is complete by the cutoff. The EVE cutoffs fall 58–71 days after the nominal prior-quarter deadline (n = 42), as in D00.

## 6. Explanatory results (association only)
Sample 2009Q3–2024Q2, n = 60, HAC lag 4, no-claim and augmented on identical rows.

| Quantity | Value |
|---|---|
| No-claim adj R² / R² | 0.342 / 0.386 |
| Augmented adj R² / R² | 0.350 / 0.416 |
| Δ adj R² | +0.008 |
| Δlog shares, coefficient (USD bn per log unit), HAC 95% CI | +2.20 [−1.99, +6.40] (expected sign +: match; CI includes 0) |
| Δlog VIX, coefficient, HAC 95% CI | −0.27 [−2.26, +1.71] (two-sided; CI includes 0) |
| Claim block robust Wald χ²(2), **raw p** | 1.345, **p = 0.5103** |

Stability:

| Era | n | Aug adj R² / no-claim adj R² | Δ adj R² | Shares coef [95% CI] | VIX coef [95% CI] | Claim p |
|---|---|---|---|---|---|---|
| 2009Q3–2016Q4 | 30 (df 23) | 0.191 / 0.184 | +0.007 | +4.03 [−5.28, +13.34] | −0.45 [−5.25, +4.35] | 0.523 |
| 2017Q1–2024Q2 | 30 (df 23) | 0.591 / 0.617 | −0.026 | +0.88 [−2.29, +4.06] | −0.53 [−2.04, +0.98] | 0.767 |

Pooled claim × post-2016 interaction, all controls interacted, df 46: χ²(2) = 1.033, **raw p = 0.5966**. Shares slope is positive in both eras, with no sign reversal. The VIX slope is negative in both eras. Neither claim term is significant. Stability is unresolved under the brief's rule (wide intervals). Association only. Correlation does not establish causation.

## 7. Predictive results (native A220, USD bn; registry p in the table)
All 219 cells were fitted (0 fallbacks, 0 zero-variance flags, minimum training rows 16 at EVE and 24 elsewhere). Feature-eligible = full grid. Intervals are the 95% percentile bootstrap, with 10,000 valid draws for every contrast (valid share 1.00). Effective independent blocks: EVE 7, h1 5, h4 5, path 4.

| Slot | Contrast | n targets / years | MAE cand | MAE bench | Gain % | OOS R² | p (one-sided) | LOYO all neg |
|---|---|---|---|---|---|---|---|---|
| EVE | A220 vs RL | 26 / 7 | 0.454 | 0.841 | +46.0 | 0.459 | 0.0002 | yes |
| EVE | A220 vs SR | 26 / 7 | 0.454 | 0.631 | +28.0 | 0.255 | 0.0248 | yes |
| EVE | A220 vs no-claim | 26 / 7 | 0.454 | 0.449 | **−1.2** | −0.257 | 0.528 | no |
| EVE | PPNR vs base (prior release) | 26 / 7 | 0.713 | 0.694 | **−2.7** | −0.093 | **0.631** | no |
| EVE | PPNR vs SR | 26 / 7 | 0.713 | 0.832 | +14.4 | 0.180 | 0.238 | no |
| h1 | A220 vs RL | 20 / 6 | 0.553 | 0.863 | +35.9 | 0.396 | 0.0020 | yes |
| h1 | A220 vs SR | 20 / 6 | 0.553 | 0.708 | +21.9 | 0.279 | 0.150 | yes |
| h1 | A220 vs no-claim | 20 / 6 | 0.553 | 0.554 | +0.1 | −0.070 | 0.503 | no |
| h1 | PPNR vs F | 20 / 6 | 0.798 | 0.682 | **−17.0** | −0.546 | 0.855 | no |
| h1 | PPNR vs aggregate RL | 20 / 6 | 0.798 | 0.573 | −39.2 | −0.938 | **0.919** | no |
| h1 | PPNR vs aggregate SR | 20 / 6 | 0.798 | 0.738 | −8.1 | −0.222 | 0.815 | no |
| h4 | A220 vs RL | 20 / 6 | 0.755 | 0.758 | +0.4 | 0.070 | 0.493 | no |
| h4 | A220 vs no-claim | 20 / 6 | 0.755 | 0.732 | **−3.1** | 0.000 | 0.676 | no |
| h4 | PPNR vs F | 20 / 6 | 0.720 | 0.651 | **−10.6** | −0.139 | **0.925** | no |
| h4 | PPNR vs aggregate RL (≡ SR) | 20 / 6 | 0.720 | 0.900 | +20.0 | 0.348 | 0.166 | yes |
| path | PPNR vs F | 28 / 8 | 0.722 | 0.677 | **−6.6** | −0.107 | **0.987** | no |
| path | PPNR vs aggregate RL | 28 / 8 | 0.722 | 0.971 | +25.6 | 0.462 | 0.024 | yes |
| path | PPNR vs aggregate SR | 28 / 8 | 0.722 | 0.980 | +26.3 | 0.471 | 0.033 | yes |

Descriptive only (zero promotion weight): h1 secondary (8 targets): A220 vs RL +50.0%, vs no-claim −7.4%. h4 secondary (5 targets): A220 vs RL −44.8%, vs no-claim −24.8%.

NIR guardrail (candidate NIR MAE against its regulatory base; + = deterioration): EVE −4.5, h1 +8.4, h4 +5.1, path −1.3. All within the 10% limit. NII and NIE are unchanged by construction, so their guardrails are zero.

Nine-quarter path (20 complete origins, 2017 Q2–2022 Q1): mean |cumulative PPNR error| is 4.54 bn for the candidate, 3.97 bn for F and 7.64 bn for RL. Mean signed cumulative error is −2.13 (candidate), −2.25 (F) and −1.42 (RL). Per-lead mean absolute PPNR errors are in `forecasts.csv`.

MAPE: for A220 and PPNR, every scored actual has |value| ≥ 0.5 bn, so the MAPE ≥0.5 sensitivity equals the full MAPE. MAPE values are in `scores.csv`.

## 8. Gates and verdicts per slot
- **EVE:** Gate 1 passes on coverage and support under the lead's deadline assumption. It fails the strict clock: Y-9C public-by is deadline-assumed, `strict_eve_verified = NO`, and market public-by is unknown. Gate 2 fails: the candidate does not beat the no-claim model (−1.2%, LOYO not all negative), and PPNR does not beat the prior-release base (−2.7%). **Verdict: no promotion.** The large gain over RL (+46%) and SR (+28%) comes from the autoregressive no-claim structure, not from the claim block.
- **h1:** Gate 1 passes. Gate 2 fails: no-claim +0.1% (threshold 5%), PPNR vs F −17%. **Verdict: no promotion.**
- **h4:** Gate 1 passes. Gate 2 fails: no-claim −3.1%, PPNR vs F −10.6%. **Verdict: no promotion.**
- **Path:** Gate 1 passes (180/180 cells, 20 complete nine-lead origins). Gate 2 fails on the required F comparator: PPNR vs F −6.6%. The RL and SR contrasts pass, but they are not sufficient under the rule. **Verdict: no promotion.**
- **Explanatory claim:** p = 0.51. The shares sign matches the expected +, but the interval includes 0. **Verdict: inconclusive.**
- **Explanatory stability:** p = 0.60, era intervals wide. **Verdict: unresolved.**

Family verdict: **zero promotions, no frozen winner, no 2024 Q2 freeze.**

## 9. Sign and design checks
- Expected sign: Δlog shares +, matches in the full sample and both eras. Δlog VIX is two-sided, and is negative in all three samples, not significant.
- Predictive shares slope: 128 of 180 Q cells have a positive raw slope. The sign is not the basis for any verdict.
- Zero-variance feature: none. Every fit has both claim features active.
- Degenerate slot by construction: none. Feature not identically zero in any slot, so no slot is registered as a design flaw.
- **Benchmark duplication (noted, not a design flaw):** at h = 4 (and h = 8), SR and RL are the same quarter, so the A220-vs-SR and PPNR-vs-SR contrasts are identical to the RL contrasts. This does not change the max p, but the coordinator should know the h4 slot has one fewer independent benchmark.
- Claim tails: revisions reach about ±2.5 USD bn in some origins. The largest come at origins with large tape moves, for example 2018 Q1 (issue Δlog VIX +0.52) and 2020 Q1 (+0.80), and at origins where the fit-window standard deviation of a claim feature is small. These are unwinsorised outputs of the specified model.

## 10. Numerical note
`run_stderr.txt` contains 117 `RuntimeWarning: divide by zero / invalid value / overflow encountered in matmul` lines, from the bootstrap's `cnt @ vector` products. I checked that every array is finite and that `cnt @ v` equals `einsum` to 3.6e-15. The warnings are a spurious floating-point flag from the BLAS library, not bad values. Results are unaffected.

## 11. Deviations from the brief
- None in the modelling. The brief's rule that inapplicable slots get p = 1 was applied to none, because every slot was applicable. The lead's rule (p = NA for degenerate features) was not triggered.
- The explicit firewall deviations are listed in §4.

## 12. Limitations
- **Market public-by unknown.** Cboe, VIX and the quarter-end cutoff are unverified. Every H-TRD result is an association/assumption-based clock result, as the lead decision requires.
- **EVE Y-9C public-by is deadline-based,** not verified (`strict_eve_verified = NO` for all rows). EVE results are labelled `assumption_based_eve`.
- **A220 → NIR is a definitional component** (not validated against an independent bridge). The PPNR contrasts depend on it, but the no-claim failures (EVE, h1, h4) do not.
- **Cboe completeness is internal only.** The weekday reconciliation is exact, but Cboe has no market-wide total row, and holiday and closure status is not verified independently. Tape "complete" therefore means holiday-consistent, not independently confirmed.
- **Short support.** 20–28 targets, 6–8 target years. Effective independent blocks are 4–7. Intervals are wide.
- **F is the saved training cell set only.** The exact F replay is unavailable (G6 in the D00 coverage). The F comparator is a frozen saved export.
- **Secondary grids** (h1 2022–24, h4 2022–23) carry zero promotion weight and are descriptive.
- **Training-only.** No test scoring, no prospective log, and no independent accuracy claim.
