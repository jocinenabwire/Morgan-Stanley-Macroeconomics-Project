# Descriptive training-only checks for SPEC_D_DRAFT.md (2026-11-27)

Purpose: the coverage, units, identities, ratio stability, seasonality and filing-lag facts that the design of specification D depends on. Nothing here is a forecast, a forecast error or a score.

## Scope and firewall

- Every input row is filtered to report date `≤ 2024-06-30` at read time. The Y-9C source and the fee-bridge CSV physically contain 2024 Q3–2026 Q3 rows. The script keeps only the 62 Y-9C training rows and the 42 SEC rows through 2024 Q2, asserts both counts, and never prints or stores a later row. The assertion checks counts and end dates only.
- Not opened or used: `final_test_protocol/FINAL_*`, `data_splits/test_*`, `nni_direct_test/informational_*`, `k_test/informational_score.md`, or any score or outcome of the spent period.
- No forecast was computed. No score, error or bias of any forecast was computed. The only quantities are ratios of origin-known series, coverage counts and identities.

## Files

- `descriptive_checks.py`: the script (stdlib only). Run from the repository root with `python3 -I research_regimes_20261126/model_2024Q2/d_fee_bridge/descriptive_checks.py`.
- `descriptive_checks_output.txt`: the console output this document quotes.
- `descriptive_quarterly_table.csv`: the 42 training quarters (2014 Q1–2024 Q2) used by the checks, with a `clean_rate_quarter` flag. The 2020 Q4 and 2021 Q1 rows show arithmetic values for transparency. The flag excludes them from rate windows.

## 1. Units and identities

| Check | Result |
|---|---|
| Training `Total noninterest income` (USD thousands, quarterly) vs de-cumulated Y-9C `BHCK4079` | Max abs difference **0 thousand** over 62 quarters. Training NIR is quarterly. Units are thousands, /1e6 to USD bn, as in `origin_model.R`. |
| Y-9C `BHCKC888` de-cumulated / 1000 vs CSV `fr_y9c_bhckc888_value` (USD mn), 2014 Q1–2024 Q2 | Max abs difference **0 mn**. The conversion chain is consistent. |
| Y-9C C888 coverage | 62 of 62 quarters, 2009 Q1–2024 Q2. Range 1,505–7,224 USD mn. |
| Rest of NIR, `REST = NIR − C888` | Min 1,521 mn, max 7,263 mn. **Negative in 0 of 62 quarters.** |
| C888 / NIR (Y-9C) | Min 0.248, max 0.590, median 0.442. |

## 2. Coverage (SEC series 2014 Q1–2024 Q2; Y-9C 2009 Q1–2024 Q2)

| Series | Quarters present | First / last |
|---|---|---|
| IS investment banking | 42 / 42 | 2014 Q1 / 2024 Q2 |
| Consolidated SEC investment banking | 42 / 42 | 2014 Q1 / 2024 Q2 |
| WM fee-based client assets (period end, USD bn) | 41 / 42 | 2014 Q2 / 2024 Q2 (2014 Q1 blank) |
| WM asset management revenue | 30 / 42 | Gaps 2015 Q4, 2016 Q1–Q4, 2017 Q1–Q4, 2018 Q4, 2019 Q4, 2020 Q4 |
| IM asset management and related fees | 14 / 42 | 2021 Q1 / 2024 Q2 |
| IM AUM (period end) | 28 / 42 | 2017 Q3 / 2024 Q2 |
| WM reported fee rate (bps) | 35 / 42 | 2015 Q2 / 2024 Q2 |
| Y-9C C888 and NIR | 62 / 62 | 2009 Q1 / 2024 Q2 |

Y-9C is the only source before 2014, so the rest-of-NIR series has full coverage for the 32-quarter window (origin 34 needs 2009 Q3 onward).

## 3. Consolidated vs IS investment-banking lines [SPEC §4]

- IS IB minus consolidated SEC IB: **−227 to −66 mn**, negative in **42 of 42 quarters**. The consolidated line is always larger.
- The CSV residual column (`c888_less_consolidated_...`) uses the consolidated line. The brief's IB part is the IS line. D therefore defines `residual_IS = C888 − IS IB`.
- IS advisory share of IS IB, 2014 Q1–2024 Q2: mean **0.40**, range 0.18–0.60. Underwriting equals IS IB minus advisory in all 42 quarters. An advisory-only numerator would leave on average **60%** of IS IB in the residual. Y-9C 5(d)(2) includes underwriting, so the IS definition (advisory + underwriting) is kept.

