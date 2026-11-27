# VAR screen: final-database re-run and lagged-denominator sensitivity

Prepared 2026-11-27. Model that ran the analysis: Claude Haiku 5.5 (`claude-haiku-5-5`). Python 3.9.6, NumPy 2.0.2, pandas 2.3.3, SciPy 1.13.1. Nothing committed. No original file in `var_screen/` was changed.

Runs compared:

| Label | Folder | What it is |
|---|---|---|
| (a) | `var_screen/full/` | Original run, earlier partial database (40 singles, 200 BH tests) |
| (b) | `var_screen/full_v2/` | Same unchanged script, final database (44 singles, 220 BH tests) |
| (c) | `var_screen/v2/lagged_denominator/` | Final database; every bank ratio divided by the previous quarter's total assets |

---

## 1. Plain-language summary

**The database update changed almost nothing that matters.** Among the 800 single-driver rows present in both (a) and (b), every R², FEVD share and raw p-value is identical. Among the 175 ranked candidates present in both, the relative order is identical. Only the BH/BY q-values and the absolute ranks shift, because the family grew and new candidates were inserted. The only new leader is `unemployment_gap_kcfed`, which takes NIR rank 1 from `baa_corporate_spread` by 0.08 percentage points (41.0% vs 40.9% four-quarter out-of-sample R²). That is a tie, not a finding. The pair results are identical to the original run. BH still retains one survivor (PPNR / `natural_unemployment_rate_cbo`, q = 0.018 against 0.017 before, because the family grew from 200 to 220 tests). BY retains none.

**Lagging the denominator moves the bank-level numbers, but not the headline.** BH still keeps one survivor, the same PPNR driver (q = 0.015). BY keeps none. Three things move:

- **The bank-only baseline.** This is the "+38% / +34%" figure you asked about. The bank-only R² at h = 4 is 38.4% for NIR and 34.2% for NIE in (a) and (b). In (c) it is 27.7% for NIR and 36.9% for NIE. The NIR baseline falls because both the autoregressive benchmark and the VAR become relatively worse against repeat-last on the lagged target (SSE relative to repeat-last rises from 0.62 to 0.72 for the AR and from 0.59 to 0.71 for the VAR, `baa_corporate_spread` row).
- **The count of nominally significant tests.** It rises from 14 to 26, against about 11 expected under the null. Fifteen tests gain significance and three lose it. Eight of the gains are C888 (fee line) against real-activity and inflation drivers (GDP growth, GDP gap, payrolls, CPI, bank-loan growth). The count is not evidence of signal: the tests share outcomes and origins, and BY keeps none.
- **The pair shortlist.** `cpi_inflation_qoq_ann` and `fed_funds_rate` drop out, and `gdp_growth_minus_potential` and `ms_deposits_interest_bearing` enter. Thirteen of the 28 pairs are replaced.

**Balance-sheet drivers.**

- `ms_subordinated_debt` is the most stable Morgan Stanley result. Its nominal p-value is below 0.05 for NIE (0.0014 / 0.0014 / 0.0026 across a / b / c), PPNR (about 0.016) and NNI (about 0.02–0.03). Its rolling fits have no unstable origins for NIE, PPNR or NNI (C888 has 1 to 3). It survives none of the multiplicity corrections. Its out-of-sample R² is below the bank-only baseline for NIE and NNI in every run, so the significance is in-sample only.
- `ms_total_assets` is never significant (raw p 0.23 to 0.99). Its R² moves with the denominator: NIE rises from 26.2% to 33.0%, NIR falls from 36.7% to 24.5%.
- `ms_securities_afs` gains significance for NIE under (c) (p 0.14 → 0.04). `ms_loans_held_for_investment` loses it for NIR (0.036 → 0.071), and `ms_reverse_repos` loses it for C888 (0.019 → 0.114).
- `ms_fee_based_client_assets` is coverage-restricted (15 origins), so it is outside the common ranking. Its raw p-values still move: PPNR 0.065 → 0.048 and NIR 0.035 → 0.020.

**Robust to the denominator choice:** the BH survivor (PPNR / natural unemployment), the in-sample significance of `ms_subordinated_debt` for NIE, PPNR and NNI, the zero BY count, the database-update invariance of the ranking, and the fact that PPNR is poorly forecast by every single driver. The best one, natural unemployment CBO, reaches R² at h = 4 of 0.3% to 5.7%, against bank-only values of −156% to −184%.

**Not robust to the denominator choice:** the bank-only baselines for NIR, NIE, NNI and C888; the leading drivers for NIR, NIE and C888; the R² levels; the nominal significance count; the C888 significance pattern; the pair shortlist.

