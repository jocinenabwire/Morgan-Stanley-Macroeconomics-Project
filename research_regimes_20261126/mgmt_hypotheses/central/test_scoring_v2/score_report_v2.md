# Previously used historical test, 2024 Q3–2026 Q3 (descriptive) — v2

**descriptive — test period previously used for F; no promotion possible**

Scorer: Claude Haiku 5.5 (`claude-haiku-5-5`), single agent, no subagents. Branch `Forecasts`, nothing committed. Scope: `central/brief_test_scoring.md` as amended by the lead decisions below. Run 1 (`central/test_scoring/`) is untouched.

Units: USD bn. Error = forecast − actual, so a negative value means under-prediction. Equal target weight. MAPE uses exact nonzero denominators (count shown). R² = 1 − SSE(candidate)/SSE(comparator) on the same targets. No target has |actual| < 0.5 bn in any series, so the small-value sensitivity equals the main MAPE.

## 0. Lead decisions (binding, quoted verbatim)

1. **MS SEC IS IB after 2024 Q2:** use the values already collected in `research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv` (rows flagged `after_2024Q2 = TRUE`; IS investment banking = advisory + equity underwriting + fixed-income underwriting, with source URLs and filing dates) and cross-check against `research_regimes_20261126/peer_xbrl_panel/peer_revenue_quarterly.csv` (MS rows). As an input, a quarter's value is available from its 10-Q/10-K filing date (for Q4: the 10-K filing date). As a target/actual, use the same series. Each EVE forecast for target t may use MS values only from quarters whose filing date is ≤ the EVE cutoff of t (from `data/ms/ms_clock.csv` logic for the test period; if the test-period MS earnings dates are needed, use `realtime_forecast_log/deadlines.csv` and the SEC 8-K acceptance dates in `peer_release_panel/release_register.csv`).
2. **DGS3MO vintage:** 3-month Treasury constant-maturity yields are market data that are not revised; treat each daily value as public on the next business day. Label this `assumption_market_data_unrevised`. Rerun H-NII h4 as the claim model (not the fallback) for every test-period origin whose inputs exist under the frozen code, using balance-sheet inputs from `research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv` available at each origin's Y-9C deadline (deadline-based, as in training). If an origin still cannot be formed, state exactly which input is missing.
3. Everything else as in `brief_test_scoring.md`: freeze and hash the new inputs and forecasts before reading outcomes (outcomes may have been seen in the previous run's lapse — note that, do not use it), then score once. Label: "descriptive — test period previously used for F; no promotion possible".

How each decision was applied:
- Decision 1: all nine IS IB rows after 2024 Q2 are admitted at their filing dates. The advisory + equity UW + FI UW sum equals the IB line in every post-cutoff quarter (assert passed). The XBRL cross-check does **not** match the same series. See §3.4. EVE cutoffs come from the 8-K register (`release_register.csv`, accepted ET date minus one day, 23:59:59 NY), because `ms_clock.csv` ends at 2024 Q2 and `deadlines.csv` only lists 2026 Q4 onward.
- Decision 2: DGS3MO quarter means were rebuilt from the daily series for 2008 Q1–2025 Q2. The check against `macro_activity_training.csv` passes for all 66 training quarters (max diff 0.0). The daily file in the repo ends 2024-06-28, so the 2024-06-01 to 2025-06-30 span was downloaded from FRED. The claim model runs for all nine origins. No origin is missing, so no input is missing.
- Decision 3: the frozen forecasts and ledgers were hashed and manifested at **2026-11-27T04:14:04Z**. The outcome file was first opened at **04:15:15Z**. The scorer checks every hash before opening it (§2).

## 1. Model that actually ran

| Slot | Brief selection | What actually ran |
|---|---|---|
| H-COMP Q path PPNR, h1–h9 | Fixed 2024 Q2 origin, claim candidate | **Carried forward unchanged.** The nine frozen rows are copied from `FROZEN_REPLAY.json`. No new inputs, so no re-fit. Re-scoring matches run 1 to the reported precision (§5d). |
| H-IB EVE (IS IB), primary | Frozen June-30 augmented fit | **Ran for all nine targets.** The frozen fit was applied by a prediction-only adapter. Seven targets are claim forecasts. Two (2025 Q1 and 2025 Q4) fell back to B because fewer than two peers were admitted by the cutoff. |
| H-NII Q h4 | Claim candidate, rolling origin t−4 | **Ran as the claim model for all nine origins**, with no fallback. Origins 2023 Q3–2024 Q2 use their frozen fits. Origins 2024 Q3–2025 Q3 use the frozen 2024 Q2 h4 fit unchanged, with refreshed features. |

Adapter: `build_test_forecasts_v2.py`, run with `python3 -I`, standard library only. Scorer: `score_test_v2.py`, run with `python3 -I`.

Not verified: the reasoning-effort setting requested in the brief cannot be confirmed from inside this session.

## 2. Hash verification

- `shasum -a 256 -c central/sha256.txt` (run 1 check, re-verified at the start of v2): **128 of 128 OK**.
- `FROZEN_REPLAY.json`: `9866b9aa…bbdf95`, matches the manifest.
- Before the outcome read, the scorer re-verified every v2 output against `prediction_manifest_v2.json`, and checked that the adapter hash matches and `outcome_file_opened = false`. All checks passed.
- Outcome file `handoff/final_evaluation/test_y9c_outcomes_2024Q3_2026Q3.csv`: sha256 `83ecbe70…59be`, identical to run 1's recorded value.
- Adapter `build_test_forecasts_v2.py` sha256: `9e7c9b7c…a45b66b`.

### Forecast and ledger hashes (sealed at 04:14:04Z, before the outcome read)

| File | sha256 |
|---|---|
| `forecast_hib_eve_v2.csv` | `11b8f53dfef651b028cc6071c83d03adf1acf1ee48f3093be906ac602ec77d10` |
| `forecast_hnii_h4_v2.csv` | `3755d6659574ea898d80a5cab18d270db74ee8b21e029f8c86f60dbd4e8833bd` |
| `forecast_hcomp_path_v2.csv` | `858fae1b32191375dba66e4dbda90b5ed539b060513263105d62bf682538d919` |
| `input_ledger_ms_is_ib_v2.csv` (IS IB inputs ≤ 2026 Q2) | `fb4f5a5057f8ede5230aa28100e2bca072cd072513f3de5040f5f668e793c1ba` |
| `input_ledger_ms_is_ib_admitted_v2.csv` | `ee8fbc86182a2af4c9a03c7b3256f4e4b3287ac0f3632f4a024cae30b11e8118` |
| `input_ledger_peer_ib_v2.csv` (identical bytes to run 1's peer ledger) | `0185f1cda5c54356d51acd08b295a27986a9f7a0de3017499962cabad722b49c` |
| `input_ledger_dgs3mo_quarterly_v2.csv` | `257e72939db87d6ca5ebc57543ff7a2432727ad81e041d086adb93c7e4514f45` |
| `input_ledger_ynine_balance_nii_v2.csv` | `beb14701afaa22625a9a0972b07d74040d3e8963cc1b25eaea56ef5736f1f678` |
| `input_repro_hnii_frozen_origins_v2.csv` | `3151a9e94557082367489b75fbee090a75cc0a42e9459085e8f0c26fca230e7a` |
| `input_ledger_eve_clock_v2.csv` | `c7f1d93a7e3aab7d2b64a0ce3ae3727d5d258223d2ab627d3025e65b249cea9f` |

## 3. Inputs built, and gaps

### 3.1 Reproductions (before the outcome read)

- **H-NII, frozen origins 2023 Q3, 2023 Q4, 2024 Q1, 2024 Q2.** The claim features, control and frozen fits reproduce the frozen candidate and no-claim NII with difference **0.0** for all four origins. The inputs are therefore consistent with the frozen training code, once the rate series is treated as unrevised.
- **H-IB EVE, 2024 Q2 training row.** Candidate, no-claim, factor and dA reproduce the frozen June-30 training row exactly (diff 0.0).
- **H-COMP path.** Not re-run in v2. The inputs are unchanged, and the re-scored numbers equal run 1's, which were checked against training in run 1.

### 3.2 Balance and NII inputs (H-NII)

- NII (II − IE) and total assets come from `ms_quarterly_lines_2009Q1_2026Q3.csv`. That file has **no deposit or loan columns**, so D and L come from the repo-root `Morgan_Stanley_Balance_Sheet.csv`. Its `handoff/` copy stops at 2024 Q2 and was not used.
- Balance-file total assets equal the lines-file values exactly for every origin quarter 2023 Q4–2025 Q3 (diff 0). For quarters through 2024 Q2, A, D, L and NII match `balance_training.csv`, `ms_y9c_training.csv` and the lines file to 0.0.
- Interest-bearing deposits = domestic + foreign, as in training. Loans = loans held for investment.
- Y-9C deadlines: quarter-end + 45 days for Q4, + 40 days otherwise (matches the `ms_clock.csv` rule for 2021–2024). Issue time for each origin is that deadline at 23:59:59 NY, per decision 2. This changes no number, because the frozen code uses report-quarter inputs and the targets are four quarters ahead.

### 3.3 DGS3MO (H-NII)

- Local copies (`driver_database/raw/DGS3MO.csv` and the `research_drivers` copy) end at **2024-06-28**. The 2024-06-01 to 2025-06-30 span was downloaded from FRED (`fredgraph.csv`, sha256 `feb317d9…96fe7`, 282 lines, saved in `inputs/`). The 19 overlapping days agree exactly.
- Quarter means are arithmetic means of available daily observations, in percentage points. They match the training file exactly for all 66 quarters through 2024 Q2. Quarters 2024 Q3–2025 Q2 are new. Each is public on the next business day after its last observation (label `assumption_market_data_unrevised`).

### 3.4 MS IS IB (H-IB) and the cross-check

- Admitted from the fee bridge at filing date: 2024 Q3 (1.463), Q4 (1.641, 10-K), 2025 Q1 (1.559), Q2 (1.540), Q3 (2.108), Q4 (2.412, 10-K), 2026 Q1 (2.116), Q2 (2.437). All are in USD bn, as IS IB.
- **Cross-check with `peer_xbrl_panel/peer_revenue_quarterly.csv` (MS, `investment_banking_revenue`).** The accessions and filing dates match, but the values are a **different perimeter**: the XBRL `InvestmentBankingRevenue` runs **6.8–9.8% above IS IB** in 2024 Q1–2026 Q3. Across the full 2014–2024 Q2 overlap the gap runs 4.4–15.7%. This is the same perimeter break reported in run 1. Run 1 stated a lower bound of 7.9%. That figure is not reproduced here (see §7). The XBRL series is **not used** as an input or an actual.
- EVE cutoffs (register date − 1 day, 23:59:59 NY): 2024 Q3 2024-10-15 · Q4 2025-01-15 · 2025 Q1 2025-04-10 · Q2 2025-07-15 · Q3 2025-10-14 · Q4 2026-01-14 · 2026 Q1 2026-04-14 · Q2 2026-07-14 · Q3 2026-10-13.

### 3.5 Peer operands (H-IB factor)

- The admission rule is the **run-1 rule** (value > 0; not in exclusion register; accepted by the cutoff; exhibit-filename date within 45 days of acceptance; accession in evidence URL). That rule is not in the brief. Carried forward unchanged for comparability.
- Result: BAC has no IB value. Citi fails the filename rule for several quarters (2024 Q3, 2024 Q4 and others, see `forecast_hib_eve_v2.csv`, `operand_status`). The 2024 Q3 factor is GS + JPM only and matches run 1 (0.2207). The peer ledger is byte-identical to run 1's.
- Fallbacks to B: **2025 Q1** (cutoff 2025-04-10 23:59:59: GS accepted 2025-04-14, JPM 2025-04-11 06:45, C 2025-04-15, all after the cutoff; BAC missing) and **2025 Q4** (cutoff 2026-01-14: GS accepted 2026-01-15, after the cutoff; C's prior-year operand fails the filename rule; only JPM admitted).

### 3.6 Remaining gaps

- No SEC EDGAR exhibit was opened for any operand. The archive returned HTTP 403 in run 1, and v2 did not retry.
- Y-9C first-public dates are not verified for the test period. The deadline basis is an assumption, labelled as such.
- F matches exist only for H-NII 2024 Q2 → 2025 Q2 (h=4). Eight PPNR keys are missing with reason "no matching saved F key". F/V10/ensemble were not run.
- Missing cells in forecasts: none for H-NII (9/9 candidate); H-IB 9/9 with two fallbacks; H-COMP 9/9.

## 4. Forecasts (sealed)

### 4a. H-IB EVE (IS IB, USD bn)

| Target | Status | B (RL) | SR | dA | Factor | Candidate | No-claim twin | Banks |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 2024 Q3 | forecast | 1.619 (Q2) | 0.938 | 0.172 | 0.2207 | 1.5625 | 1.4899 | GS, JPM |
| 2024 Q4 | forecast | 1.463 (Q3) | 1.318 | −0.156 | 0.3052 | 1.7399 | 1.6200 | GS, JPM |
| 2025 Q1 | **fallback to B** | 1.641 (Q4) | 1.447 | 0.178 | n/a | 1.641 | 1.641 | none (<2) |
| 2025 Q2 | forecast | 1.559 (Q1) | 1.619 | −0.082 | 0.1024 | 1.7634 | 1.7477 | C, JPM |
| 2025 Q3 | forecast | 1.540 (Q2) | 1.463 | −0.019 | 0.2558 | 1.5807 | 1.4893 | GS, JPM |
| 2025 Q4 | **fallback to B** | 2.108 (Q3) | 1.641 | 0.568 | n/a | 2.108 | 2.108 | JPM only |
| 2026 Q1 | forecast | 2.412 (Q4) | 1.559 | 0.304 | 0.3332 | 2.4126 | 2.3324 | C, GS, JPM |
| 2026 Q2 | forecast | 2.116 (Q1) | 1.540 | −0.296 | −0.4379 | 2.2171 | 2.3926 | C, GS, JPM |
| 2026 Q3 | forecast | 2.437 (Q2) | 2.108 | 0.321 | −0.5989 | 2.0146 | 2.2467 | C, GS, JPM |

Seven claim forecasts (non-zero revision in each). Two fallback rows (candidate = twin = B).

### 4b. H-NII Q h4 (NII, USD bn)

Each origin o is issued at o's Y-9C deadline; the target is o+4. Repeat-last (RL) = NII at origin. Seasonal repeat (SR) = RL at h4 by construction (alias). Fallback rows: **0**. Rows with non-zero claim revision: **9 of 9**.

| Origin → target | Fit | B = RL = SR | Candidate | No-claim twin | Claim revision (candidate − twin) |
|---|---|---:|---:|---:|---:|
| 2023 Q3 → 2024 Q3 | frozen | 2.639 | 2.578 | 2.817 | −0.239 |
| 2023 Q4 → 2024 Q4 | frozen | 2.311 | 2.712 | 2.637 | +0.076 |
| 2024 Q1 → 2025 Q1 | frozen | 2.498 | 2.819 | 2.641 | +0.178 |
| 2024 Q2 → 2025 Q2 | frozen | 3.276 | 3.292 | 3.321 | −0.029 |
| 2024 Q3 → 2025 Q3 | 2024 Q2 fit | 2.908 | 3.427 | 3.287 | +0.140 |
| 2024 Q4 → 2025 Q4 | 2024 Q2 fit | 3.102 | 3.247 | 3.165 | +0.082 |
| 2025 Q1 → 2026 Q1 | 2024 Q2 fit | 3.096 | 3.900 | 3.347 | +0.553 |
| 2025 Q2 → 2026 Q2 | 2024 Q2 fit | 3.362 | 4.040 | 3.737 | +0.303 |
| 2025 Q3 → 2026 Q3 | 2024 Q2 fit | 3.232 | 3.516 | 3.499 | +0.017 |

**PPNR (F-based, h=4):** matched on one key only, 2024 Q2 origin → 2025 Q2 target. Candidate PPNR 3.4463 = F 3.4752 + revision −0.0289. No-claim = F. RL = 4.153. Eight PPNR keys: missing, no saved F key.

### 4c. H-COMP path PPNR (carried forward, unchanged from run 1)

Candidate and twin/F values are identical to `central/test_scoring/forecast_hcomp_path.csv`.

## 5. Scores

### 5a. H-IB EVE (IS IB, USD bn)

Per target: actual, error (forecast − actual).

| Target | Actual | Candidate | err C | Twin | err twin | RL | err RL | SR | err SR | APE C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2024 Q3 | 1.463 | 1.5625 | +0.100 | 1.4899 | +0.027 | 1.619 | +0.156 | 0.938 | −0.525 | 6.8% |
| 2024 Q4 | 1.641 | 1.7399 | +0.099 | 1.6200 | −0.021 | 1.463 | −0.178 | 1.318 | −0.323 | 6.0% |
| 2025 Q1 | 1.559 | 1.641 | +0.082 | 1.641 | +0.082 | 1.641 | +0.082 | 1.447 | −0.112 | 5.3% |
| 2025 Q2 | 1.540 | 1.7634 | +0.223 | 1.7477 | +0.208 | 1.559 | +0.019 | 1.619 | +0.079 | 14.5% |
| 2025 Q3 | 2.108 | 1.5807 | −0.527 | 1.4893 | −0.619 | 1.540 | −0.568 | 1.463 | −0.645 | 25.0% |
| 2025 Q4 | 2.412 | 2.108 | −0.304 | 2.108 | −0.304 | 2.108 | −0.304 | 1.641 | −0.771 | 12.6% |
| 2026 Q1 | 2.116 | 2.4126 | +0.297 | 2.3324 | +0.216 | 2.412 | +0.296 | 1.559 | −0.557 | 14.0% |
| 2026 Q2 | 2.437 | 2.2171 | −0.220 | 2.3926 | −0.044 | 2.116 | −0.321 | 1.540 | −0.897 | 9.0% |
| 2026 Q3 | 2.159 | 2.0146 | −0.144 | 2.2467 | +0.088 | 2.437 | +0.278 | 2.108 | −0.051 | 6.7% |

Pooled (equal target weight):

| Series | n | MAE | MAPE (nonzero) | Bias | R² vs RL |
|---|---:|---:|---|---:|---:|
| Candidate (9 targets) | 9 | **0.222** | 11.10% (9/9) | −0.044 | 0.191 |
| No-claim twin | 9 | **0.179** | 8.88% (9/9) | −0.041 | 0.219 |
| Repeat-last (RL) | 9 | 0.245 | 11.95% (9/9) | −0.060 | 0 (ref) |
| Seasonal repeat (SR) | 9 | 0.440 | 21.77% (9/9) | −0.422 | −2.387 |
| Candidate, claim-active subset (7) | 7 | 0.230 | 11.73% (7/7) | −0.025 | 0.220 |
| Twin, claim-active subset (7) | 7 | 0.175 | 8.87% (7/7) | −0.021 | 0.253 |
| RL, claim-active subset (7) | 7 | 0.259 | 12.82% (7/7) | −0.045 | 0 (ref) |
| SR, claim-active subset (7) | 7 | 0.440 | 22.40% (7/7) | −0.417 | −1.967 |

Paired (candidate minus comparator; closer = smaller |error|):

| Comparison | Set | ΔMAE (bn) | R² candidate vs comparator | Candidate closer | Comparator closer |
|---|---|---:|---:|---:|---:|
| vs twin | 9 (2 ties) | +0.043 | −0.036 | 1 | 6 |
| vs twin | claim-active 7 | +0.055 | −0.044 | 1 | 6 |
| vs RL | 9 | −0.023 | 0.191 | 5 | 2 |
| vs RL | claim-active 7 | −0.029 | 0.220 | 5 | 2 |
| vs SR | 9 | −0.218 | 0.761 | 7 | 2 |

### 5b. H-NII h4 NII (USD bn)

Per origin: actual, error.

| Target | Actual | Candidate | err C | Twin | err twin | RL = SR | err RL | APE C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2024 Q3 | 2.908 | 2.578 | −0.330 | 2.817 | −0.091 | 2.639 | −0.269 | 11.4% |
| 2024 Q4 | 3.102 | 2.712 | −0.390 | 2.637 | −0.465 | 2.311 | −0.791 | 12.6% |
| 2025 Q1 | 3.096 | 2.819 | −0.277 | 2.641 | −0.455 | 2.498 | −0.598 | 9.0% |
| 2025 Q2 | 3.362 | 3.292 | −0.070 | 3.321 | −0.041 | 3.276 | −0.086 | 2.1% |
| 2025 Q3 | 3.232 | 3.427 | +0.195 | 3.287 | +0.055 | 2.908 | −0.324 | 6.0% |
| 2025 Q4 | 3.380 | 3.247 | −0.133 | 3.165 | −0.215 | 3.102 | −0.278 | 3.9% |
| 2026 Q1 | 3.556 | 3.900 | +0.344 | 3.347 | −0.209 | 3.096 | −0.460 | 9.7% |
| 2026 Q2 | 4.066 | 4.040 | −0.026 | 3.737 | −0.329 | 3.362 | −0.704 | 0.6% |
| 2026 Q3 | 4.078 | 3.516 | −0.562 | 3.499 | −0.579 | 3.232 | −0.846 | 13.8% |

Pooled (equal target weight):

| Series | n | MAE | MAPE (nonzero) | Bias | R² vs RL |
|---|---:|---:|---|---:|---:|
| Candidate (claim) | 9 | **0.259** | 7.67% (9/9) | −0.139 | 0.688 |
| No-claim twin | 9 | **0.271** | 7.81% (9/9) | −0.259 | 0.636 |
| Repeat-last (RL) | 9 | 0.484 | 13.99% (9/9) | −0.484 | 0 (ref) |
| Seasonal repeat (SR) | 9 | 0.484 | 13.99% (9/9) | −0.484 | 0 (alias of RL) |

Paired:

| Comparison | ΔMAE (bn) | R² candidate vs comparator | Candidate closer | Comparator closer |
|---|---:|---:|---:|---:|
| vs twin | −0.013 | 0.141 | 5 | 4 |
| vs RL = SR | −0.225 | 0.688 | 8 | 1 |

### 5c. H-NII PPNR and NII on the single F key (2024 Q2 → 2025 Q2, h=4, N = 1)

These are point errors on one key. They do not support a forecasting conclusion.

| Series | Forecast | Error (forecast − actual) |
|---|---:|---:|
| PPNR actual | 4.839 | — |
| PPNR candidate | 3.446 | −1.393 |
| PPNR no-claim = F | 3.475 | −1.364 |
| PPNR RL | 4.153 | −0.686 |
| NII actual | 3.362 | — |
| NII candidate | 3.292 | −0.070 |
| NII F | 3.259 | −0.103 |
| NII RL | 3.276 | −0.086 |

### 5d. H-COMP path PPNR (carry-forward, same nine rows as run 1)

Re-scored with the v2 scorer: candidate MAE 2.489, twin 2.518, RL 1.724, SR 2.424, cumulative actual 52.894. These match `central/test_scoring/score_report.md` §5a to three decimals. The H-COMP verdict is the same as in run 1 (§6).

## 6. Verdicts (descriptive only)

- **H-IB EVE.** The candidate **did not beat its no-claim twin** (MAE 0.222 vs 0.179 over 9 targets; closer in 1 of 7 claim-active quarters; R² vs twin −0.036). It **did beat repeat-last** on MAE and SSE (0.222 vs 0.245; closer in 5 of 7 claim-active quarters; R² vs RL 0.19) and beat seasonal repeat clearly. Two targets fell back to B and tie.
- **H-NII h4 NII.** The claim candidate **beat repeat-last** (MAE 0.259 vs 0.484; closer in 8 of 9 quarters; R² vs RL 0.69). It **beat its twin only marginally** (ΔMAE −0.013 bn; closer in 5 of 9 quarters; R² vs twin 0.14). A gap that small is not evidence of a claim effect. The claim model produced revisions of +0.55 bn (2025 Q1 origin) and +0.30 bn (2025 Q2 origin). Standardised with the 2024 Q2 fit's scales, the 2025 Q1 origin sits at −2.2 SD on f2 (rate × deposit-share change), −1.5 SD on f1 (rate change) and +1.5 SD on f4 (assets). No other origin exceeds |2| SD on f1–f4. Whether that 2025 Q1 extrapolation is credible is not tested here.
- **H-NII PPNR.** One key. The candidate (3.446) is slightly worse than F/no-claim (3.475) and well short of RL (4.153) against actual 4.839. No conclusion.
- **H-COMP (carry-forward).** Unchanged from run 1: marginal gain over the no-claim twin (MAE −0.029 bn), no gain over repeat-last in any quarter.
- Overall: zero promotions. The test period was already used to choose F. Nothing here supports a claim that any model is more accurate than another out of sample.

## 7. Deviations

1. **Run-1 report read before building v2.** I read `central/test_scoring/score_report.md` (run 1), which displays test-period actuals for NII and PPNR. No forecast design or rule was chosen from those values. The v2 rules come from the lead decisions and the frozen recipe. The test period is already contaminated for F, as recorded.
2. **Post-cutoff DGS3MO from FRED.** The repo has no DGS3MO daily values after 2024-06-28. A network download of FRED `DGS3MO` for 2024-06-01 to 2025-06-30 was used (new input, hashed, label `assumption_market_data_unrevised`). No ALFRED or H.15 vintage was retrieved.
3. **Balance file for D and L.** The lines file has no deposits or loans, so D and L come from the repo-root `Morgan_Stanley_Balance_Sheet.csv` (through 2026 Q3). Total assets equal the lines file exactly for all origin quarters (§3.2).
4. **Gate on quarterly files.** The fee-bridge CSV contains quoted multi-line fields, so a raw-line gate is unsafe. The adapter parsed the whole file in memory and kept only quarters up to 2026 Q2 (the 2026 Q3 row was discarded before use). The scorer later read the 2024 Q3–2026 Q3 IS IB rows as actuals, after the freeze.
5. **Peer operand rule.** The run-1 filename-date and accession rule is carried forward. It is not in the brief, and it is what excludes Citi (§3.5). Sensitivity was not run, because running it after the outcome read would breach decision 3.
6. **EVE dates from the 8-K register,** not from `ms_clock.csv` (which ends at 2024 Q2) or `deadlines.csv` (which starts at 2026 Q4). This matches run 1.
7. **Issue time for H-NII.** Issue time is set to the origin's Y-9C deadline (decision 2). The frozen code takes report-quarter inputs and uses a 4-quarter-ahead target, so no number changes.
8. **H-COMP not re-reproduced in v2.** Its inputs are unchanged, and the re-scored numbers match run 1.
9. **XBRL cross-check discrepancy.** Run 1 stated that the XBRL MS IB gap is 7.9–15.7% over the 42 overlap quarters. This recomputation gives 4.4–15.7% for 2014–2024 Q2 and 6.8–9.8% for 2024 Q1–2026 Q3. I have not reconciled the lower bound, but it does not change any input, which is taken from IS IB only.
10. **Numerical.** The adapter is pure Python and reproduces the frozen numpy fits through their predict formula. The in-period checks match to 0.0.

## 8. Limitations

- Descriptive only. Test period previously used to choose F. No promotion, no inference about independent accuracy.
- Small samples: H-IB 9 targets (7 with a claim), H-NII 9 targets, PPNR 1 key. No confidence intervals.
- Peer operands are release-panel values, not checked against exhibits. Citi and BAC are excluded or missing in several quarters.
- Y-9C availability uses the deadline basis, not verified first-publication dates.
- DGS3MO vintage is an assumption (decision 2).
- The IS IB perimeter is the fee-bridge perimeter. The XBRL series runs about 7–10% higher and is a different series.

## 9. Files (`central/test_scoring_v2/`)

- Forecasts: `forecast_hib_eve_v2.csv`, `forecast_hnii_h4_v2.csv`, `forecast_hcomp_path_v2.csv`
- Inputs: `input_ledger_ms_is_ib_v2.csv`, `input_ledger_ms_is_ib_admitted_v2.csv`, `input_ledger_peer_ib_v2.csv`, `input_ledger_dgs3mo_quarterly_v2.csv`, `input_ledger_ynine_balance_nii_v2.csv`, `input_ledger_eve_clock_v2.csv`, `input_repro_hnii_frozen_origins_v2.csv`, raw download `inputs/DGS3MO_fred_2024-06-01_2025-06-30.csv`
- Manifest (sealed before the outcome read): `prediction_manifest_v2.json`
- Actuals (after freeze): `input_ledger_ms_is_ib_actuals_v2.csv`
- Scores (all carry the label): `score_hib_eve_v2_per_target.csv`, `score_hnii_h4_v2_per_target.csv`, `score_hnii_h4_v2_ppnr_key.csv`, `score_hcomp_path_v2_per_lead.csv`, `score_v2_summary.csv`, `score_v2_paired.csv`, `score_v2_verdicts.csv`
- Evidence: `score_outcome_evidence_manifest_v2.json`
- Code: `build_test_forecasts_v2.py`, `score_test_v2.py`
- Hashes of all files: `artifact_hashes_v2.sha256`
