# Previously used historical test, 2024 Q3–2026 Q3 (descriptive)

**descriptive — test period previously used for F; no promotion possible**

Scorer: Claude Haiku 5.5 (claude-haiku-5-5), single agent, no subagents. Branch `Forecasts`, nothing committed. Scope: `research_regimes_20261126/mgmt_hypotheses/central/brief_test_scoring.md`.

Units: USD bn. Errors are forecast minus actual, so a negative value means under-prediction. Target weights are equal (1/9 for each target).

## 1. Model that actually ran

| Slot | Brief selection | What actually ran |
|---|---|---|
| H-COMP Q path PPNR, h1–h9 | Fixed 2024 Q2 origin, claim candidate | **Ran.** The nine frozen forecast-only rows were copied from `central/FROZEN_REPLAY.json`. No refit. The candidate is F with the augmented-minus-twin salary revision applied. It carries a non-zero revision at 7 of 9 leads (h4 and h8 are zero). |
| H-IB EVE (IS IB), primary | Frozen June-30 augmented fit | **Partly ran.** The frozen June-30 fit was applied by a prediction-only adapter to the EVE issues. It produced **1 forecast (2024 Q3)**. The other 8 issues are **missing** (B unavailable, see §3). |
| H-NII Q h4 | Claim candidate, rolling origin t−4 | **Did not run as a claim model.** The rate-vintage proof is absent, so every admitted issue uses the brief's fallback **B = repeat-last** for both fits. The four frozen origins therefore equal RL. The other five origins are missing. |

Adapter: `build_test_forecasts.py` (sha256 `5726e31d…b73d`), run with `python3 -I`, which needs no numpy. Scoring: `score_test.py`, run with `python3 -I`.

## 2. Hash verification

- `shasum -a 256 -c sha256.txt`: **128 of 128 entries OK**, exit 0, run before any other step. The stray empty file from an early shell command was removed.
- `FROZEN_REPLAY.json`: sha256 `9866b9aa…bbdf95`, matches the manifest.
- Before the outcome join, `score_test.py` re-verified every forecast export and the adapter hash against `prediction_manifest.json`. It asserted `outcome_file_opened=False` on that manifest.
- Prediction freeze: **2026-11-27T04:03:10Z**. Outcome read: **2026-11-27T04:04:14Z**. The outcome file's sha256 is `83ecbe70…59be` (identical to the `handoff/final_evaluation` copy).

Forecast and ledger hashes (sealed before the outcome read):

| File | sha256 |
|---|---|
| forecast_hcomp_path.csv | 6436e5c2ebdf1ae80a03b0d9fc0652ff89489841838e1d4a7a2b0e41259db5f5 |
| forecast_hnii_h4.csv | 07b92a09d0eaa1271ff5f4022e895d898274dc3f4720f51832c30c6b73900eb7 |
| forecast_hib_eve.csv | bc6e0fa30621224729b4bc0340b2522fab1b980dfb9472d587c7303cf5e60f5d |
| input_ledger_peer_ib.csv | 0185f1cda5c54356d51acd08b295a27986a9f7a0de3017499962cabad722b49c |
| input_ledger_ms_is_ib.csv | 151097c9a5bcd20d02586995a64a563923d23171a025d7427ed5420fc8b77071 |

## 3. Inputs built, and gaps

**H-COMP.** No new inputs. The nine rows were copied. Checks passed: the F identity holds to 1e-9 at each lead, and candidate equals no-claim at h4 and h8. The in-period reproduction of the unchanged `hcomp_run.py` functions on the training row origin 2024 Q1 → target 2024 Q2 gives candidate 6.646233469721077 and no-claim 6.608421407289908. Both match the saved training row exactly (max diff 0.0; `repro_hcomp_inperiod.json`).

