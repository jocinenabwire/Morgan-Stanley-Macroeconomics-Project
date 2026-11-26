# What drives Morgan Stanley's NII and NIR: episode and data angle

Agent: research sub-agent, Claude Haiku 5.5 (`claude-haiku-5-5`), run in this session with no sub-agents.
Scope: descriptive only. No forecasting model was fitted or scored. Training data only (62 quarters, 2009Q1–2024Q2).

Labels used below: **[Sector]** = industry or published research; **[MS]** = Morgan Stanley's training Y-9C, computed here; **[Inference]** = my reading, not directly tested.

## 0. Firewall and data handling

- Y-9C line items: I read only FFIEC BHCF archives dated on or before 2024-06-30 (62 files). The extraction script exits before opening any later archive. I did not open `Morgan_Stanley_PPNR_Quarterly_2009_2026.csv`, any holdout results, or `Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv`.
- Macro: all FRED pulls use `coed=2024-06-30` (`data_public/download_log.csv`). Download date 2026-11-26.
- **Two disclosures:**
  1. I printed the first 20 lines of `research_training_20261122/followup/revenue_line_composition.csv`. It has a `Latest_USD_bn` column that is post-2024. I did not use that column in any calculation, and no test-period value appears in any output here.
  2. A search summary displayed a Q4 2025 value for the equity-issuance series. I did not use it. Search results also surfaced 2025–26 SIFMA and BCG material; I excluded it.
- `Morgan_Stanley_Balance_Sheet.csv` was used only as a cross-check on total assets, filtered to 2024Q2 or earlier in code. All 62 quarters match exactly.

## 1. Data validation

- The FFIEC bulk values for income lines are **year-to-date cumulative**. I convert them to quarterly flows (Q2 = H1 − Q1, Q3 = 9M − H1, Q4 = FY − 9M). After conversion, all 310 checks against the approved training split match exactly (II, IE, NIR, NIE, NII, 62 quarters). The NIR line items sum exactly to total NIR in every quarter.
- Deposits: interest-bearing domestic + foreign deposits (BHDM6636 + BHFN6636). These are interest-bearing only. Non-interest-bearing deposits are excluded.
- Total assets match `Morgan_Stanley_Balance_Sheet.csv` exactly.

Panel: `data_public/training_panel_2009Q1_2024Q2.csv`. Line items: `data_public/ms_lines_quarterly_2009Q1_2024Q2.csv`.

## 2. Episode analysis (training data)

Window means over the listed quarters, compared with the quarter before. $bn per quarter unless noted. Full table: `episode_summary.csv`.

| Episode (window) | Baseline | 3m rate Δ (pp) | 10y Δ (pp) | II Δ | IE Δ | NII Δ | NIR Δ (trading / IB / brokerage / other) | VIX Δ | Deposits/assets Δ (pp) |
|---|---|---|---|---|---|---|---|---|---|
| 2013 taper tantrum (2013Q1–Q4) | 2012Q4 | −0.03 | +0.64 | −0.24 | −0.16 | −0.08 | +1.28 (−2.77 / 0.00 / +0.09 / +3.95) | −2.5 | +1.05 |
| 2015–18 hiking (2015Q4–2018Q4) | 2015Q3 | +0.96 | +0.12 | +1.19 | +0.82 | +0.37 | +1.13 (+0.70 / +0.30 / −0.06 / +0.19) | −4.6 | +1.45 |
| 2019 cuts (2019Q2–2020Q1) | 2019Q1 | −0.67 | −0.83 | −0.01 | −0.46 | **+0.45** | −0.55 (−1.15 / +0.62 / +0.13 / −0.15) | +2.6 | +0.93 |
| 2020 Covid shock (2020Q1–Q2) | 2019Q4 | −0.98 | −0.77 | −0.98 | −1.07 | +0.08 | +0.80 (+1.59 / −0.07 / +0.25 / −0.97) | +18.9 | +3.29 |
| 2020–21 E*TRADE / Eaton Vance (2020Q3–2021Q2) | 2020Q2 | −0.07 | +0.42 | 0.00 | −0.34 | +0.34 | −0.08 (−1.75 / +1.08 / +0.37 / +0.22) | −11.3 | +2.77 |
| 2022–23 hiking (2021Q4–2023Q3) | 2021Q3 | +2.95 | +1.77 | +5.13 | +4.99 | +0.15 | −1.20 (+0.86 / −1.76 / −0.09 / −0.22) | +3.5 | +1.52 |
| 2023Q4–2024Q2 plateau | 2023Q3 | −0.05 | +0.20 | +0.31 | +0.26 | +0.06 | +0.99 (+0.38 / +0.71 / +0.09 / −0.18) | −0.7 | −0.57 |