**The larger fragility is not the denominator. It is rolling-VAR stability.** For natural unemployment CBO, 18 of 26 rolling origins in (b) have a companion root of 1.00–1.04. Its four-quarter R² for NIE is 42.9% using all origins and 16.7% using only the 8 stable ones. The unemployment-gap drivers are affected in the same way. In (c) the three NIR GDP-growth drivers show R² of −114% to −176%. That collapse comes from a single unstable origin. With that origin dropped, the three drivers score 31% to 32%. The screen retains unstable forecasts by design, so the leaderboard for NIR, NIE and C888 rests substantially on near-unit-root VARs. This needs a decision regardless of which denominator you choose (see section 6).

---

## 2. Re-run on the final database (task 1)

Command (run from repo root; `--out` is resolved against the working directory):

```
python3 research_regimes_20261126/var_screen/run_screen.py --out research_regimes_20261126/var_screen/full_v2
```

The script was not modified. It already has `--out`, so no copy was needed. Output: `var_screen/full_v2/`. Runtime 43 s with 199 bootstrap draws per full training fit (seed 20261127, same as the original).

Database state (from `driver_database/`):

- 60 metadata IDs, 87 quarters, 540 post-cutoff rows masked (the original run masked 522).
- 44 single drivers fitted (original: 40). Status counts:
  - `eligible_for_fit_attempt`: 44
  - `no_training_values`: 10 (the 10 IDs left empty by the failed FRED downloads: `treasury_2y`, `spread_2y_10y`, `core_cpi_inflation_yoy`, `high_yield_oas`, `nfci_broad`, `house_prices_log`, `wti_oil_log`, `broad_dollar_log`, `bank_deposits_growth_yoy`, `money_market_fund_assets_log`; not fetched, as instructed)
  - `analytically_equivalent_driver`: 4 (`gdp_level_log`, `bank_loans_log`, `sp500_log_level`, `nasdaq_log_level`)
  - `two_sided_filter_uses_future_gdp`: 1 (`gdp_gap_hp_fullsample`)
  - `unknown_transform`: 1 (`corporate_equity_issuance_flow`, see limitations)
- 220 BH tests (44 singles × 5 targets, main specification), expected 11 nominal rejections under the null, observed 14.

What changed in the driver audit between (a) and (b):

- Four drivers became eligible because their data were completed: `cre_prices_yoy`, `finance_wage_growth_yoy`, `natural_unemployment_rate_kcfed` and `unemployment_gap_kcfed`. The last two are new IDs. `unemployment_gap_kcfed` now leads NIR and is second for NIE.
- `corporate_equity_issuance_flow` changed status from `no_training_values` to `unknown_transform`. Its stored-transform label changed from `diff` to `none`, so the screen no longer applies a transform and does not score it.
- `sp500_realized_vol_q` had its stored-transform label changed from `gap method` to `none`. Its screen transform is still `as_is`, so its results are identical.

**Full-sample HP gap confirmed excluded.** `screen_data.py` sets `exclusion_reason = two_sided_filter_uses_future_gdp` for `gdp_gap_hp_fullsample`, and its snapshot returns all-NaN. It therefore cannot enter the pilot shortlist, the anchor selection, the rankings or any fit. The one-sided `gdp_gap_hp_recursive` and the Hamilton gap remain eligible, as the design requires.

Pair results in (b) are identical to (a). The 8-driver shortlist and all 28 pairs are unchanged, and every column of the 560 pair rows matches exactly.

---

## 3. Lagged-denominator variant (task 2)

**Definition.** The bank ratio for quarter *t* is outcome_t / TotalAssets_(t−1) × 10⁴ instead of outcome_t / TotalAssets_t × 10⁴. The outcomes (NIR, NIE, PPNR) and C888 numerators are unchanged. NNI is still NIR − NIE.

**Consequences for the sample.** The 2009 Q1 target is undefined because the lines extract starts in 2009 Q1 and has no 2008 Q4 assets. Target levels therefore start 2009 Q2. Change models start one quarter later. Nothing else in the sample changes.

**Drivers.** No driver in the final database is scaled by total assets. The MS balance-sheet IDs are USD-billion stocks that receive log differences. `ms_total_assets` is itself a stock, and `ms_equity_capital` is a difference of two stocks. The check is coded: `asset_scaled_drivers()` scans names, units and IDs for ratio-to-assets patterns, returns an empty list, and the run refuses to continue with the lagged setting if any driver is flagged. Driver transforms, lags and the rest of the pipeline are unchanged.

**Validation.**

