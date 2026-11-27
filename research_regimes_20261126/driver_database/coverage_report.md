# Coverage and construction report

## Scope

- 60 candidate variables across 15 metadata categories.
- `drivers_long.csv` contains 5,220 date-variable rows: 87 quarter-ends from 2005-03-31 through 2026-09-30, with blank `value` cells where a source observation is unavailable.
- `post_cutoff_rows.csv` contains 540 date-variable rows after the 2024 Q2 training cutoff (`after_2024Q2=true`). A screening run should mask these rows before estimation.
- `download_log.csv` contains SHA-256 hashes for 25 bundled raw input files. Most were copied from existing project snapshots; its timestamp records the bundle build/copy time, not necessarily each underlying source's original retrieval time. The KC Fed CSV was fetched live on 2026-11-27 with a generic User-Agent.

## Variable count by category

| Category | Count |
|---|---:|
| rates | 6 |
| real_activity | 3 |
| output_gap | 7 |
| labor | 7 |
| prices | 2 |
| equity | 4 |
| volatility | 2 |
| credit | 3 |
| financial_conditions | 1 |
| housing_cre | 2 |
| commodities_fx | 2 |
| liquidity_funding | 4 |
| issuance_activity | 1 |
| expectations | 1 |
| ms_balance_sheet | 15 |

Eight variables have all 87 quarterly observations: the three GDP level/growth measures, recursive HP gap, full-sample HP gap, Hamilton gap, trailing-10-year growth deviation, and KC Fed u*.

## Output-gap versions

- `gdp_gap_cbo_pct`: 100 × (GDPC1 / GDPPOT − 1), through 2024 Q2 because the local CBO potential-GDP snapshot ends there.
- `gdp_gap_cbo_log`: 100 × (log GDPC1 − log GDPPOT), same coverage.
- `gdp_gap_hp_recursive`: recursive, one-sided endpoint HP filter on log real GDP (lambda=1600), using data only through each quarter. It is safe from future GDP observations, but it uses revised/current GDP history, not a full real-time vintage history.
- `gdp_gap_hp_fullsample`: conventional two-sided HP on the available full sample (lambda=1600). It is ex-post and contains look-ahead information.
- `gdp_gap_hamilton_8_4`: recursive Hamilton (2018) regression-filter residual with h=8, p=4; coefficient estimates for quarter t use only prior target observations.
- `gdp_growth_dev_trailing10y`: annualized q/q real GDP growth less its trailing 40-quarter mean.
- `gdp_growth_minus_potential`: annualized q/q real GDP growth less CBO potential-GDP growth, through 2024 Q2.

GDP history before 2008 Q1 is taken from the local Philadelphia Fed real-time GDP file using its 2024 Q2 vintage; 2008 Q1 onward uses the local current GDPC1 snapshot. The splice exists to initialize the filters far enough back to provide 2005 values. This is not an internally consistent single-vintage GDP history and should be treated as a research construction, not a point-in-time series.

## Key coverage limits

- Treasury rates, fed funds, VIX and Baa spread: local daily/monthly snapshots end at 2024 Q2. Therefore their post-cutoff rows are blank. `treasury_2y` and `spread_2y_10y` have no values because a DGS2 raw snapshot was absent and the FRED CSV download route failed in this session.
- GDPPOT, NROU, UNRATE and PAYEMS: local archived snapshots end at 2024 Q2. CBO output gaps and unemployment gaps therefore stop there. The Kansas City Fed u* level itself is available monthly through 2026 Q3, but its gap is limited by the local UNRATE snapshot.
- `finance_wage_growth_yoy`: 2009 Q1–2026 Q3. `cpi_inflation_qoq_ann`: 2008 Q2–2026 Q3. Core CPI is included as a named candidate but has no raw CPILFESL file.
- S&P 500 level/returns and realized volatility: S&P 500 raw snapshot starts in late 2016 (first quarterly endpoint 2016 Q4); return begins one quarter later. NASDAQ starts 2008 Q1.
- VIX and Baa series stop at 2024 Q2; NFCI credit subindex runs from 2008 Q1 to 2026 Q3.
- CRE series `COMREPUSQ159N` is a percent change from a year earlier, not a price-index level. It runs 2008 Q1–2026 Q1.
- Aggregate bank loans (`BUSLOANS`) run 2007 Q1–2024 Q2. Corporate net equity issuance runs 2008 Q1–2024 Q2. SPF four-quarters-ahead Treasury-bill median forecasts run 2014 Q2–2024 Q2.
- Morgan Stanley balance-sheet series run 2009 Q1–2026 Q3. HTM securities begin 2015 Q1 in the source file. Fee-based client assets run 2014 Q2–2026 Q3.

## Explicit candidates with no observed values in this build

These IDs remain in both `drivers_meta.csv` and `drivers_long.csv` with blank values for all dates, so they cannot be mistaken for zeros:

- `treasury_2y` (DGS2), `spread_2y_10y` (requires DGS2)
- `core_cpi_inflation_yoy` (CPILFESL), `high_yield_oas` (BAMLH0A0HYM2), `nfci_broad` (NFCI)
- `house_prices_log` (CSUSHPISA), `wti_oil_log` (DCOILWTICO), `broad_dollar_log` (DTWEXBGS)
- `bank_deposits_growth_yoy` (DPSACBW027SBOG), `money_market_fund_assets_log` (MMMFFAQ027S)

Those are valid, named public series candidates, but no local raw snapshot was available. FRED's CSV endpoint returned HTTP/2 errors and request timeouts during this build, so I did not substitute estimates or hand-copy table snippets. MOVE, CBOE trading volume and a geopolitical-risk index were not included because no verified local raw series or consistent quarterly construction was available in the project's existing inputs.

## Vintage and lag interpretation

- `real_time_vintage_available=yes` means the source provides an archive or the observation itself is not materially revised; it does not mean the current `drivers_long.csv` was reconstructed from each historical vintage.
- Only the SPF source directly carries release-date information in the reused data. Most source vintages are current snapshots. For a clean 2024 Q2-origin exercise, use the available ALFRED/Philadelphia vintage files where possible and observe `publication_lag_quarters`.
- The Kansas City Fed model-based u* series has no historical real-time snapshot in this bundle; metadata marks it `no`. Its estimates are not official Federal Reserve System policy estimates.
- Morgan Stanley Y-9C balances are quarter-end stocks converted from USD thousands to USD billions. Interest-bearing deposits and balances are summed across domestic/foreign fields; equity capital is assets minus liabilities. The local field names are used as series IDs where the exact Y-9C form mnemonic was not verified from the raw source extract.

## Build and structural checks

Run `python3 scripts/build_driver_database.py` from this folder. The script copies existing inputs into `raw/`, rebuilds the long and metadata files, hashes bundled raw files and recreates the post-cutoff listing. Current structural checks confirmed one row per date-variable pair, 60 unique variable IDs, 87 unique quarter-end dates, category counts above, and 540 post-cutoff rows. No VAR was estimated in this build.