Scaled pass-through (`episode_pass_through.csv`). This is the change in annualised income or expense as a % of quarter-end total assets, divided by the change in the quarterly-average 3-month rate:

| Episode | II | IE | NII |
|---|---|---|---|
| 2015–18 hiking | 0.58 | 0.39 | 0.18 |
| 2019 cuts | 0.11 | 0.38 | **−0.27** (NII rose as rates fell) |
| 2020 Covid shock | 0.55 | 0.53 | 0.02 |
| 2022–23 hiking | 0.60 | 0.58 | 0.02 |

The 2013 taper and E*TRADE episodes have rate changes under 0.1pp, so no ratio is reported for them.

### Sector facts (with sources)
- **[Sector]** Deposit betas on the rate hiking cycle: DSS (JF 2021, the "Banking on Deposits" paper, US commercial banks 1984–2017) report an expense beta of 0.345 for all banks and 0.417 for the top 5%. The top-5% income beta is 0.433 and the NIM beta is 0.015. Source: `data_public/published_sources_text/DSS_2021_JF_MT_extracted.txt`, Table I, verified.
- **[Sector]** NY Fed (Liberty Street, April 2023): cumulative interest-bearing deposit beta reached "almost 0.4" by 2022:Q4, about the 2015–19 peak but reached faster. Page verified.
- **[Sector]** Fed SFOS (September 2023): cumulative retail deposit beta 35% from March 2022 to September 2023 (41% expected through March 2024). Wholesale operational 54%, non-operational 68%. Verified.
- **[Sector]** FEDS Notes (2017): equity trading performance is driven by the bid-ask spread on the S&P 1500 and by stable volume terms in credit and rates. No volatility elasticity is reported. Search summary only, not fetched.
- **[Background, not verified in this session]** Dates used to define episodes: taper tantrum May–June 2013; first hike December 2015; last hike December 2018; cuts July, September and October 2019; emergency cuts March 2020; E*TRADE closed October 2020; Eaton Vance closed March 2021; hikes from March 2022.

### What the Morgan Stanley data show
- **[MS]** Across all episodes, II and IE move together. Pass-through to income and expense is 0.4–0.6 per pp in the 2015–18, Covid and 2022–23 episodes. NII changes little per unit of rate change (0.02–0.18 pp of assets per pp). This matches DSS's top-5% NIM beta of 0.015 closely.
- **[MS]** The 2022–23 cycle is the cleanest test. II rose 5.13bn per quarter and IE rose 4.99bn, while total assets were flat (1,190bn → 1,182bn). NII rose 0.15bn. In asset-scaled terms, the income-rate pass-through is 0.60 and the expense pass-through 0.58.
- **[MS]** The 2019 cuts show the opposite sign: NII rose 0.45bn while the 3-month rate fell 0.67pp. IE fell 0.46bn but II barely moved (−0.01bn). Expense pass-down was faster than income pass-down. This asymmetry means NII does not respond symmetrically to rate increases and cuts.
- **[MS]** Trading NIR moved in different directions during volatility episodes. In the Covid shock (VIX +19 points) trading rose 1.59bn per quarter. In the 2019 cuts (VIX +2.6) it fell 1.15bn. During the 2013 taper (VIX −2.5) it fell 2.77bn. No single sign holds.
- **[MS]** The 2020–21 integration shows a deposit-share jump of +2.8pp of assets (24.2% → 27.0%) and total assets +123bn. NII rose 0.34bn with almost no rate change (3-month −0.07pp). IB rose 1.08bn and brokerage rose 0.37bn. The integration should be treated as a structural break in the deposit share and NII levels, not a rate effect.
- **[MS]** 2022–23 IB fees fell 1.76bn per quarter, but the equity index (NASDAQ, log) fell only 0.15 and net equity issuance was more negative (−21 → −32bn). This partly contradicts a simple issuance-to-IB link.