- Lagged ratios match a direct recomputation from the raw outcome and lines files to within 4 × 10⁻¹⁴.
- The copied script in `--asset-timing same` mode reproduces `full_v2` exactly. Maximum absolute numeric difference is 0.0 across `results_single.csv`, `results_pairs.csv`, `bank_ratios_bps.csv` and `driver_audit.csv` (`copy_check_same_denominator/`).
- The base-R checks (`verify_screen.R`) pass on both (b) and (c). The timing verifier passes on (b). Outputs are saved in `v2/verify_*.txt`.

**Mechanical-link question.** `ms_total_assets` has a one-quarter publication lag, so its growth enters the model one quarter after its quarter. The screen's same-quarter timing therefore never placed the asset-growth term in the same regression row as the target ratio. The lagged denominator changes which quarter's assets the target divides by, but I could not establish a clean mechanical link from the data. The descriptive correlations (`comparison_denominator_diagnostic.csv`) are not consistent with a single dominant identity. For NIR, the correlation of the target's log change with same-quarter asset growth is +0.34 under the same-quarter denominator and +0.46 under the lagged one. I draw no conclusion from them.

**Correlation of quarterly target changes between (b) and (c):** NIR 0.95, NIE 0.94, PPNR 1.00, C888 0.79. C888 is the most denominator-sensitive target.

---

## 4. Comparison tables

### 4.1 Summary counts

| Run | BH family | Expected nominal under null | Nominal raw p < 0.05 | BH survivors (q ≤ 0.05) | BY survivors (q ≤ 0.05) | Pair nominal p < 0.05 (primary) |
|---|---:|---:|---:|---:|---:|---:|
| (a) original | 200 | 10.0 | 14 | 1 | 0 | 17 |
| (b) re-run, final DB | 220 | 11.0 | 14 | 1 | 0 | 17 |
| (c) lagged denominator | 220 | 11.0 | 26 | 1 | 0 | 21 |

The 20,000-run null simulation in the original design gives an average of 0.056 BH survivors (a), 0.055 (b) and 0.055 (c). Pair BH survivors are zero in all three runs (pairs are exploratory).

### 4.2 Leading single drivers per target (primary specification: one lag, levels, rank 1 and 2)

OOS = out-of-sample, relative to repeat-last. In-sample R² is the ordinary R² of the native fitted outcome, with adjusted R² after the slash.

