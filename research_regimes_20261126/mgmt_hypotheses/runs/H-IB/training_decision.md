# H-IB training decision (Haiku 5.5, high), for coordinator hashing

Family: H-IB. Target: SEC IS investment-banking revenue (`IS_IB_revenue`, = `is_investment_banking_revenue_value`), USD bn per quarter, 10-Q and derived-Q4 values, public-by bound = filing date. Claim: equal-weight peer IB YoY log growth over GS, JPM, BAC, C (D01 release panel, SEC acceptance timestamps). Subline-only: D00 bridge verdict `unbridged`.

Scope: training-period computation only. Every mixed-period input passed the raw-line leading-key gate (quarter ≤ 2024 Q2; ISO date ≤ 2024-06-30). Rejections: 0 in all seven inputs. No 2024 Q3+ outcome, revision, commentary, or test-period row was parsed, scored, or saved. F files (`f_train.csv`, `f_path_2024q2.csv`) were not opened; `s2_reproduce_F.R` was not run. No F comparator is used (F does not publish IS).

## Models that ran
- Explanatory: OLS on ΔIS_t, intercept, Q2/Q3/Q4 dummies, prior quarterly change ΔIS_{t−1}, and the peer factor. Sample 2015 Q1–2024 Q2, n = 38, identical rows for no-claim and augmented fits. Newey–West Bartlett lag 4 on calendar quarters, n/(n−k) corrected. Claim Wald χ²(1), p two-sided.
- Stability: NOT estimable. The 2015Q1–2016Q4 era has 8 rows (minimum 12). Registered p = 1 per the brief.
- Predictive: direct ridge on (IS_t − B), B = RL (latest SEC IS public by the clock). Unpenalised intercept and three season dummies. λ = 1 on standardised slopes of the last IS change and the peer factor. Window: latest 24 matured issue rows, minimum 16, features rebuilt at each historical cutoff. Q clock: quarter-end 23:59:59 NY. EVE clock: ms_clock `eve_cutoff_ny`, labelled `assumption_based_eve` (lead). No Y-9C input enters H-IB.

## Gate status (local, primary scenario, full grid with fallback; before the coordinator's 39-slot BH/BY)
| Slot | Coverage and support | Gate 2 (RL / SR / NC; NC feature-eligible) | Raw p (registry) |
|---|---|---|---|
| EVE (26 targets, 7 years) | pass; claim operational on 65% of cells (<75%): FAIL | FAIL: vs RL −4.5% (needs ≥5%); vs NC −1.9%; vs SR +37.2% (passes) | 0.609039 |
| h1 (20 targets, 6 years) | pass; claim operational on 55%: FAIL | FAIL: vs RL −7.1%; vs NC −4.5%; vs SR +7.7% (LOYO not all negative) | 0.793421 |
| h4 (20 targets, 6 years) | pass; claim operational on 40%: FAIL | FAIL: vs RL −7.1%; vs SR −12.4%; vs NC +1.2% | 0.919108 |
| path | UNSCORABLE (unbridged subline; no PPNR identity) | not evaluated | 1.000000 (inapplicable) |

Explanatory claim (Wald χ²(1), HAC): **p = 0.019225**; coefficient +0.603 USD bn per unit log growth, 95% HAC CI [0.078, 1.128], sign as expected (+). Stability: **p = 1.0** (unestimable).

Mechanism tests (IPO, corporate bond issuance, completed M&A): no series could be built (D02: 0 quarters each). **p = NA (data_unavailable), by lead decision.**

**Family decision: zero promotions.** No H-IB utility slot passes Gate 1 and Gate 2, so no winner exists. No 2024 Q2 origin forecasts are frozen, because there is no winner to freeze.

## Decisions made and flagged for the coordinator
1. Mechanism tests are registered as p = NA (lead decision). The brief's execution contract says unavailable slots get p = 1. The two rules differ. If the coordinator applies the brief's rule, the three mechanism entries become 1.0 and enter the BH/BY count. Please confirm which rule governs.
2. Target: D00 holds no audited earnings-release IS line. The 10-Q/derived-Q4 series is used, with filing-date public-by bounds. These are conservative for both clocks (prior-quarter IS is public 48–77 days before every EVE cutoff, and before every Q quarter-end).
3. Peer values are used as delivered (the lead's decision). Of 137 admitted IB values, 15 are spot-checked and 122 are unverified candidates. BAC's 12 admitted values are rounded narratives, kept at displayed precision. S1 (break cells removed), S2 (flagged banks removed) and S3 (rounded BAC removed) are descriptive only. S2 leaves JPM alone, so no factor exists and S2 is unscorable.
4. The H-IB factor uses one source quarter for all banks (latest u ≤ origin with ≥2 eligible banks). It never carries stale values. D01 `availability.csv` flags 30 Q rows as eligible while using a stale source quarter (e.g. BAC 2024Q2 → 2019Q4). The recomputed eligibility agrees with D01 on all 336 rows.
5. Duplicate-contrast rule: in the scored slots (EVE, h1, h4, and secondary h1/h4) SR_IS never equals RL_IS (0 of 79 cells). RL = SR occurs only at h3 and h7 (40 cells, where the target's quarter-of-year equals o−1). Those cells feed only the unscorable path and are not scored. The h4 SR contrast is therefore a real comparison, not NA.
6. Bootstrap: Apple BLAS raises spurious divide-by-zero and overflow flags on the bootstrap matrix products. The products equal explicit sums exactly (max abs difference 0.0, all finite), recorded in `run_summary.json`. Errors are suppressed only inside `paired_inference`.

## Request to coordinator
- Run the 39-slot BH/BY on the registry values below, and resolve decision 1 first.
- H-IB registry entries: explanatory_claim 0.019225; explanatory_stability 1.0; IB-IPO, IB-BOND, IB-MA NA (see decision 1); utility_EVE 0.609039; utility_h1 0.793421; utility_h4 0.919108; utility_path 1.0.

## Freeze hashes
This file's SHA-256 is in `training_decision.sha256`. Input, code and output hashes are in `manifest.csv`.
