# Post-test diagnosis: why the frozen PPNR forecast (origin 2024 Q2) failed

**POST-TEST DIAGNOSIS.** The 2024 Q3 – 2026 Q3 window was spent by the FINAL primary test. Every number below uses realized outcomes. Nothing here is clean out-of-sample evidence, and no finding should be read as validation of a model.

Tags used on every claim:
- **[HS]** hindsight: uses realized 2024 Q3 – 2026 Q3 values, so it could not have been known at the origin.
- **[RT]** real-time-usable: the method uses only information available at the 2024 Q2 origin. Its score is still post-test.

Units: USD bn. "Error" = forecast minus actual. Cumulative means nine quarters, 2024 Q3 – 2026 Q3, unless stated.

Model that was diagnosed: **"GDP, credit and labor vintages"** (primary FINAL test model), `research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv`, SHA-256 `0ef10b36…dc63fd`. Re-run reproduces the file to 5e-14.

---

## 1. Headline numbers (numbers first)

| Series | Frozen forecast | Actual | Error (fc − act) |
|---|---:|---:|---:|
| Net interest income (NII) | 29.38 | 30.78 | −1.40 |
| Noninterest income (NIR) | 104.25 | 133.72 | **−29.46** |
| Noninterest expense (NIE) | 103.40 | 111.60 | −8.20 (under-forecast) |
| PPNR = NII + NIR − NIE | 30.23 | 52.89 | −22.66 |

Main findings:

1. **[HS]** The NIR miss sits in three Y-9C lines. Trading (A220) is 43% of the −29.46, C888 (investment-banking/advisory, mostly asset-management fees) 37%, and brokerage (C886) 15%. The three together are 95%. See §2.
2. **[HS]** Realized input paths explain little. Replacing all six input paths (GDP, credit, vacancies, wages, equity, CPI) with realized values removes 4.07 of the NIR miss (13.8%). The residual −25.39 is structural. See §3.
3. **[HS]** Equity is the one large input (one-at-a-time +4.56, 15.5% of the miss). The frozen model sets future equity to zero, which is the real-time random-walk choice. See §5.
4. **[HS]** The structural gap is balance-sheet scale. The frozen NIR path and gross interest lines are tied to the origin balance sheet. Total assets rose 39.6% from 2024 Q2 to 2026 Q3 (+17.9% on the test-period average). A training-mean NIR/assets ratio applied to realized assets cuts the NIR miss to −8.91. See §8.
5. **[RT]** The GDP sign is counter-intuitive in both specifications: both fitted GDP coefficients are negative. Realized GDP lowers NIR by 0.59 cumulatively (2.0% of the miss). It is not the explanation. See §4.
6. **[RT]** About −3.2 of the NIR miss comes from the level anchor in the NIR equation. The anchor averages the origin level with the 8-quarter mean, which is 11.03 against 11.75 at origin. See §4 and §8.
7. **[HS]** NIE: the 75%-weight autoregressive NIE path accounts for −5.0 of the −8.20. Compensation followed revenue (its ratio to NIR+NII averaged 0.41), but the revenue pass-through is only the second piece. See §6.
8. **[HS]** NII is small only on a net basis. Both gross lines missed by 17–20% (II −23.55, −16.7%; IE −22.15, −20.0%). Net NII is −1.40. See §7.

---

## 2. Q1. Which NIR lines missed? [HS]

The frozen model has no line split. Attribution is therefore to the flat 2024 Q2 base, which is the frozen path's carry-forward benchmark (NIR 11.748 per quarter). Source: `nir_line_errors.csv`.