| Target | Run | Rank | Driver | OOS R² h=1 | OOS R² h=4 | Bank-only OOS R² h=4 | In-sample R² / adj. | FEVD h=4 | Raw p | BH q | BY q |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| PPNR | a | 1 | natural_unemployment_rate_cbo | -12.9% | 5.7% | -183.5% | 44.3% / 39.3% | 0.5% | 8.3e-05 | 0.017 | 0.098 |
| PPNR | a | 2 | spread_10y_3m | -124.9% | -68.1% | -183.5% | 31.0% / 24.7% | 2.9% | 0.0529 | 0.680 | 1.000 |
| PPNR | b | 1 | natural_unemployment_rate_cbo | -12.9% | 5.7% | -183.5% | 44.3% / 39.3% | 0.5% | 8.3e-05 | 0.018 | 0.109 |
| PPNR | b | 2 | spread_10y_3m | -124.9% | -68.1% | -183.5% | 31.0% / 24.7% | 2.9% | 0.0529 | 0.748 | 1.000 |
| PPNR | c | 1 | natural_unemployment_rate_cbo | -30.6% | 0.3% | -156.0% | 43.7% / 38.5% | 2.2% | 6.9e-05 | 0.015 | 0.091 |
| PPNR | c | 2 | spread_10y_3m | -136.9% | -58.0% | -156.0% | 29.6% / 23.1% | 2.7% | 0.0480 | 0.412 | 1.000 |
| NIR | a | 1 | baa_corporate_spread | 26.5% | 40.9% | 38.4% | 21.7% / 13.0% | 6.3% | 0.2712 | 0.908 | 1.000 |
| NIR | a | 2 | gdp_gap_hp_recursive | 32.0% | 40.2% | 38.4% | 22.6% / 14.0% | 2.9% | 0.1761 | 0.908 | 1.000 |
| NIR | b | 1 | unemployment_gap_kcfed | 24.0% | 41.0% | 38.4% | 19.9% / 11.0% | 0.0% | 0.9500 | 0.987 | 1.000 |
| NIR | b | 2 | baa_corporate_spread | 26.5% | 40.9% | 38.4% | 21.7% / 13.0% | 6.3% | 0.2712 | 0.914 | 1.000 |
| NIR | c | 1 | unemployment_gap_kcfed | 9.9% | 33.7% | 27.7% | 23.4% / 14.7% | 0.5% | 0.5784 | 0.919 | 1.000 |
| NIR | c | 2 | unemployment_rate | 10.5% | 30.4% | 27.7% | 23.9% / 15.2% | 1.4% | 0.4204 | 0.826 | 1.000 |
| NIE | a | 1 | natural_unemployment_rate_cbo | 32.5% | 42.9% | 34.2% | 5.4% / -5.1% | 0.2% | 0.2936 | 0.908 | 1.000 |
| NIE | a | 2 | unemployment_rate | 27.4% | 41.8% | 34.2% | 5.9% / -4.5% | 1.9% | 0.2378 | 0.908 | 1.000 |
| NIE | b | 1 | natural_unemployment_rate_cbo | 32.5% | 42.9% | 34.2% | 5.4% / -5.1% | 0.2% | 0.2936 | 0.914 | 1.000 |
| NIE | b | 2 | unemployment_gap_kcfed | 28.2% | 42.5% | 34.2% | 6.1% / -4.4% | 1.8% | 0.2265 | 0.914 | 1.000 |
| NIE | c | 1 | unemployment_gap_kcfed | 11.7% | 44.9% | 36.9% | 3.3% / -7.7% | 0.5% | 0.5779 | 0.919 | 1.000 |
| NIE | c | 2 | unemployment_rate | 11.6% | 43.9% | 36.9% | 3.0% / -8.0% | 0.4% | 0.6949 | 0.938 | 1.000 |
| NNI | a | 1 | payrolls_growth_yoy | -50.5% | 7.1% | -0.3% | 23.4% / 14.9% | 4.0% | 0.1376 | 0.908 | 1.000 |
| NNI | a | 2 | gdp_gap_hp_recursive | -34.9% | 5.3% | -0.3% | 24.1% / 15.6% | 4.3% | 0.1019 | 0.908 | 1.000 |
| NNI | b | 1 | payrolls_growth_yoy | -50.5% | 7.1% | -0.3% | 23.4% / 14.9% | 4.0% | 0.1376 | 0.914 | 1.000 |
| NNI | b | 2 | gdp_gap_hp_recursive | -34.9% | 5.3% | -0.3% | 24.1% / 15.6% | 4.3% | 0.1019 | 0.914 | 1.000 |
| NNI | c | 1 | payrolls_growth_yoy | -52.0% | 4.6% | -1.7% | 25.9% / 17.6% | 5.4% | 0.1108 | 0.621 | 1.000 |
| NNI | c | 2 | gdp_gap_hamilton_8_4 | -38.4% | 2.5% | -1.7% | 24.9% / 16.3% | 2.6% | 0.1816 | 0.725 | 1.000 |
| C888 | a | 1 | natural_unemployment_rate_cbo | -0.2% | 38.5% | -19.4% | 87.8% / 86.7% | 0.2% | 0.0047 | 0.316 | 1.000 |
| C888 | a | 2 | spread_10y_3m | -0.7% | 27.8% | -19.4% | 87.1% / 85.9% | 3.9% | 0.0297 | 0.594 | 1.000 |
| C888 | b | 1 | natural_unemployment_rate_cbo | -0.2% | 38.5% | -19.4% | 87.8% / 86.7% | 0.2% | 0.0047 | 0.347 | 1.000 |
| C888 | b | 2 | spread_10y_3m | -0.7% | 27.8% | -19.4% | 87.1% / 85.9% | 3.9% | 0.0297 | 0.653 | 1.000 |
| C888 | c | 1 | spread_10y_3m | -0.4% | 29.3% | -27.5% | 86.4% / 85.1% | 5.7% | 0.0193 | 0.398 | 1.000 |
| C888 | c | 2 | natural_unemployment_rate_cbo | -0.7% | 27.4% | -27.5% | 86.9% / 85.7% | 0.3% | 0.0063 | 0.277 | 1.000 |

In-sample R² moves by a few points for the leading drivers. The out-of-sample figures and the bank-only baseline move much more.

### 4.3 Bank-only R² at h = 4 across drivers (min – median – max)

| Target | (a) | (b) | (c) |
|---|---|---|---|
| PPNR | -183.5% – -183.5% – -163.6% | -183.5% – -183.5% – -163.6% | -157.9% – -156.0% – -155.0% |
| NIR | 36.5% – 38.4% – 40.8% | 36.5% – 38.4% – 40.8% | 24.7% – 27.7% – 29.6% |
| NIE | 26.6% – 34.2% – 34.2% | 26.6% – 34.2% – 34.2% | 32.6% – 36.9% – 37.6% |
| NNI | -4.6% – -0.3% – -0.3% | -4.6% – -0.3% – -0.3% | -5.7% – -1.7% – -1.7% |
| C888 | -23.8% – -19.4% – -18.8% | -23.8% – -19.4% – -18.8% | -30.8% – -27.5% – -23.5% |

The baseline varies little across drivers within a run. It moves much more between runs.