### Inference (not tested beyond correlations)
- **[Inference]** The near-zero NII response is produced by a balanced pass-through on both sides, not by a lack of rate sensitivity on either side. Any model that imposes a fixed deposit beta on total IE and a separate asset beta on II will reproduce this only if the two betas match.
- **[Inference]** The "IB" line probably includes asset-management-type fees. The fiduciary line is essentially zero (≤0.01bn per quarter), and "other ex-fiduciary" averages only 0.57bn per quarter. Yet a Morgan Stanley FY2023 10-K search snippet reports asset-management and related fees of $5.2bn for 2023 (about 1.3bn per quarter). The mapping in `revenue_line_composition.csv` therefore likely assigns asset-management fees to the IB or brokerage lines. This is not verified: I could not confirm the MDRM labels (search returned no item definitions) and the 10-K fetch failed (4.8 KB error page).

## 3. Co-movement (descriptive, not causal)

`comovement_table.csv`: 2 scalings × 8 components × 8 driver changes × lags 0–2 × 3 windows = 1,152 rows, with Pearson and Spearman. Windows: full training targets (61 quarters), last 32 training quarters (31 targets, 2016Q4–2024Q2), and full sample excluding 2020Q1–2021Q2. Driver changes are quarterly averages; equity issuance is a flow.

Key same-quarter correlations (full-sample Pearson, last-32 in brackets):
- IE vs Δ3m rate: +0.88 [+0.89].
- II vs Δ3m rate: +0.83 [+0.87].
- IB fees vs Δ log NASDAQ: +0.51 [+0.59].
- IB fees vs Δ log VIX: −0.34 [−0.26]. IB fees vs Δ BAA spread: −0.27 [−0.24].
- Brokerage vs Δ BAA spread: −0.46 [−0.24]. Brokerage vs Δ slope: +0.29.
- Other NIR (residual) vs Δ log VIX: −0.35 [−0.56].
- NII vs Δ3m rate: −0.05 [−0.07]; at lag 2, −0.13 [−0.21].
- NII vs Δ deposit share at lag 2: +0.28 [+0.19].
- NII vs Δ slope at lag 2: +0.28 [+0.30].
- NIR vs Δ3m: −0.18 [−0.31]. NIR vs Δ log NASDAQ: +0.28 [+0.19].
- Trading vs Δ log VIX: lag 0 +0.12 [+0.25]; lag 1 −0.05 [+0.41]; lag 2 −0.05 [−0.50]. Sign unstable across lags.
- IB vs Δ equity issuance: +0.12 [+0.08].

Significance: with about 60 observations, |r| above about 0.25 is significant at 5% (two-sided). With about 1,152 correlations, some spurious hits are expected. Treat the table as a list of candidates.

## 4. Published elasticities

See `elasticities.csv` (18 rows: study, quantity, estimate, sample, URL, source type, verification status). Verified numbers:
- DSS (JF 2021): NIM beta 0.006 (all banks), 0.015 (top 5%); expense beta 0.345 / 0.417.
- DSS: the 340bp cumulative NIM loss per 100bp is a counterfactual (liabilities priced at market rates, duration gap 3.4 years). It is not a realised response.
- NY Fed (2023): cumulative IB deposit beta almost 0.4 by 2022:Q4.
- Fed SFOS (2023): retail deposit beta 35%; wholesale 54% / 68%.
- MS Q1 2023 10-Q: asset-management revenue −7% year on year, "primarily due to lower fee-based asset levels ... resulting from lower market levels". The sensitivity section is qualitative; no numeric elasticity.
- Not found: IB fee elasticity to issuance; trading elasticity to VIX; asset-management fee elasticity to the equity index.