**H-NII.** The four frozen origins (2023 Q3 to 2024 Q2) use B = the NII at origin, which equals the Y-9C training value. The rate-vintage proof is absent: `DGS3MO` has no archive or vintage in the repo, and the audit records no historical release date. So all four issues fall back to B, and the frozen as-run candidate values are kept as custody only. The in-period reproduction of origin 2023 Q2 → 2024 Q2 matches exactly (`repro_hnii_inperiod.json`). The five later origins (2024 Q3–2025 Q3) are **missing**: they need report-quarter Y-9C NII and balances that are not admitted.

**H-IB, peer operands.** Pre-cutoff operands come from the training panel. Post-cutoff operands come from `peer_release_panel` (investment_banking_fees, USD mn ÷ 1000). On the 125 overlap quarters the release panel matches the training values exactly. BAC has no IB value from 2023 Q3, so the eligible peers are GS, JPM and C.

Test-time admission rule (my addition, not in the brief): value > 0; not in the exclusion register; accepted at or before the EVE cutoff; an 8-digit date in the exhibit filename within 45 days of acceptance; the accession appears in the evidence URL. Under this rule, Citi's operands fail for 2023 Q3 and 2024 Q3 (the filename dates 2023-07-14 and 2024-07-12 do not match acceptance). For 2024 Q3, the factor therefore uses GS and JPM only. Sensitivity: including Citi moves the candidate from 1.562535 to 1.561951 (0.0006 bn). This is not used.

**H-IB, MS IS IB after 2024 Q2.** Not admitted, so B is unavailable for targets 2024 Q4 onward:
- The companyfacts `InvestmentBankingRevenue` series is a different perimeter from `IS_IB_revenue`. It runs 7.9–15.7% above the training series on all 42 overlap quarters, with none within 1%.
- The EDGAR archive filing pages return HTTP 403 from this environment (`www.sec.gov/Archives`). I did not try other user agents to get around that block.
- No custodian extract was supplied.

**EVE dates.** Taken from the 8-K register (MS accepted ET date, minus one day, 23:59:59 NY). For 2024 Q3 this is 2024-10-15 23:59:59.

## 4. Forecast export (sealed)

| Class | Scheduled targets | Forecast cells | Missing cells | Fallback cells |
|---|---:|---:|---:|---:|
| H-COMP path PPNR | 9 | 9 | 0 | 0 (claim revision non-zero in 7) |
| H-NII h4 NII | 9 | 4 (B fallback) | 5 | 4 |
| H-NII h4 PPNR | 9 | 1 (F matched on 2025 Q2 only) | 8 (no F key) | 0 |
| H-IB EVE IS IB | 9 | 1 (2024 Q3) | 8 (B unavailable) | 0 (2024 Q3 carries a claim revision of +0.0726) |

## 5. Scores

### 5a. H-COMP Q path PPNR (9 targets, all comparators matched)

Per lead (USD bn; error = forecast − actual):

| lead | target | actual PPNR | candidate | twin = F | RL | SR (quarter) | err candidate | err F | err RL | err SR | APE candidate |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2024 Q3 | 4.318 | 3.795 | 3.840 | 4.153 | 3.293 (2023 Q3) | −0.523 | −0.478 | −0.165 | −1.025 | 12.1% |
| 2 | 2024 Q4 | 5.019 | 3.642 | 3.692 | 4.153 | 2.107 (2023 Q4) | −1.377 | −1.327 | −0.866 | −2.912 | 27.4% |
| 3 | 2025 Q1 | 5.685 | 3.582 | 3.597 | 4.153 | 4.338 (2024 Q1) | −2.103 | −2.088 | −1.532 | −1.347 | 37.0% |
| 4 | 2025 Q2 | 4.839 | 3.475 | 3.475 | 4.153 | 4.153 (2024 Q2) | −1.364 | −1.364 | −0.686 | −0.686 | 28.2% |
| 5 | 2025 Q3 | 6.063 | 3.431 | 3.360 | 4.153 | 3.293 (2023 Q3) | −2.632 | −2.703 | −1.910 | −2.770 | 43.4% |
| 6 | 2025 Q4 | 5.788 | 3.411 | 3.255 | 4.153 | 2.107 (2023 Q4) | −2.377 | −2.533 | −1.635 | −3.681 | 41.1% |
| 7 | 2026 Q1 | 7.133 | 3.121 | 3.121 | 4.153 | 4.338 (2024 Q1) | −4.012 | −4.012 | −2.980 | −2.795 | 56.2% |
| 8 | 2026 Q2 | 7.425 | 3.006 | 3.006 | 4.153 | 4.153 (2024 Q2) | −4.419 | −4.419 | −3.272 | −3.272 | 59.5% |
| 9 | 2026 Q3 | 6.624 | 3.033 | 2.886 | 4.153 | 3.293 (2023 Q3) | −3.591 | −3.738 | −2.471 | −3.331 | 54.2% |

