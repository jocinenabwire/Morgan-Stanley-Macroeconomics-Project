# H-TRD training decision (Haiku 5.5, high), for coordinator hashing

Family: H-TRD. Target A = Y-9C `NIR_trading_A220` (USD bn per quarter). Claim block: Δlog Cboe `shares_avg_session` and Δlog VIX `vix_mean`, quarterly market tape.
Scope: training-period computation only. Every input record passed the leading-key gate (quarter ≤ 2024 Q2; ISO date ≤ 2024-06-30). Gate rejections: 0 in all five inputs. No 2024 Q3+ outcome, revision, commentary, or test-period row was parsed, scored, or saved. `f_path_2024q2.csv` was not parsed. `s2_reproduce_F.R` was not run.

## Models that ran
- Explanatory: OLS, intercept, Q2/Q3/Q4 dummies, prior quarterly change in A220, and the two-regressor claim block. No-claim and augmented fits on identical rows (2009Q3–2024Q2, n = 60). Newey–West Bartlett lag 4 on calendar quarters, n/(n−k) corrected, t(n−k) intervals. Claim-block robust Wald χ²(2). Stability: within-era fits (n = 30 each, df = 23) and a pooled full-interaction HAC test of claim × post-2016 (χ²(2), df = 46).
- Predictive: direct ridge on (A_t − B), B = A_o (RL). Unpenalised intercept and three target-quarter dummies. Penalty λ = 1 on standardised slopes of the last A220 change and the claim block. Training window: most recent 24 complete, matured issue rows (minimum 16). Q issue features use the latest usable market quarter at or before origin o (quarter-end cutoff). EVE features use the target-quarter tape only (no step-back). EVE training rows: targets 2014 Q1 – T−1. Fallback to B if fewer than 16 rows, seasonal controls unidentified, or the issue feature missing.

## Gate status (local, before the coordinator's 39-slot BH/BY)
| Slot | Gate 1 (coverage / support) | Strict PROGRAM clock | Gate 2 (comparators, NC, NIR guardrail) | Raw p (registry) |
|---|---|---|---|---|
| EVE (assumption_based_eve) | pass (26 targets, 7 years, 26/26 features) | FAIL: market public-by unknown; Y-9C public-by deadline-assumed, strict_eve_verified = NO | FAIL: vs no-claim −1.2% (needs ≥5%, LOYO not all negative); PPNR vs base −2.7%; C vs RL +46.0%, C vs SR +28.0% pass | 0.6314 |
| h1 | pass (20 targets, 6 years) | FAIL (association-only panel) | FAIL: vs no-claim +0.1%; PPNR vs F −17.0%; vs aggregate RL −39.2%; NIR guardrail +8.4% (within limit) | 0.9188 |
| h4 | pass (20 targets, 6 years) | FAIL (association-only panel) | FAIL: vs no-claim −3.1%; PPNR vs F −10.6%; NIR guardrail +5.1% (within limit). SR benchmark ≡ RL by construction at h = 4 (see audit) | 0.9245 |
| path (20 complete nine-lead origins) | pass (180/180 cells, 28 targets) | FAIL (association-only panel) | FAIL: PPNR vs F −6.6%; PPNR vs RL +25.6% and vs SR +26.3% pass with LOYO negative; NIR guardrail −1.3% | 0.9874 |

Explanatory claim (joint χ²(2), HAC): **p = 0.5103**. Stability (pooled claim × post-2016): **p = 0.5966**. Both are unresolved: the claim block is not significant and the era intervals are wide.

**Family decision: zero promotions.** No H-TRD slot passes Gate 2 in its full comparator set, so no winner exists. Under the PROGRAM, BH/BY cannot change this. No 2024 Q2 origin forecasts are frozen, because there is no winner to freeze.

## Decisions made and flagged for the coordinator
1. A220 → NIR is treated as a definitional component: NIR_trading_A220 is the trading-revenue line inside Y-9C NIR. Not independently validated. The D00 bridge check covered IB and WM only. Verdicts do not depend on this call. Without the bridge, the PPNR contrasts drop out. The native A220-vs-no-claim contrasts still fail in EVE, h1 and h4, and path would become inapplicable.
2. EVE uses deadline-assumed Y-9C availability (lead decision), labelled `assumption_based_eve`. Market public-by is unverified, so every H-TRD slot is an association-only panel.
3. The h = 4 SR benchmark equals RL by construction (same quarter-of-year as origin). The duplicate contrast does not change the slot's max p. No H-TRD feature is identically zero in any slot, so no slot is registered as a design flaw with p = NA.
4. The 2020 VIX shock produces large claim revisions (|Δ| up to about 2.5 USD bn in some 2018 and 2020 origins). No winsorisation is applied, per the PROGRAM.
5. BH/BY are not computed here (PROGRAM §3, no local multiplicity decision). Raw p values are in `raw_p.csv` for the central registry.

## Request to coordinator
- Confirm the A220 → NIR definitional-component call (decision 1).
- Confirm that every H-TRD slot is association-only under PROGRAM §2 (market public-by unknown). This is recorded in `gates_local.csv` for all four slots.
- Run the 39-slot BH/BY. H-TRD registry entries: explanatory_claim 0.510306, explanatory_stability 0.596571, utility_EVE 0.631437, utility_h1 0.918808, utility_h4 0.924508, utility_path 0.987401.

## Freeze hashes
This file's SHA-256 is in `training_decision.sha256`. Input, code and output hashes are in `manifest.csv`.