### 4.4 Morgan Stanley balance-sheet drivers (primary specification)

Ranks are among all candidates in the run. "n/c" means the driver has fewer than 26 common origins and is outside the ranking. Full table: `comparison_ms_balance_sheet.csv`.

| Target | Driver | Rank a / b / c | OOS R² h=4 a / b / c | Raw p a / b / c | Change b→c |
|---|---|---|---|---|---|
| PPNR | ms_subordinated_debt | 11 / 14 / 15 | -163.7% / -163.7% / -153.7% | 0.0157 / 0.0157 / 0.0159 | |
| PPNR | ms_total_assets | 22 / 25 / 30 | -171.9% / -171.9% / -161.9% | 0.8124 / 0.8124 / 0.8218 | |
| PPNR | ms_securities_afs | 8 / 11 / 12 | -158.9% / -158.9% / -150.9% | 0.0672 / 0.0672 / 0.0939 | |
| PPNR | ms_fee_based_client_assets | n/c | n/c | 0.0646 / 0.0646 / 0.0480 | gained |
| NIR | ms_subordinated_debt | 27 / 31 / 22 | 36.5% / 36.5% / 24.8% | 0.9837 / 0.9837 / 0.9885 | |
| NIR | ms_total_assets | 23 / 27 / 26 | 36.7% / 36.7% / 24.5% | 0.9926 / 0.9926 / 0.8499 | |
| NIR | ms_securities_afs | 9 / 11 / 10 | 38.7% / 38.7% / 27.6% | 0.8026 / 0.8026 / 0.3490 | |
| NIR | ms_loans_held_for_investment | 30 / 34 / 28 | 35.6% / 35.6% / 24.0% | 0.0363 / 0.0363 / 0.0710 | lost |
| NIR | ms_fee_based_client_assets | n/c | n/c | 0.0353 / 0.0353 / 0.0199 | |
| NIE | ms_subordinated_debt | 21 / 25 / 26 | 27.4% / 27.4% / 32.7% | 0.0014 / 0.0014 / 0.0026 | |
| NIE | ms_total_assets | 31 / 35 / 22 | 26.2% / 26.2% / 33.0% | 0.3311 / 0.3311 / 0.5579 | |
| NIE | ms_securities_afs | 33 / 37 / 19 | 23.1% / 23.1% / 35.0% | 0.1428 / 0.1428 / 0.0389 | gained |
| NIE | ms_interest_bearing_balances | 20 / 24 / 27 | 28.0% / 28.0% / 32.6% | 0.4592 / 0.4592 / 0.3254 | |
| NNI | ms_subordinated_debt | 18 / 21 / 21 | -2.3% / -2.3% / -4.9% | 0.0217 / 0.0217 / 0.0254 | |
| NNI | ms_total_assets | 29 / 32 / 32 | -6.3% / -6.3% / -8.3% | 0.4731 / 0.4731 / 0.5329 | |
| NNI | ms_fee_based_client_assets | n/c | n/c | 0.0398 / 0.0398 / 0.0377 | |
| C888 | ms_subordinated_debt | 20 / 21 / 17 | -27.7% / -27.7% / -33.8% | 0.9306 / 0.9306 / 0.8764 | |
| C888 | ms_total_assets | 28 / 30 / 29 | -35.0% / -35.0% / -40.5% | 0.2300 / 0.2300 / 0.2578 | |
| C888 | ms_securities_afs | 5 / 5 / 6 | -16.4% / -16.4% / -25.0% | 0.6406 / 0.6406 / 0.5642 | |
| C888 | ms_reverse_repos | 21 / 22 / 25 | -28.0% / -28.0% / -36.1% | 0.0186 / 0.0186 / 0.1143 | lost |

Note on ranks: the (a)→(b) rank shifts for MS drivers come only from the four newly eligible drivers listed in section 2. Among the 175 ranked candidates present in both runs, no relative order changed. The (b)→(c) shifts are real reordering.

### 4.5 Changes in nominal significance (raw p < 0.05), (b) → (c)