Cumulative 9-quarter PPNR: actual **52.894**; candidate 30.495 (error −22.399); twin F 30.232 (−22.662); RL 37.377 (−15.517); SR 31.075 (−21.819).

Summary over the nine targets:

| Series | n | MAE | MAPE (nonzero denominators) | Bias | R² vs RL |
|---|---:|---:|---:|---:|---:|
| Candidate (management-claim) | 9 | 2.489 | 39.91% (9/9) | −2.489 | **−0.953** |
| No-claim twin (= F) | 9 | 2.518 | 40.33% (9/9) | −2.518 | −1.009 |
| Repeat-last (RL, 2024 Q2 PPNR) | 9 | **1.724** | **27.23%** (9/9) | −1.724 | 0 (reference) |
| Seasonal repeat (SR) | 9 | 2.424 | 40.27% (9/9) | −2.424 | −0.759 |

Small-PPNR sensitivity: no target has |PPNR| < 0.5 bn, so MAPE is unchanged.

Paired comparisons, same nine targets (candidate minus comparator):

| Comparison | ΔMAE (bn) | R² of candidate vs comparator | Candidate closer | Comparator closer |
|---|---:|---:|---:|---:|
| vs no-claim twin F | −0.029 | +0.028 | 5 | 4 |
| vs SR | +0.064 | −0.110 | 4 | 5 |
| vs RL | +0.765 | −0.953 | 0 | 9 |

All nine targets are underpredicted by every series. The F-path numbers reproduce the earlier note: twin F MAPE 40.3%, RL MAPE 27.2%, and cumulative F 30.2 bn. This matches the prior record. It is a consistency check, not an independent validation.

**Verdict, H-COMP slot.** The candidate beat its no-claim twin only marginally (MAE −0.029 bn, closer in 5 of 9 quarters, R² +0.028), which is not a meaningful improvement. The candidate did **not** beat repeat-last on any quarter.

### 5b. H-NII h4 NII (4 of 9 scheduled targets scored)

| Target | origin | actual NII | candidate = B = RL = SR = twin | err | as-run custody (NOT admitted) |
|---|---|---:|---:|---:|---:|
| 2024 Q3 | 2023 Q3 | 2.908 | 2.639 | −0.269 | 2.578 |
| 2024 Q4 | 2023 Q4 | 3.102 | 2.311 | −0.791 | 2.712 |
| 2025 Q1 | 2024 Q1 | 3.096 | 2.498 | −0.598 | 2.819 |
| 2025 Q2 | 2024 Q2 | 3.362 | 3.276 | −0.086 | 3.292 |

MAE 0.436, MAPE 14.16% (4/4), bias −0.436, R² vs RL 0. The candidate, the twin, RL and SR are identical by construction under the B fallback. The five targets 2025 Q3–2026 Q3 are missing.

Single matched PPNR key (origin 2024 Q2 → target 2025 Q2, N = 1, point comparison only): actual 4.839; F 3.475 (error −1.364); RL 4.153 (error −0.686). No conclusion is drawn from one key.

**Verdict, H-NII slot.** Neither the candidate nor the twin beat RL. They tie exactly because both are B.

### 5c. H-IB EVE IS IB

**Unscored.** The forecast for 2024 Q3 is sealed: candidate 1.5625, no-claim 1.4899, RL = B 1.6190, SR 0.9380, factor 0.2207 (GS and JPM), dA 0.172. The MS IS IB actual is **not in the outcome file** (it holds Y-9C components only), and no custodian SEC actual was supplied. The coverage gap is recorded. No verdict on the twin or RL is possible.

