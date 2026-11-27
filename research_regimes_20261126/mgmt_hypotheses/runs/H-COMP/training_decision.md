# H-COMP training decision (Haiku 5.5, high) — for coordinator hashing

Family: H-COMP. Target C = Comp_salaries (Y-9C BHCK4135), USD bn per quarter. Revenue R = NII + NIR.
Scope: training-period computation only. Every input row used has period <= 2024 Q2. No 2024 Q3+ outcome, revision, commentary, or test-period row was read or scored. The F path file `f_path_2024q2.csv` was not parsed; only its byte hash was taken to match the D00 checksum.

## Models that ran
- Explanatory: OLS with intercept, Q2/Q3/Q4 dummies, prior quarterly change of C, and claim block dR_t (no-claim and augmented, identical rows 2009Q3–2024Q2, n=60). Newey–West Bartlett lag 4 on calendar quarters, n/(n−k) corrected, t(n−k) intervals. Stability: within-era fits (30 rows each) and pooled full-interaction HAC test of claim × post-2016.
- Predictive: direct ridge on (C_t − C_o). Unpenalised intercept and Q2–Q4 dummies. Penalty λ=1 on standardised slopes of dC_o (last consecutive change in C) and x_o = 0.5·(SR_R − R_o). Training window: most recent 24 complete rows with t' ≤ origin (minimum 16). EVE training rows are restricted to targets ≥ 2014 Q1. Fallback to B if fewer than 16 rows or seasonal controls unidentified. Rows and fallbacks are logged.

## Gate status (local, before the coordinator's 39-slot BH/BY)
| Slot | Gate 1 (coverage/support) | Gate 2 (comparators, NC, guardrail) | Raw p (registry) |
|---|---|---|---|
| EVE (assumption-based, lead decision) | pass under the lead's assumption (strict clock fails) | FAIL: candidate worse than no-claim (−8.8%); PPNR vs base −1.4% | 0.9837 |
| h1 | pass | FAIL: worse than no-claim (−6.4%); PPNR vs F −2.5%; vs aggregate RL −22.0% | 0.9162 |
| h4 | pass | FAIL / inapplicable: x ≡ 0 at h=4 (SR quarter = last observed quarter); slot p set to 1 | 1.0 |
| path | pass (20 complete nine-lead origins) | FAIL: PPNR vs F +0.14% (needs ≥5%); NIE guardrail −1.8% within limit | 0.4573 |

Explanatory claim: slope +0.2406 [0.0701, 0.4112], HAC two-sided Wald p = 0.00468. Stability pooled interaction p = 0.0908, unresolved.

**Family decision: zero promotions.** No COMP slot passes Gate 2, so no winner exists. Under the PROGRAM, BH/BY cannot change this. No 2024 Q2 origin forecasts are frozen for COMP, because there is no winner to freeze.

## Decisions made and flagged for the coordinator
1. Comp → NIE is treated as a definitional component (BHCK4135 is inside total noninterest expense). Evidence in-repo: 0 < Comp/NIE < NIE every quarter (range 0.48–0.69). This is not an independent bridge validation. The D00 bridge check covered IB and WM only. Verdicts do not depend on this call: EVE and h1 fail on native no-claim comparisons, and the path slot would become inapplicable without the bridge.
2. EVE uses the deadline-assumed Y-9C availability (lead decision) and is labelled `assumption_based_eve`.
3. Feature design: x_o is identically zero at h=4 and h=8 under the brief's SR rule. Those leads reduce to no-claim, and the h4 slot is inapplicable (p=1 per the zero-variance rule).
4. BH/BY are not computed here (PROGRAM §3, no local multiplicity decision). Raw p values are in raw_p.csv for the central registry.

## Request to coordinator
- Confirm the Comp → NIE classification (decision 1).
- Confirm the h=4/h=8 zero-feature treatment (decision 3).
- Run the 39-slot BH/BY. COMP registry entries: explanatory_claim 0.004681, explanatory_stability 0.090784, utility_EVE 0.983702, utility_h1 0.916208, utility_h4 1.000000, utility_path 0.457254.

## Freeze hashes (to be filled by the coordinator; this file's own hash is in training_decision.sha256)
See `manifest.csv` for input, code, and output SHA-256 values as of this decision.