| Y-9C line | 2024 Q2 level (per qtr) | Realized 9-qtr sum | Flat-base 9-qtr sum | Growth vs flat base | Growth % | Share of frozen NIR miss |
|---|---:|---:|---:|---:|---:|---:|
| A220 trading | 2.770 | 37.53 | 24.93 | **+12.60** | +50.5% | **42.8%** |
| C888 investment banking, advisory, asset-management fees | 6.176 | 66.46 | 55.58 | **+10.87** | +19.6% | **36.9%** |
| C886 securities brokerage | 1.987 | 22.37 | 17.88 | **+4.49** | +25.1% | **15.2%** |
| Other 12 lines (net) | 0.815 | 7.36 | 7.34 | +0.02 | +0.3% | 0.1% |
| **All NIR lines** | **11.748** | **133.72** | **105.73** | **+27.98** | +26.5% | **95.0%** |
| Frozen path below flat base | — | 104.25 | 105.73 | −1.48 | — | 5.0% |
| **Frozen NIR error** | | | | | | **−29.46 = 100%** |

- The line sum equals BHCK4079 to 1e-14, and the quarterly values match the approved outcome split exactly.
- **Data check:** the 2025–26 lines come from `y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv`. The 40 cross-checked items for 2024 Q3 and Q4 match the raw FFIEC bulk archives in the repo exactly (`derived/crosscheck_2024_archives.csv`). The archives stop at 2024 Q4, so 2025–26 were not re-extracted from raw files.
- **Caveat on C888:** the approximate asset-management share (about 80%, from `hypothesis_tests/t0_line_mapping.md`, three checked quarters) implies about +8.7 of the growth. This is a memo estimate only.
- Trading revenue averaged 4.17 per quarter against 2.77 at origin. The t0 mapping ties C888 mostly to asset-linked fees, which fits the asset and equity story in §5 and §8. The driver of C886 (brokerage) was not tested here.

---

## 3. Q2. Input error vs model structure [HS]

Method: `scripts/02_rerun_frozen_equations.R`. The frozen NIR and NIE equations are copied with the coefficients estimated in the 32-quarter window ending 2024 Q2, unchanged. Only the future input paths are replaced. Each replaced path is the realized value of the same series, on the same timing convention. Net interest is held at the frozen path. Source: `input_vs_structure.csv`, `derived/rerun_all_subsets_summary.csv`, `derived/shapley_by_group.csv`.

| Realized input path | NIR error | Change vs frozen | Share of frozen NIR miss removed | NIE error |
|---|---:|---:|---:|---:|
| None (frozen) | −29.46 | — | — | −8.20 |
| GDP only | −30.05 | −0.59 | −2.0% | −8.26 |
| Credit (NFCI) only | −28.98 | +0.48 | +1.6% | −8.15 |
| Vacancies only | −30.00 | −0.53 | −1.8% | −8.26 |
| Wages only | −29.30 | +0.16 | +0.6% | −8.18 |
| **Equity only** | **−24.90** | **+4.56** | **+15.5%** | −7.70 |
| CPI only | −29.46 | 0.00 | 0.0% | −8.26 |
| **All six realized** | **−25.39** | **+4.07** | **+13.8%** | **−7.82** |

**Shapley decomposition** of the all-realized change (sums exactly to +4.07 for NIR):

| Group | Shapley NIR change (bn) | Share of the 4.07 | Shapley NIE change (bn) |
|---|---:|---:|---:|
| Equity | +4.56 | 112% | +0.50 |
| Credit | +0.48 | 12% | +0.05 |
| Wages | +0.16 | 4% | +0.02 |
| GDP | −0.59 | −15% | −0.06 |
| Vacancies | −0.53 | −13% | −0.06 |
| CPI | 0.00 | 0% | −0.07 |