## 4. Residual vs WM asset-management revenue and IM fees [SPEC §4]

| Comparison | Result |
|---|---|
| WM-only quarters (pre-EV, WM AM reported, n = 16): `residual_IS / WM AM` | mean **0.987**, range 0.891–1.097 |
| 2021 Q1–2024 Q2 (n = 14): `residual_IS / (WM AM + IM fees)` | mean **0.851**, range 0.808–0.869 |
| 2021 Q1–2024 Q2: correlation of levels | **0.964** |
| 2021 Q1–2024 Q2: correlation of quarterly log changes (n = 13) | **0.882** |
| 2021 Q1–2024 Q2: `(residual_IS − WM AM) / IM fees` | mean **0.457**, range 0.339–0.547. Residual minus WM AM: 540 mn in 2021 Q1, 568 mn in 2024 Q2. |

Reading: before Eaton Vance the residual tracks WM asset-management revenue almost one-for-one. After Eaton Vance it is about 85% of WM plus IM fees, and about 0.46 × IM fees above WM alone. The residual is therefore neither WM AM nor WM + IM. It is an arithmetic remainder with an IM-like component whose size is not identified. This is the mapping limit stated in SPEC §4.

## 5. Fee-based assets and the asset-rate ratio [SPEC §6, §7]

- Balances present: 41 of 42. Quarterly averages `AVG_q = (FBA_{q−1} + FBA_q)/2` defined for 40 quarters.
- Rate `residual_IS / AVG` (annualized, bps):

| Window | n | Mean | SD | CV |
|---|---|---|---|---|
| Pre-E*TRADE, 2014 Q3–2020 Q3 | 25 | 95.3 | 5.3 | 0.056 |
| Post-EV, 2021 Q2–2024 Q2 | 13 | 92.7 | 6.1 | 0.066 |

- Selected quarters on the post-EV perimeter: 2021 Q2 102.7 bps (reported WM fee rate 71); 2022 Q2 89.9 (64); 2023 Q2 87.9 (64); 2024 Q2 84.5 (63). The rate drifts down after 2021, in line with the reported bps. A four-quarter window lags this drift (SPEC §13, item 3).
- **E*TRADE step:** FBA 1,333 bn (2020 Q3) → 1,472 bn (2020 Q4), **+10.4%**. The 2020 Q4 average would mix a pre-close opening with a post-close closing balance, so it is undefined. 2020 Q4 is excluded from rate windows.
- **Eaton Vance step:** IM fees 1,103 mn (2021 Q1, about one month of EV) vs 1,418 mn (2021 Q2). Residual 3,731 mn (2021 Q1) vs 4,179 mn (2021 Q2). 2021 Q1 is treated as a transition quarter and is excluded from rate windows.

## 6. Clean rate windows and origin eligibility [SPEC §7]

Training origins are `34…53` (2017 Q2–2022 Q1). Rule: origin `o` is primary iff all four quarters `o−3…o` are rate-eligible and have both balances.

- **Primary (15 origins):** 2017 Q2 to 2020 Q3 (14 origins, pre-E*TRADE) and 2022 Q1.
- **Fallback (5 origins):** 2020 Q4, 2021 Q1, 2021 Q2, 2021 Q3, 2021 Q4. The window straddles E*TRADE or Eaton Vance. The fallback is the C888 four-quarter mean (SPEC §6).
- **Sparse history:** at the 2017 Q2 origin there are 13 quarter-end balances, so the five needed for the four-quarter rate are available. The sparse-history fallback is not binding for any training origin.

## 7. Rate stability and scaling term at primary origins [SPEC §6, §10]

These use origin-known values only. They describe how far the asset rule moves D from the carry-forward. They are not forecast errors.

- Annualized rate over the 15 primary origins: min **89.3**, max **99.5** bps. CV across origins **0.027**. The rate is stable across origins.
- Scaling term `D − CF` as % of the carry-forward C888: min **−2.80%**, max **+6.36%**, mean absolute **3.88%**. The formula is `mean(Res) × (FBA_o / mean(AVG) − 1) / C888_CF`.

