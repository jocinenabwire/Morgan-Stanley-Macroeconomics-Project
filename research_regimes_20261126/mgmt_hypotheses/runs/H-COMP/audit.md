# H-COMP training audit (Haiku 5.5, high)

Brief: `briefs/14_H_COMP.md` under `PROGRAM.md` and `USEFULNESS_CRITERIA.md`. Target C = Comp_salaries (BHCK4135). R = NII + NIR. USD bn per quarter. Training period only: all rows used have period <= 2024 Q2. The 2024 Q3+ test period was not read, scored or frozen. Training decision: `training_decision.md`, hash in `training_decision.sha256`.

## 1. Models that ran
- **Explanatory.** ΔC_t on intercept, Q2/Q3/Q4 dummies, ΔC_{t−1}, and claim ΔR_t (augmented) versus the same fit without the claim (no-claim). Rows 2009Q3–2024Q2, n=60, identical for both fits. HAC: Newey–West Bartlett lag 4 in calendar quarters, n/(n−k) corrected, t(n−k) 95% intervals, two-sided χ²(1) Wald for the claim block. Stability: within-era fits (2009Q3–2016Q4, n=30; 2017Q1–2024Q2, n=30), each with 24 residual df, and a pooled full-interaction HAC test of claim × post-2016.
- **Predictive.** Direct ridge on C_t − C_o for each issue (origin o, target t). Unpenalised intercept and Q2–Q4 dummies. Penalty λ=1 on the standardised slopes of dC_o (last consecutive change in C) and x_o = 0.5·(SR_R − R_o), where SR_R is R at the latest eligible quarter with the target's quarter of year. Training rows: the most recent 24 complete rows with target ≤ origin (minimum 16). Both fits use the same rows. Benchmarks: RL (= B = C_o), SR (C at the same-quarter-of-year quarter), no-claim fit, and F (Q, aggregate PPNR via the NIE translation).
- **Aggregate PPNR translation.** The incremental compensation revision Δ = augmented − no-claim is added to the base NIE. PPNR = II − IE + NIR − NIE. At Q the base is the saved F export. At EVE the base is the genuine prior-quarter regulatory RL components.

Software: Python 3.9.6, numpy 2.0.2, pandas 2.3.3, scipy 1.13.1; statsmodels 0.14.6 used only for an external cross-check. Full code: `code/hcomp_run.py`, `code/load_inputs.py`.

## 2. Files read (all D00 snapshots, in-period by design, gated on the leading key)
| File | Rows used | Out-of-period skipped | SHA-256 (verified against D00 checksums.sha256) |
|---|---|---|---|
| data/ms/ms_y9c_training.csv | 62 (2009Q1–2024Q2) | 0 | 5f94f5795b4b85253e36c9774749bd3ee7ae459a786e89816bc2ba40c94cddd5 |
| data/ms/ms_clock.csv | 62 | 0 | 7b5b2c78208605b3f3455dda7e3a1d8a718788ab507951589783f2fcc41d6968 |
| data/ms/f_train.csv | 180 cells (20 origins 2017Q2–2022Q1 × h1–9; targets to 2024Q2) | 0 | d8b94902884e6c295099d571b8c9ee756cf3d461c974250a1b9f106293b75c4a |
| data/ms/f_path_2024q2.csv | **not parsed, not used**; bytes hashed only to match the D00 checksum | n/a | 6f4b485f2ba6263794ece476a7e64cc4a5199ff38679ce378f90ea2b61625af8 |
| data_dictionary.md, coverage.md, checksums.sha256 | documentation read | n/a | — |
| briefs/14_H_COMP.md, PROGRAM.md, USEFULNESS_CRITERIA.md, hypotheses.csv | read in full | n/a | — |

Not read: `s2_reproduce_F.R`, any outcome column of F, F's `compact` / `other` columns, the 2024 Q3+ rows of any file, `y9c_pseudo_realtime_q.csv` and `ms_sec_training.csv` (not needed for COMP).

Consistency checks (all passed): II − IE + NIR − NIE = PPNR within 1e-6 for all 62 quarters and for all 180 F cells; NII = II − IE. Comp_salaries is strictly between 0 and NIE in every quarter (Comp/NIE between 0.48 and 0.69).