**Reading.**
- **[HS]** Input errors, taken together, move NIR by only 4.07. The residual 25.39 (86% of the miss) is structure.
- **[HS]** For NIE, all realized inputs remove only 0.38 of the 8.20 (4.6%). The expense miss is structural, not an input error.
- **[HS]** Equity is the only input with a large effect. Its one-at-a-time effect exceeds the total because the other inputs net to about −0.5 (GDP, vacancies and credit together −0.64, wages +0.16).
- **[RT]** The frozen model zeroes future equity. Under a random-walk forecast of equity this is the best real-time assumption, so the 4.56 was not available at origin.
- **Not replaced:** net interest. Its only route into NIE is through n = II − IE in the cost bridge. Realizing net interest would add about 0.15 to NIE. This is a hand calculation from the formula (0.25 weight × share 0.435 × 1.40), not a re-run.
- **CRE** (Fed series to 2025 Q4, 2026 set to zero) adds +0.15 to NIE. Negligible.

---

## 4. Q3. The GDP sign and the downward NIR path

**Fitted GDP coefficients at the 2024 Q2 origin** (`derived/nir_fitted_coefficients_2024Q2_origin.csv`; NIR change in bn per quarter per 1 pp of the GDP driver):
- 2% gap-change specification: **−0.0553**
- Hamilton specification: **−0.0418**

Both are negative. Higher GDP growth lowers the NIR increment. **[RT]** The sign was in the frozen equation at origin. `README.md` checkpoint 8 had already flagged both negative at the final origin. Its non-negativity restriction raised NIR MAPE in the historical scores, so the frozen model kept the unrestricted coefficients (`nonnegative_gdp = FALSE`).

**Realized GDP.** Realized GDPC1 growth averaged about 0.6% per quarter over 2024 Q3 – 2026 Q3 (range 0.04–1.05).
- **[HS]** With realized GDP as the only change, NIR moves by **−0.59 cumulatively**, growing from −0.02 per quarter (2024 Q3) to −0.09 (2026 Q3). The GDP path lowers NIR in the realized period, so the negative sign hurts in this window.

**Decomposition of the frozen NIR path** (change from origin level 11.748; exact linear accounting, `derived/nir_path_decomposition_frozen_and_gdp_realized.csv`). At 2026 Q3, the total change is −0.157:

| Term | Contribution at 2026 Q3 (bn) | Share of the −0.157 |
|---|---:|---:|
| Level anchor, 0.5 × (8-quarter mean − origin) | −0.357 | 228% |
| GDP (projected) | −0.080 | 51% |
| Wages (projected) | −1.772 | — |
| Intercept (drift) | +1.839 | — |
| Momentum (lagged change) | +0.131 | — |
| Vacancies | +0.109 | — |
| Credit | −0.028 | — |
| Equity | 0 | — |

**Reading.**
- **[RT]** About half of the frozen path's decline at horizon 9 is the GDP term (−0.080 of −0.157). The level anchor alone is more than the whole decline. Intercept and wages nearly cancel (+1.84 vs −1.77). Their sum is +0.07.
- **[HS]** Under realized GDP the GDP term would have been −0.173 at 2026 Q3, roughly double the projected drag.
- The decomposition is accounting within the frozen linear equations. It is not a causal estimate.

---

## 5. Q4. Equity channel counterfactual

Method: `scripts/03_equity_counterfactual.R`. Equation estimated on the 32 quarters 2016 Q3 – 2024 Q2 only: y_t = 100·NIR_t / Assets_t, regressed on y_{t−1} and 100·Δlog(NASDAQ quarter-end). Assets are Y-9C quarter-end total assets (BHCK2170), which match the frozen balance-sheet file to zero difference.

Fit (N = 32): intercept 0.772 (SE 0.148); own lag 0.186 (SE 0.152); Δlog NASDAQ **0.00449 (SE 0.00121, t = 3.7)**; R² 0.33; residual sd 0.070 pp. Training mean ratio 0.970%. A 1% equity move shifts NIR by about 0.054 bn per quarter.

Assets paths. The real-time asset trend is 1.19% per quarter, the 32-quarter training average. Realized assets are hindsight.