| Origin | Rate (bps) | FBA_o / mean AVG − 1 (%) | Scaling term (% of CF) |
|---|---|---|---|
| 2017 Q2 | 92.5 | +8.50 | +5.20 |
| 2017 Q3 | 91.9 | +8.58 | +5.25 |
| 2017 Q4 | 91.1 | +8.49 | +5.20 |
| 2018 Q1 | 91.3 | +5.73 | +3.55 |
| 2018 Q2 | 90.4 | +5.01 | +3.07 |
| 2018 Q3 | 89.3 | +5.45 | +3.31 |
| 2018 Q4 | 90.0 | −2.87 | −1.76 |
| 2019 Q1 | 90.0 | +2.93 | +1.85 |
| 2019 Q2 | 91.8 | +5.28 | +3.42 |
| 2019 Q3 | 93.0 | +6.03 | +3.93 |
| 2019 Q4 | 93.1 | +9.76 | +6.36 |
| 2020 Q1 | 94.2 | −4.24 | −2.80 |
| 2020 Q2 | 93.3 | +3.33 | +2.13 |
| 2020 Q3 | 93.6 | +8.89 | +5.68 |
| 2022 Q1 | 99.5 | +7.11 | +4.64 |

Reading: the asset term is a level rescaling of about ±4% of C888. Most of the asset-driven difference from carry-forward is the origin FBA level relative to its trailing average. This is why SPEC §13 item 2 flags that D is close to CF by construction.

## 8. IB part: seasonality and persistence [SPEC §5]

- Seasonal index of IS IB by quarter of year (mean of `IB_q / annual mean`, 2014–2023): Q1 **0.951**, Q2 **1.023**, Q3 **0.976**, Q4 **1.051**. Maximum deviation from 1 is **5%**.
- Autocorrelation of the IB level, 2014 Q1–2024 Q2: lag 1 **0.75**, lag 2 0.59, lag 3 0.36, lag 4 **0.20**.

Reading: the seasonal effect is small. The most recent year carries the persistent information. A trailing four-quarter mean includes each quarter of the year once, so it is seasonally neutral and needs no estimated parameters. This supports the flat IB forecast.

## 9. SEC filing lags [SPEC §1]

- Q1–Q3 10-Q (n = 32): filing lag **32–36 days**, median 34.
- Q4 10-K (n = 10): filing lag **53–61 days**, median 57.
- Fee-based balances for Q4 come from the 10-K (checked for 2020 Q4 and 2023 Q4 in the CSV source URLs).

Reading: origin-quarter SEC values can arrive well after the quarter end. The reporting-quarter replay label is therefore required. A filing-date screen is an open choice (SPEC §14, O4).

## Summary for the specification

| Check | Result | Used for |
|---|---|---|
| Units and identities | Exact for NIR and C888 | §3 |
| IS vs consolidated IB | IS smaller by 66–227 mn in 42/42 quarters | §3, §4 |
| Residual vs WM + IM | Tracks WM AM before EV; about 85% of WM + IM after EV | §4 |
| Rate stability (pre-EV CV 0.056; post-EV 0.066) | Stable enough for a four-quarter window | §6 |
| E*TRADE and Eaton Vance | Steps of +10.4% (FBA) and IM fee entry in 2021 Q1 | §7 |
| Primary vs fallback origins | 15 primary, 5 fallback | §7, §13 |
| Asset scaling term | −2.8% to +6.4% of CF; mean absolute 3.9% | §10, §13 |
| IB seasonality | ±5%, neutral under a four-quarter mean | §5 |
| Filing lags | 32–36 days (Q1–Q3); 53–61 days (Q4) | §1 |

## Limits of these checks

- The Y-9C vintage is unverified. None of the checks establishes public availability.
- Advisory and underwriting are not separated in the Y-9C line. Only the SEC IS split is available.
- The residual-to-WM and residual-to-IM ratios are descriptive. They do not identify an advisory numerator.
- Two bugs in the script were found and fixed before the output in this document was recorded: the origin list in the primary-origin line printed incorrectly, and the carry-forward level was in the wrong unit for the scaling term (the 0.00% result was an artifact). The recorded output is from the corrected script.