## 3. Explanatory results (signs, HAC inference, stability)
Full sample (n=60):
- Claim slope **+0.2406**, HAC SE 0.0851, 95% interval **[0.070, 0.411]**, χ²(1)=7.999, **p=0.0047** (two-sided). The expected sign is + and the sign matches. The interval excludes 1, so the pay response is below dollar-for-dollar (incremental operating leverage in the pay channel). The estimate is a contemporaneous association conditional on the controls, not causal attribution.
- Adjusted R²: no-claim 0.258, augmented 0.516, change +0.258 (R²: 0.308 → 0.557).
- Controls: ΔC_{t−1} −0.312 [−0.584, −0.041] (mean reversion). Quarter dummies are not significant.
- Sensitivity excluding target quarters 2020 Q4 and 2021 Q1 (n=58): claim 0.2411 [0.066, 0.416], p=0.0056. The result is robust to the WM/Y-9C perimeter events.
- Statsmodels cross-check (cov_type=HAC, Bartlett lag 4, correction on): coef 0.24065, SE 0.08509, p 0.00468. Matches the in-house implementation.

Stability:
| Era (rows) | Claim slope | 95% interval | Adj R² (aug / no-claim) | Residual df |
|---|---|---|---|---|
| 2009Q3–2016Q4 (n=30) | +0.194 | [−0.015, 0.403], SE 0.101, p=0.056 | 0.219 / 0.016 | 24 |
| 2017Q1–2024Q2 (n=30) | +0.416 | [0.244, 0.588], SE 0.083, p<0.001 | 0.807 / 0.490 | 24 |

- Pooled interaction (all controls × post-2016, claim × post tested, HAC, df 48): difference +0.222 [−0.042, 0.486], **χ²=2.860, p=0.0908**.
- Both eras have the expected sign, so there is no sign reversal. The early-era interval touches zero and the difference is not significant at 5%. Per the PROGRAM, stability is **unresolved**, not confirmed.
- Both eras fit the 12-row and 6-df minimums.

Descriptives (exact denominators; quarters in each regime):
| Regime | n | Comp / R (median; mean) | Comp / NIE (median) | Nonpay share of NIE (median; mean) |
|---|---|---|---|---|
| 2009Q1–2016Q4 | 32 | 0.506; 0.528 | 0.622 | 0.378; 0.387 |
| 2017Q1–2024Q2 | 30 | 0.441; 0.439 | 0.612 | 0.388; 0.391 |

Note: PPNR's response to realized revenue is algebraic once compensation and nonpay are held fixed. It therefore does not validate the leverage result independently.

## 4. Predictive grid, support and fallbacks
- Grids: primary Q grid 20 origins (2017Q2–2022Q1) × h1–9 = 180 cells; EVE 26 targets (2018Q1–2024Q2, origin T−1); secondary h1 (8 cells, origins 2022Q2–2024Q1) and h4 (5 cells, origins 2022Q2–2023Q2), descriptive only.
- **Fallbacks: 0.** Every cell has a fit with ≥16 training rows. Training rows: min 16 (EVE 2018Q1, from 2014Q1), max 24. The lead's EVE rule (targets from 2014 Q1) limits the first EVE fits to exactly 16 rows.
- **Zero-variance feature.** x_o = 0.5(SR − R_o) is **identically zero at h=4 and h=8**, because the same-quarter-of-year quarter for t = o+4 or o+8 is o itself. Those cells fall back to no-claim (augmented = no-claim). They are logged in `fit.csv` as `x_zero_variance_slope_set_0`. Feature-eligible cells: EVE 26, h1 20, h2 20, h3 20, h5 20, h6 20, h7 20, h9 20 (path 140 of 180), h4 0, h8 0.
- **EVE unscorable for 2009Q1–2013Q4** (no documented MS results date, so no EVE clock). EVE rows use the deadline-assumed prior Y-9C availability (lead decision), labelled `assumption_based_eve`, not strict.
- EVE for COMP has the same origin information as h1 (origin T−1, lead 1). It differs only in the training window and grid. The EVE clock adds no target-quarter information for this family.

In-sample fit (medians across fits): EVE augmented R² 0.459, adj 0.309; no-claim R² 0.447, adj 0.331. Q primary augmented R² 0.246, adj 0.050; no-claim R² 0.222, adj 0.059. The augmented fit does not improve the in-sample adjusted R² on the Q grid and is slightly worse on EVE. Adjusted R² for ridge fits uses the column count as p (not effective df).

Sign check (feature-eligible fits, slope on x, designated +): positive in 98 of 174 fits overall. Q primary: 90/140 positive. **EVE: only 8/26 positive (18 negative, opposite to the designated sign).** Secondary: 0/8 positive. The predictive sign is therefore not consistent with the designated mechanism, and the EVE mismatch is material.