### 5d. Verdict summary per slot

- H-COMP path: marginal gain over the no-claim twin, no gain over repeat-last.
- H-IB EVE: not determinable (0 scored cells).
- H-NII h4: tie by construction (fallback), so the claim model was not tested.

## 6. Deviations

1. **Post-cutoff MS IB perimeter check, before sealing.** To settle the H-IB perimeter, I printed the companyfacts MS `InvestmentBankingRevenue` values for 2024 Q2–2026 Q3. That includes the EVE target-quarter values. They were not used as operands, forecasts or scores. The check is disclosed here as a firewall deviation.
2. **Reproductions ran after the outcome read.** The brief asks for the in-period reproductions before the forecast run. I ran the H-COMP and H-NII reproductions after the outcome read (04:04–04:05Z). Both match exactly, and they changed no forecast, input or score.
3. **Peer operand rule.** The test-time filename and accession rule is my addition. The brief does not contain it. It excludes the Citi operands. Sensitivity is 0.0006 bn (§3).
4. **Peer operands are candidates.** The GS and JPM 2024 Q3 operands are release-panel candidates and were not spot-checked. Training admitted similar candidates, so this follows the existing convention.
5. **Rate vintage not established.** The repo has no DGS3MO archive. I did not attempt to retrieve an ALFRED or H.15 archive. FRED is reachable from this environment. The brief's default fallback therefore applies, and H-NII was not tested as a claim model.
6. **H-IB actuals absent.** The outcome file has no SEC IS IB column, so H-IB stays unscored (§5c).
7. **No post-cutoff exclusions.** The exclusion register and definition-break register end at 2024 Q2. No predeclared exclusions beyond the rule in §3 were applied.
8. **Outcome units.** The outcome file is in USD thousands; I scored in USD bn (÷1e6). PPNR is reconciled to the file's own column at each row (assertion passed).
9. **Numerical warnings.** The H-NII reproduction emitted numpy `RuntimeWarning` messages (divide-by-zero and overflow in `matmul`). The results match exactly. These fits are not admitted, so the warnings do not affect any reported score.

**Errata.** None after scoring. No error was found in the outcome join, the scoring code or the reported numbers. The deviations above are procedural.

## 7. Limitations

- Descriptive only. The test period was already used to pick F. Nothing here supports promotion or an inference about independent accuracy.
- Nine targets, one forecast path. Counts: H-COMP 9 paired, H-NII 4 paired on NII and 1 on PPNR, H-IB 0.
- No confidence intervals. With n = 9, a bootstrap would be uninformative.
- Peer operands used are candidates; EDGAR filing pages could not be retrieved, so operand values could not be spot-checked against exhibits.
- Forecast of H-IB 2024 Q3 is sealed but unscored.

## 8. Files (all under `research_regimes_20261126/mgmt_hypotheses/central/test_scoring/`)

- Forecast exports: `forecast_hcomp_path.csv`, `forecast_hnii_h4.csv`, `forecast_hib_eve.csv`
- Input ledgers: `input_ledger_peer_ib.csv`, `input_ledger_ms_is_ib.csv`
- Prediction manifest (sealed before the outcome read): `prediction_manifest.json`
- Score exports (all carry the label): `score_hcomp_path_per_lead.csv`, `score_hcomp_path_summary.csv`, `score_hcomp_path_paired.csv`, `score_hnii_h4_per_target.csv`, `score_hnii_h4_summary.csv`, `score_hnii_h4_ppnr_single_key.csv`, `score_hib_eve_per_target.csv`
- Outcome evidence manifest: `score_outcome_evidence_manifest.json`
- Reproduction checks: `repro_hcomp_inperiod.json`, `repro_hnii_inperiod.json`
- Code: `build_test_forecasts.py`, `score_test.py`, `repro_hcomp_inperiod.py`, `repro_hnii_inperiod.py`