| Scenario (cumulative NIR forecast) | Forecast | Error vs actual 133.72 | Evidence |
|---|---:|---:|---|
| Frozen model | 104.25 | −29.46 | [RT] forecast, scored post-test |
| Flat equity (random walk), random-walk assets | 103.56 | −30.15 | [RT] |
| **Flat equity, trend assets** | **109.95** | **−23.76** | [RT] method; specification chosen after seeing the test miss |
| Realized equity, random-walk assets | 106.27 | −27.44 | [HS] equity only |
| Realized equity, trend assets | 112.86 | −20.86 | [HS] equity only |
| Flat equity, realized assets | 122.05 | −11.67 | [HS] scale only |
| Realized equity, realized assets | 125.35 | −8.36 | [HS] |
| Benchmark: training-mean ratio × realized assets | 124.80 | −8.91 | [HS] |

Robustness with the Fed Dow Jones TSM series (the frozen model's own equity series; 2026 via S&P 500 splice): flat/RW −29.69; realized/RW −27.18 (+2.5 from equity); flat/trend −23.27; realized/trend −20.59 (+2.7 from equity). C888/assets variant (C888 actual 66.46): flat/trend −11.12; realized/trend −9.03.

**Answer to Q4.**
- **[RT] A real-time equity channel gives no gain.** A random-walk equity forecast has zero change. That reproduces the frozen model's zero-equity assumption, and the frozen NIR is not improved by that equation.
- **[HS] Hindsight equity would have helped by 2.5–2.9** in this NIR/assets equation. The frozen-structure estimate is 4.6 (§3). The two bracket the equity channel at roughly 2.5–4.6 of the 29.46 miss.
- **[RT, post-test choice]** The largest real-time-usable gain is the balance-sheet trend: −23.76 versus −29.46, a 5.7 improvement. It was chosen after seeing the miss, so it is a diagnostic, not a validated fix.
- The trend growth rate is high. The 2016–24 window had about 4.8% a year of asset growth. Whether it persists is not testable here.

---

## 6. Q5. Expense side [HS]

Method: `scripts/04_compensation_nie.R`. Compensation is Y-9C BHCK4135 (salaries and employee benefits), decumulated from YTD. The frozen NIE components (compact AR path, bridge, compensation share, inflation factor) come from the re-run.

| Ratio | Training window (2016 Q3 – 2024 Q2) | Realized (2024 Q3 – 2026 Q3) | Model share |
|---|---:|---:|---:|
| Compensation / NIR | 0.532 | 0.501 | — |
| NIE / NIR | 0.874 | 0.835 | — |
| Compensation / (NIR + NII) (model's share rule) | 0.440 | 0.407 | 0.435 |
| NIE / (NIR + NII) | 0.723 | 0.678 | — |

**Decomposition of the frozen NIE error (−8.20)** (`derived/compensation_nie_totals.csv`):
- Frozen NIE = 0.75 × AR compact path + 0.25 × cost bridge.
- AR compact path alone: −6.66 cumulative, so 0.75 × −6.66 = **−5.00 (61% of the NIE miss)**.
- Cost bridge (frozen revenue): −12.80 cumulative, so 0.25 × −12.80 = −3.20 (39%). Within the bridge:
  - revenue pass-through to compensation (frozen NIR and NII too low): **−13.43**, i.e. −3.36 of the NIE error (41%);
  - compensation ratio overshoot (share 0.435 against realized ~0.41): +4.60, i.e. +1.15 (−14%);
  - non-compensation NIE: −3.98, i.e. −0.99 (12%).
- A full-weight bridge with realized revenue gives an error of **+0.63**. The bridge is almost exact once revenue is right.

**Answer.** Compensation did follow revenue. Its ratio to NIR+NII averaged 0.41 (0.38–0.44 by quarter, against a model share of 0.435), and it rose with the NIR surge. But it is not the main cause of the NIE miss. The largest piece is the 75%-weight autoregressive NIE path, which ignores revenue (−5.0 of −8.2). Revenue pass-through is second (−3.4). Non-compensation expense grew faster than the model (−1.0). NIE/NIR actually fell, so the expense side did not blow out relative to revenue.

A side effect: the NIE under-forecast partly offset the NIR miss in PPNR (+8.20). The PPNR error of −22.66 is −29.46 (NIR) + 8.20 (NIE) − 1.40 (NII).

---

## 7. Q6. Net interest [HS]

Net interest is small: forecast 29.38 against actual 30.78, an error of **−1.40 (−4.5%)**. It contributes −1.40 of the −22.66 PPNR error (`derived/nii_check.csv`).

But the gross lines are not fine:
- Interest income forecast 117.81 against actual 141.35: **−23.55 (−16.7%)**.
- Interest expense forecast 88.42 against actual 110.57: **−22.15 (−20.0%)**.

The two gross misses offset in the net by construction (the frozen model sets gross lines as a midpoint ± half the net). The gross lines are scaled to the origin balance sheet (`assets[o]` in `origin_model.R`). Test-period assets averaged 17.9% above origin, close to the 17–20% gross misses. So NII's small net error is partly coincidence, and the same scale omission appears in the gross lines.

---

## 8. Structural findings beyond the six questions

**A. Balance-sheet scale [HS].** Frozen NIR and gross interest lines are built on the origin balance sheet, with no asset-growth term.
- Assets: 1,212 (2024 Q2) → 1,692 (2026 Q3), +39.6%. Test average 1,429, +17.9%.
- NIR: 11.75 → 16.25 per quarter, +38%. NIR/assets pooled over the test window was 1.040%, against a 0.970% training mean. Most of the NIR increase is scale, with a smaller ratio shift.
- The frozen project already considered this. `README.md` checkpoint 19 tested an evolving balance sheet. It improved all-origin total-asset MAE (87.3 → 81.4) and net-interest MAE (327m → 306m), but worsened later-seven asset MAE (57.4 → 69.0), and the candidate kept assets frozen. The test shows the frozen choice missed about 20 of NIR scale in this window [HS]. The historical evidence was mixed, not a clear rejection.

**B. Level anchor [RT method, scored post-test].** The NIR forecast uses a half-weight on the 8-quarter mean. That mean is 11.03 against 11.75 at origin. It lowers NIR by 0.357 per quarter, or −3.22 over nine quarters. Removing it would reduce the NIR miss by 10.9%.

---

## 9. Limitations

- **Spent test.** All numbers are post-test. The same nine quarters were used to pick the balance-sheet trend and the equity specification. Treat the choices as hypotheses.
- **Realized inputs are latest vintages.** FRED GDPC1, NFCI credit, JOLTS, unemployment and CIU wages were downloaded as latest vintages. ALFRED vintages for 2024 Q3 – 2026 Q3 were not pulled, so the real-time revisions of those inputs are not reproduced.
- **Equity proxy.** Dow Jones TSM is not on FRED, and WILL5000INDFC returned HTTP 404. For 2026 Q1–Q3 the Fed series was spliced with S&P 500 quarter-end growth. Over 2024 Q3 – 2025 Q4 the proxy tracked the Fed series within about 0.6 pp per quarter (`derived/build_checks.txt`). The equity counterfactual uses NASDAQ quarter-end, which is fully public.
- **CRE.** Fed CRE is available to 2025 Q4 only. The CRE sensitivity sets 2026 to zero. The effect is +0.15, negligible.
- **Net interest held at frozen path.** Rates and the balance-sheet paths that feed net interest were not replaced. The effect on NIE is about 0.15 (hand calculation).
- **Line definitions.** Only C888 and C886 are checked against the t0 mapping, and only for three quarters. The other line descriptions follow Y-9C mnemonics and were not verified here.
- **Decomposition is accounting, not causation.** Every contribution is linear bookkeeping within the frozen equations.
- **Sample size.** The equity equation has 32 observations and R² 0.33. The assets trend comes from one window.
- **Shapley.** Exact over six groups (64 subsets). Interaction effects are small, since the one-at-a-time effects sum to 4.08 against a total of 4.07.

---

## 10. Design implications for a new model frozen at origin 2026 Q3

These are design recommendations. The evidence behind them is post-test, so each is a hypothesis for the new holdout.

1. **Make balance-sheet scale explicit.** Model NIR and gross interest income and expense as ratios to a projected asset path, with the asset path stated and sensitivity-tested. This is the largest structural gap in this diagnosis (about 20 of the NIR miss with realized assets [HS]). Use the origin-quarter balance sheet only as a baseline.
2. **Justify or drop the 8-quarter-mean anchor in NIR.** It cost about 3.2 of NIR over nine quarters here. Fix its weight with a pre-committed rule, not by fit to the test window.
3. **Forecast NIR by line and treat equity as a stated scenario driver.** Trading (A220), C888 (asset-linked advisory and management fees) and brokerage (C886) account for almost all of the miss. Keep a real-time base with flat equity, but publish a band for ±1 standard deviation of equity. The hindsight equity effect is 2.5–4.6 over nine quarters, so the zero-equity assumption is a material choice that should be visible.
4. **Tie NIE to revenue at a defensible weight, and monitor the components.** The 75%-weight autoregressive NIE path caused most of the expense miss, while a full-weight revenue bridge with realized revenue was within 0.6. Either justify the autoregressive weight on pre-committed grounds or reduce it. Track compensation/(NIR+NII) (0.41 on average in the test window, 0.38–0.44 by quarter) and non-compensation NIE separately.
5. **Protect the holdout and the sign checks.** The 2024 Q3 – 2026 Q3 window is now training and diagnostic data. A model frozen at 2026 Q3 needs a new holdout starting 2026 Q4, or rolling-origin validation that excludes the spent window. Archive every input with its vintage date. Add a sign gate for GDP, since both fitted GDP coefficients were negative and the sign was kept without a test.

---

## 11. Files

Deliverables (in this folder):
- `DIAGNOSIS.md` (this file)
- `nir_line_errors.csv` (Q1)
- `input_vs_structure.csv` (Q2, with Shapley and structure rows)
- `equity_counterfactual.csv` (Q4, quarterly long format), `equity_counterfactual_summary.csv` (Q4 totals)

Scripts (`scripts/`, run in this order from the repo root):
- `01_build_inputs.py`: Y-9C YTD→quarterly and realized macro inputs (stdlib, `python3 -I`)
- `03a_equity_series.py`: quarterly equity series (stdlib)
- `02_rerun_frozen_equations.R`: frozen NIR/NIE re-run, verification, all 64 input subsets, Shapley, GDP decomposition, CRE check (`Rscript --vanilla`)
- `03_equity_counterfactual.R`: equity and assets counterfactual (`Rscript --vanilla`)
- `04_compensation_nie.R`: compensation and NIE decomposition (`Rscript --vanilla`)
- `05_nir_lines_and_nii.py`: line errors and net interest check (stdlib)
- `06_make_input_vs_structure.py`: assembles `input_vs_structure.csv` (stdlib)
- `07_crosscheck_2024_archives.py`: cross-check against the 2024 FFIEC archives (stdlib, read-only)

Data (`data_public/`, with `download_log.csv`): FRED GDPC1, NASDAQCOM, SP500, NFCICREDIT, JTSJOL, UNEMPLOY, CIU202520A000000I, CPIAUCSL, COMREPUSQ159N (downloaded 2026-11-26; WILL5000INDFC HTTP 404 logged).

Derived (`derived/`): realized input panel, quarterly Y-9C lines, equity series, re-run outputs (`rerun_all_subsets*.csv`, `rerun_quarterly_paths.csv`, `rerun_checks.txt`), GDP decomposition, compensation decomposition, equity fits, net-interest check, cross-check, build checks.