## 5. Contradictions with the project's assumptions

1. **Near-zero NII response to +100bp.** Partly supported. The top-5% NIM beta (0.015) and the 2022–23 pass-through (0.02) agree. But the 2019 cuts show NII rising when rates fall (+0.18pp of assets per 0.67pp cut), so the response is asymmetric, not just near zero. Do not use the DSS 340bp number as an observed NII sensitivity.
2. **Deposit beta on total IE.** Morgan Stanley's IE pass-through (0.38–0.58 per pp) is higher than the deposit-only benchmark (0.35–0.42). IE includes non-deposit funding. If the project applies a deposit beta to total IE, it understates the expense response.
3. **Negative GDP coefficient for NIR.** Not tested here (I used no GDP data). Our evidence points the other way for equity: NIR co-moves positively with the equity index (+0.28, +0.19) and negatively with the 3-month rate. H12 tests whether the GDP sign is an omitted-equity effect.
4. **Line-level composition.** The project's split (IB 44%, brokerage 21%, trading 29%, fiduciary 0.04%) is inconsistent with the 10-K asset-management figure and with a near-zero fiduciary line. Treat the IB and brokerage series as mixed fee lines until the MDRM labels are checked.
5. **IB fees and equity issuance.** The issuance link is weak (+0.12 / +0.08). The equity index is the stronger correlate (+0.51 / +0.59). Net issuance is mostly negative (buybacks), so a level-based issuance regressor may mislead.
6. **Trading and volatility.** The sign flips across episodes and lags. Trading should not be modelled with a fixed volatility elasticity.

## 6. Hypotheses

`hypotheses.csv`: 13 rows (H1–H13), each with variables, expected sign, a test on the 20 origins with 32-quarter windows, a rejection rule, and priority. Priority 1: H1, H2, H3, H6, H12. The origin dates are those used by the existing training scripts; I did not re-check the exact list, so the next agent should take it from `Modeling_VAR_training.R` or the follow-up README.

## 7. Limitations

- 62 quarters, overlapping windows, serial correlation. Correlations are descriptive.
- Quarterly averages of daily market series. Y-9C income is de-cumulated from YTD. Balance-sheet items are quarter-end.
- Market proxies: NASDAQ Composite (FRED S&P 500 starts 2016 on the free download); BAA–10y spread (ICE HY and IG OAS series cover only about 3 years on FRED, so not usable); VIX quarterly average.
- Equity-issuance series (BOGZ1FU103164155Q, excl. eREITs): the title was confirmed via search snippet, and I divided by 4 on the basis of a Fed file description. Units and seasonal adjustment not verified against the Fed file. The series is mostly negative.
- No free public quarterly M&A or IB volume series was found. This is a gap.
- Line mapping labels not verified against MDRM. Fiduciary is near zero. Asset-management fee location is unknown.
- The 2020–21 M&A period and the 2020 shock sit inside training windows; the sensitivity window excludes 2020Q1–2021Q2.

## 8. Files

- This file: `episode_drivers.md`
- `comovement_table.csv`, `elasticities.csv`, `hypotheses.csv`, `episode_pass_through.csv`, `data_public/episode_summary.csv` (episode window means)
- Scripts: `scripts/download_fred_training_window.sh`, `scripts/extract_ms_training_lines.py`, `scripts/decumulate_ms_lines.py`, `scripts/build_training_panel.py`, `scripts/episodes_and_comovement.py`, `scripts/episode_pass_through.py`, `scripts/html_beta_snippets.py`
- Data: `data_public/` (FRED series, `download_log.csv`, FFIEC line extracts, training panel)
- Source extracts: `data_public/published_sources_text/` (DSS JF text, MS Q1 2023 10-Q text, NY Fed page, Fed SFOS page, with SHA-256 checksums)

Nothing was committed. The parent folder's `NII_*` and `NIR_*` files were not touched.