| Target | Driver | Raw p b | Raw p c | Change |
|---|---|---:|---:|---|
| C888 | cpi_inflation_qoq_ann | 0.0974 | 0.0061 | gained |
| C888 | gdp_gap_hp_recursive | 0.5332 | 0.0487 | gained |
| C888 | gdp_growth_dev_trailing10y | 0.2041 | 0.0481 | gained |
| C888 | gdp_growth_qoq_ann | 0.1994 | 0.0456 | gained |
| C888 | gdp_growth_yoy | 0.2876 | 0.0442 | gained |
| C888 | bank_loans_growth_qoq_ann | 0.8397 | 0.0191 | gained |
| C888 | gdp_growth_minus_potential | 0.2211 | 0.0397 | gained |
| C888 | payrolls_growth_yoy | 0.1215 | 0.0283 | gained |
| NIE | ms_securities_afs | 0.1428 | 0.0389 | gained |
| NIR | gdp_gap_hp_recursive | 0.1761 | 0.0027 | gained |
| NIR | payrolls_growth_yoy | 0.1859 | 0.0155 | gained |
| NNI | gdp_gap_hp_recursive | 0.1019 | 0.0460 | gained |
| NNI | sp500_realized_vol_q | 0.0544 | 0.0326 | gained |
| PPNR | spread_10y_3m | 0.0529 | 0.0480 | gained |
| PPNR | ms_fee_based_client_assets | 0.0646 | 0.0480 | gained |
| C888 | ms_reverse_repos | 0.0186 | 0.1143 | lost |
| NIR | ms_loans_held_for_investment | 0.0363 | 0.0710 | lost |
| PPNR | baa_corporate_spread | 0.0116 | 0.0720 | lost |

Between (a) and (b) nothing changes significance status.

### 4.6 Leading pairs (primary specification, rank 1 and 2; pairs are exploratory)

| Target | Run | Rank | Pair | OOS R² h=4 | Bank-only OOS R² h=4 | FEVD h=4 | Raw p |
|---|---|---:|---|---:|---:|---:|---:|
| PPNR | b | 1 | ms_subordinated_debt + spread_10y_3m | -54.3% | -167.7% | 11.5% | 0.0060 |
| PPNR | b | 2 | ms_interest_bearing_balances + spread_10y_3m | -60.2% | -167.7% | 6.4% | 0.0610 |
| PPNR | c | 1 | ms_subordinated_debt + spread_10y_3m | -50.0% | -157.9% | 11.3% | 0.0060 |
| PPNR | c | 2 | ms_interest_bearing_balances + spread_10y_3m | -55.9% | -157.9% | 6.6% | 0.0627 |
| NIR | b | 1 | gdp_gap_cbo_log + ms_interest_bearing_balances | 37.3% | 36.5% | 1.7% | 0.8268 |
| NIR | b | 2 | gdp_gap_cbo_log + ms_subordinated_debt | 37.3% | 36.5% | 0.5% | 0.9946 |
| NIR | c | 1 | gdp_gap_cbo_log + gdp_growth_qoq_ann | 32.1% | 27.7% | 5.9% | 0.1856 |
| NIR | c | 2 | gdp_gap_cbo_log + ms_deposits_interest_bearing | 28.1% | 24.7% | 9.1% | 0.5355 |
| NIE | b | 1 | ms_interest_bearing_balances + spread_10y_3m | 42.2% | 27.3% | 7.0% | 0.2427 |
| NIE | b | 2 | cpi_inflation_qoq_ann + spread_10y_3m | 39.9% | 34.2% | 1.1% | 0.4531 |
| NIE | c | 1 | ms_interest_bearing_balances + spread_10y_3m | 51.0% | 32.6% | 7.3% | 0.1105 |
| NIE | c | 2 | ms_deposits_interest_bearing + spread_10y_3m | 50.5% | 32.6% | 9.6% | 0.1467 |
| NNI | b | 1 | fed_funds_rate + ms_interest_bearing_balances | 2.2% | -2.9% | 7.3% | 0.3904 |
| NNI | b | 2 | fed_funds_rate + ms_subordinated_debt | 1.6% | -2.9% | 14.7% | 0.0526 |
| NNI | c | 1 | ms_deposits_interest_bearing + ms_interest_bearing_balances | -3.0% | -5.7% | 4.6% | 0.3041 |
| NNI | c | 2 | ms_interest_bearing_balances + ms_subordinated_debt | -5.0% | -5.7% | 12.1% | 0.0747 |
| C888 | b | 1 | gdp_growth_qoq_ann + spread_10y_3m | 44.9% | -19.4% | 6.2% | 0.0348 |
| C888 | b | 2 | cpi_inflation_qoq_ann + spread_10y_3m | 28.3% | -19.4% | 10.4% | 0.0261 |
| C888 | c | 1 | gdp_growth_qoq_ann + spread_10y_3m | 33.1% | -27.5% | 6.7% | 0.0113 |
| C888 | c | 2 | ms_interest_bearing_balances + spread_10y_3m | 31.6% | -30.8% | 6.5% | 0.0231 |

Pair-set changes: the shortlist shares 6 of its 8 drivers between (b) and (c). Fifteen of the 28 pairs appear in both; 13 are unique to each. (a) and (b) have the identical 28 pairs with identical results.

### 4.7 Stability: unstable rolling origins and the stable-origin R²