## 5. Usefulness results vs benchmarks (full grid including fallbacks, one exact intersection per slot)
Paired MAE D = candidate − benchmark (negative favours candidate). MAE in USD bn. Intervals: 10,000 circular block draws, seed 20261127, length 4 (EVE/h1/h4) or 9 (path). Valid draws 10,000 in every contrast. p-values are the one-sided centred form (1+#(D*−D≤D))/(1+B_valid), checked against a naive loop (EVE RL 0.00060, path RL 0.01430, h1 SR 0.28897 exactly matched). Effective blocks: EVE 7, h1 5, h4 5, path 4.

| Slot / contrast | n cells (targets) | MAE cand / bench | Gain % | OOS R² [95% draw interval] | D 95% interval | Raw p | Leave-one-year-out |
|---|---|---|---|---|---|---|---|
| EVE native vs RL | 26 (26) | 0.449 / 0.544 | +17.4 | 0.210 [−0.057, 0.430] | [−0.159, −0.027] | 0.0006 | all negative |
| EVE native vs SR | 26 (26) | 0.449 / 0.526 | +14.5 | 0.349 [−0.145, 0.532] | [−0.191, 0.038] | 0.101 | all negative |
| EVE native vs no-claim | 26 (26) | 0.449 / 0.413 | **−8.8** | −0.167 [−0.400, −0.032] | [0.009, 0.069] | 0.984 | not all negative |
| EVE PPNR vs aggregate base (RL) | 26 (26) | 0.703 / 0.694 | −1.4 | 0.005 [−0.071, 0.050] | [−0.023, 0.047] | 0.714 | not all negative |
| EVE PPNR vs aggregate SR | 26 (26) | 0.703 / 0.832 | +15.5 | 0.253 [−0.868, 0.656] | [−0.415, 0.173] | 0.198 | all negative |
| h1 native vs RL | 20 (20) | 0.504 / 0.601 | +16.1 | 0.185 [−0.114, 0.368] | [−0.158, −0.024] | 0.0002 | all negative |
| h1 native vs SR | 20 (20) | 0.504 / 0.576 | +12.6 | 0.363 [−0.132, 0.533] | [−0.202, 0.050] | 0.132 | all negative |
| h1 native vs no-claim | 20 (20) | 0.504 / 0.473 | **−6.4** | −0.150 [−0.360, −0.005] | [−0.003, 0.075] | 0.916 | not all negative |
| h1 PPNR vs F | 20 (20) | 0.699 / 0.682 | **−2.5** | −0.054 [−0.209, 0.058] | [−0.008, 0.050] | 0.855 | not all negative |
| h1 PPNR vs aggregate RL | 20 (20) | 0.699 / 0.573 | **−22.0** | −0.320 [−1.986, 0.277] | [−0.094, 0.414] | 0.815 | not all negative |
| h1 PPNR vs aggregate SR | 20 (20) | 0.699 / 0.738 | +5.3 | 0.167 [−0.560, 0.445] | [−0.195, 0.104] | 0.289 | all negative |
| h4 native vs RL | 20 (20) | 0.590 / 0.568 | −3.9 | 0.084 [−1.230, 0.326] | [−0.098, 0.162] | 0.638 | — |
| h4 (x ≡ 0: candidate = no-claim = F) | 20 (20) | — | 0 | — | — | set to 1 (zero-variance rule) | — |
| path PPNR vs F (9 leads) | 180 (28) | 0.676 / 0.677 | +0.14 | −0.021 [−0.088, 0.025] | [−0.018, 0.015] | 0.457 | — |
| path PPNR vs aggregate RL | 180 (28) | 0.676 / 0.971 | +30.4 | 0.504 [0.157, 0.660] | [−0.565, −0.049] | 0.014 | all negative |
| path PPNR vs aggregate SR | 180 (28) | 0.676 / 0.980 | +31.0 | 0.512 [−0.050, 0.662] | [−0.616, 0.024] | 0.029 | all negative |

Guardrail NIE (bridged candidates; NII and NIR are unchanged from the base): deterioration EVE +6.5%, h1 +4.9%, path +1.8%, all within the 10% limit. Gate 2 fails for other reasons (see below).

Feature-eligible variant (cells where the revision is non-zero): EVE and h1 results are the same as the full grid (no fallbacks). Path eligible (140 cells): PPNR vs F +0.43% (p=0.388), vs RL +28.5% (p=0.020), vs SR +29.9% (p=0.038). The F comparison remains below 5%.

Descriptive path cumulative (20 complete origins, 9-quarter sums of PPNR): mean cumulative error candidate −2.04 vs F −2.25 bn. Both are negative because PPNR rose over the window. Per-origin values are in `path_cumulative.csv`.

## 6. Gate decisions (local; BH/BY pending in the central registry)
| Slot | Gate 1 | Gate 2 | Reason |
|---|---|---|---|
| EVE | pass (under the lead's assumption; strict clock fails) | **fail** | Worse than no-claim (−8.8%, p=0.984). PPNR vs base −1.4%. |
| h1 | pass | **fail** | Worse than no-claim (−6.4%). PPNR vs F −2.5%, vs aggregate RL −22.0%. |
| h4 | pass | **fail (inapplicable)** | x ≡ 0, so the candidate is no-claim. Registered p set to 1 under the zero-variance rule. |
| path | pass (20 complete nine-lead origins, 180 cells, 28 targets) | **fail** | PPNR vs F +0.14%, below the 5% threshold. Vs RL and SR the gains pass. Guardrails pass. |

**Family verdict: zero promotions.** Gate 2 fails in every COMP slot, so BH/BY cannot change the outcome. No 2024 Q2 origin forecast is frozen for COMP, because no winner exists to freeze. The explanation is conditional and descriptive. The predictive claim is not useful at any tested lead.

## 7. Registered raw p values (for the coordinator's 39-slot BH/BY; no local multiplicity decision)
explanatory_claim 0.004681 · explanatory_stability 0.090784 · utility_EVE 0.983702 · utility_h1 0.916208 · utility_h4 1.000000 · utility_path 0.457254. Full table: `raw_p.csv`.

## 8. Deviations and judgment calls (flagged)
1. **Comp → NIE treated as a definitional component.** Basis: BHCK4135 sits inside total noninterest expense, and in the repo Comp/NIE lies in (0,1) for all 62 quarters. This is not an independent bridge validation. The D00 bridge check covered IB and WM only. Verdict robustness: if the bridge is rejected, the path slot becomes inapplicable and EVE and h1 still fail on the native no-claim comparison. Coordinator confirmation needed.
2. **EVE is assumption-based** (deadline-assumed Y-9C availability, lead decision). Labelled `assumption_based_eve`. Strict EVE gate 1 would fail.
3. **Zero-variance feature at h=4 and h=8** follows the brief's SR rule exactly. The h4 slot is registered at p=1. The h4 PPNR contrasts (gains 27.7% vs RL, p=0.061) reflect F, not a COMP effect, because the candidate equals F. They are reported but not used.
4. **BH/BY not computed here** (PROGRAM §3: no local multiplicity decision). Raw p values are provided.
5. **f_path_2024q2.csv was hashed (bytes) but not parsed.** The lead permitted this file for F's path, but training does not need it. Hash matches D00.
6. **Wald p uses χ² asymptotics**; intervals use t(n−k). Ridge adjusted R² uses column count, not effective df.
7. **Secondary h1/h4 grids are descriptive only** (zero promotion weight, as the PROGRAM specifies). The n is small (8 and 5).
8. **Spurious FP warnings.** NumPy's macOS BLAS raises "divide by zero / overflow in matmul" flags that do not indicate bad values. All outputs are finite (checked). The count matrix is cast to float to avoid the integer matmul path.

## 9. Limitations
- **Saved-vintage labels.** Y-9C labels are a saved outcome snapshot with unverified first-public vintage (D00 `label_vintage`). Q uses pseudo-real-time timing. Strict EVE is not established.
- **F is the saved export only.** Exact F replay is unavailable (D00 gap G6). F's PPNR identity holds on the export. F comparisons use the saved forecasts.
- **EVE adds no information for COMP.** The origin set is the same as h1 at origin T−1. The EVE result is therefore a re-clocked h1, not an independent test.
- **Short samples.** EVE has 26 targets and effectively 7 blocks. h1 has 20 targets and 5 blocks. h4 is structurally degenerate. Path has 4 effective blocks.
- **Stability unresolved.** The pooled test p is 0.091, and the early-era interval touches zero.
- **Predictive sign mismatch at EVE.** Only 8 of 26 fits have the designated positive x slope.
- **Association, not causation.** Co-movement conditional on the controls.