"Unstable" means the rolling fit at that origin has a companion root ≥ 1. The screen keeps these forecasts. The table below recomputes the four-quarter R² on stable origins only. This is my check, not part of the design. The original script's own R² is reproduced to 1e-15 before the exclusion is applied (`robustness_unstable_origins_excluded.py`).

| Target | Driver | Run | Unstable origins (of 26) | OOS R² h=4, all origins | OOS R² h=4, stable origins only |
|---|---|---|---:|---:|---:|
| NIE | natural_unemployment_rate_cbo | b | 18 | 42.9% | 16.7% (8 origins) |
| NIE | natural_unemployment_rate_cbo | c | 17 | 42.0% | 48.0% (9 origins) |
| NIR | unemployment_gap_kcfed | b | 13 | 41.0% | 20.3% (13 origins) |
| NIR | unemployment_gap_kcfed | c | 14 | 33.7% | 46.4% (12 origins) |
| NIR | gdp_growth_qoq_ann | c | 1 | -114.3% | 31.6% |
| NIR | gdp_growth_dev_trailing10y | c | 1 | -150.4% | 31.4% |
| NIR | gdp_growth_minus_potential | c | 1 | -175.9% | 31.6% |
| C888 | natural_unemployment_rate_cbo | b | 18 | 38.5% | 44.3% (8 origins) |
| C888 | natural_unemployment_rate_cbo | c | 17 | 27.4% | 35.4% (9 origins) |
| PPNR | natural_unemployment_rate_cbo | b | 18 | 5.7% | -19.2% (8 origins) |

Root radii by origin (`unstable_origin_timing.csv`): natural unemployment CBO has roots of 1.04 in 2017 Q1 falling to 0.99 by 2023 Q2 (18 origins at or above 1 in b). The unemployment gap (KC Fed) is above 1 through 2020 Q2 and below 1 afterwards (13 origins in b).

Stability is a property of the expanding-window fits, not of the denominator: both runs show it, with 13 to 18 unstable origins for each of the unemployment drivers. The NIR GDP-growth collapse in (c) is the one case where a single unstable origin drives a result.

---

## 5. Code diff (`v2/run_screen_lagged.py` vs `var_screen/run_screen.py`)

Full unified diff: `v2/run_screen_lagged.diff` (120 lines). Every change:

1. Module docstring rewritten to describe the copy and the option.
2. `import re` added.
3. `sys.path` insertion pointing at `var_screen/`, so the unchanged `screen_data`, `var_model` and `screen_report` modules are imported from there.
4. `screen_data` import extended with `START` and `dates` (used by the new loader).
5. New `ASSET_SCALED_PATTERN` and `asset_scaled_drivers()`: flags any driver whose ID, name or units look like a ratio to total assets. Returns an empty list on the current database.
6. New `load_bank_timed(repo, timing)`: `same` returns the original `load_bank()` output unchanged. `lagged` multiplies back to the outcome in USD bn and divides by the previous quarter's total assets, so 2009 Q1 is NaN.
7. New CLI option `--asset-timing {same,lagged}`, default `lagged`.
8. Default output directory changed from `var_screen/full` to `var_screen/v2/full_<timing>`, so this copy cannot overwrite the original results.
9. `bank = load_bank(repo)` replaced by `bank = load_bank_timed(repo, args.asset_timing)`.
10. Added a guard: if any driver is flagged as asset-scaled and the timing is `lagged`, the run stops, because rescaling those drivers is not implemented.
11. `run_info.json` gains two keys: `asset_timing` and `asset_scaled_drivers`.

Nothing else differs: the fitting, scoring, bootstrap, shortlist, BH/BY, FEVD and report code are the originals.

---

## 6. Decision for you

**Which denominator should the presented balance-sheet results use: same-quarter total assets (the design default, run (b)) or previous-quarter total assets (run (c))?**

My recommendation is the same-quarter denominator as the headline, with the lagged run reported as a sensitivity. The reasons are that the design was specified on the same-quarter definition, that the lagged definition changes the bank-only baseline and the nominal count materially, and that the lagged gains are concentrated in C888. If you prefer the lagged headline, the lagged run already exists in `v2/lagged_denominator/` and needs no further computation.

A separate decision, which I did not make: the rolling-VAR instability in section 4.7 affects the leaderboard for NIR, NIE and C888 under either denominator. The design retains unstable forecasts. Whether to exclude them, to cap the root, or to report the stable-origin R² alongside is a design amendment for you to decide.

---

## 7. Files

New, all under `research_regimes_20261126/var_screen/`:

- `full_v2/`: re-run on the final database, unchanged script. `results_single.csv`, `results_pairs.csv`, `driver_audit.csv`, `pair_shortlist.csv`, `run_info.json`, `ranking.md`, `bank_ratios_bps.csv`, `input_manifest.csv`, `top_oos.png`, `top_fevd.png`.
- `v2/run_screen_lagged.py`: copied script with `--asset-timing`. `v2/run_screen_lagged.diff`: its diff against `run_screen.py`.
- `v2/lagged_denominator/`: the lagged-denominator run (same file set as `full_v2/`).
- `v2/copy_check_same_denominator/`: the copied script run in `--asset-timing same` mode. Identical to `full_v2/`, which shows the copy is faithful.
- `v2/compare_runs.py`: builds the comparison CSVs from the three run folders.
- `v2/comparison_singles.csv`: one row per driver and target, primary spec, all three runs, with ranks, R², p, BH/BY q, and significance-change flag.
- `v2/comparison_pairs.csv`: the same for pairs.
- `v2/comparison_summary_counts.csv`: BH/BY, nominal counts, null expectations, shortlists.
- `v2/comparison_bank_only_baseline.csv`: bank-only R² range across drivers.
- `v2/comparison_ms_balance_sheet.csv`: MS balance-sheet rows.
- `v2/comparison_rank_order_shared_candidates.csv`: relative order among candidates present in both runs.
- `v2/comparison_significance_changes.csv`: every change in nominal significance.
- `v2/comparison_denominator_diagnostic.csv`: co-movement diagnostic (descriptive only).
- `v2/robustness_unstable_origins_excluded.py`, `v2/robustness_unstable_origins_excluded_h4.csv`, `v2/unstable_origin_timing.csv`: the stable-origin check and root radii.
- `v2/verify_screen_full_v2.txt`, `v2/verify_screen_lagged.txt`, `v2/verify_timing_full_v2.txt`: base-R and timing verification output.
- `v2/COMPARISON.md`: this file.

Unchanged: `var_screen/full/`, `run_screen.py`, `screen_data.py`, `var_model.py`, `screen_report.py`, `README.md`, `SCREEN_DESIGN.md`, `verify_screen.R`, `verify_timing.py`, `stand_in/`. Nothing committed.

Reproduce from the repo root:

```
python3 research_regimes_20261126/var_screen/run_screen.py --out research_regimes_20261126/var_screen/full_v2
python3 research_regimes_20261126/var_screen/v2/run_screen_lagged.py --asset-timing lagged --out research_regimes_20261126/var_screen/v2/lagged_denominator
python3 research_regimes_20261126/var_screen/v2/compare_runs.py
python3 research_regimes_20261126/var_screen/v2/robustness_unstable_origins_excluded.py
Rscript research_regimes_20261126/var_screen/verify_screen.R research_regimes_20261126/var_screen/full_v2 research_regimes_20261126/driver_database
```

---

## 8. Limitations

1. **One database snapshot.** Results cover the 44 scored single drivers. The 10 IDs empty from failed FRED downloads (listed in section 2) were not fetched. `treasury_2y` and `spread_2y_10y` are among them, so the curve-based drivers are absent.
2. **`corporate_equity_issuance_flow` is unscored.** Its metadata gives no transform the screen recognises ("USD billions per quarter", stored label changed from "diff" in (a) to "none" in (b)). The design says such series stay unscored until an explicit transform is supplied. Scoring it as-is would be a one-line metadata change, but that is your call.
3. **The lagged run loses 2009 Q1.** There is no 2008 Q4 total-assets value in the extract. Estimation starts one quarter later.
4. **Nominal tests versus the null.** 26 nominal rejections in (c) against 11 expected is not evidence of signal. The tests share outcomes, origins and correlated drivers, and the design flags the conventional F-tests as nominal. BY retains none in all runs.
5. **BH family size changed** from 200 to 220. q-values are not strictly comparable across (a) and (b), though the shift is small.
6. **Pair shortlist depends on the bank target.** The pilot scores use bank targets, so the lagged denominator changes which drivers reach the pair stage. Only 15 of the 28 pairs are comparable between (b) and (c).
7. **The stable-origin analysis is my addition.** Dropping unstable origins gives different driver-specific origin counts, so it is not a like-for-like ranking. It is a diagnostic only.
8. **The mechanical-link question is not settled.** The correlation diagnostic is inconclusive, and I did not build a targeted test.
9. **No check of the stand-in.** I did not regenerate `stand_in/`. The base-R and timing checks run on `full_v2` and the lagged outputs only.
10. **Interpretation of "+38% / +34%".** I took these to be the bank-only R² at h = 4 for NIR (38.4%) and NIE (34.2%), which are the medians across drivers in the original run. If you meant something else, for example the VAR's R² above the bank-only baseline, the comparison in section 4.2 covers that too.
