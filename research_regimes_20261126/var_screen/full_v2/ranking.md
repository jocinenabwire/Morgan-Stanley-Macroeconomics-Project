# Morgan Stanley VAR driver screen — Full database

The screen attempted 44 single drivers and 28 pairs. Benjamini–Hochberg retained **1 of 220** main single-driver lag tests at 5%. Benjamini–Yekutieli retained **0**.

Under a complete null, expect 11.00 raw p-values below 0.05 with valid marginal p-values. The observed count was 14. A 20,000-run simulation of independent uniform p-values averaged 0.055 BH survivors per screen. The actual tests share drivers and outcomes.

The count of BH survivors with positive four-quarter forecast skill against both repeat-last and the same-rows bank-only model was **1**, using the 26 common internal validation origins.

R² values in the forecast columns are reductions in squared forecast error relative to repeat-last. Negative values indicate higher squared error. FEVD measures the fraction of forecast error variance attributed to the driver block under the fixed recursive order. In-sample values are ordinary and adjusted R² of the fitted outcome. † indicates exposure to revisions in the driver snapshot. All results use the historical bank outcomes file.

Every ranked PPNR pair trailed repeat-last at four quarters.

The catalog contains 60 IDs, including 10 without training values, 4 scaled copies of tested drivers, and 1 using a two-sided GDP trend. See the driver audit for eligibility and aliases.

For C888, the Nasdaq-return VAR attributed 30.4% of four-quarter forecast error variance to equity innovations. Its four-quarter rolling R² versus repeat-last was -16.7%.

## Leading single drivers

| Target | Driver(s) | R² h=1 | R² h=4 | Bank-only R² h=4 | FEVD h=4 (90% band) | In-sample R² / adjusted |
|---|---|---:|---:|---:|---:|---:|
| PPNR | natural_unemployment_rate_cbo † | -12.9% | 5.7% | -183.5% | 0.5% [0.2%, 2.5%] | 44.3% / 39.3% |
| NIR | unemployment_gap_kcfed † | 24.0% | 41.0% | 38.4% | 0.0% [0.1%, 6.1%] | 19.9% / 11.0% |
| NIE | natural_unemployment_rate_cbo † | 32.5% | 42.9% | 34.2% | 0.2% [0.0%, 1.0%] | 5.4% / -5.1% |
| NNI | payrolls_growth_yoy † | -50.5% | 7.1% | -0.3% | 4.0% [0.2%, 15.0%] | 23.4% / 14.9% |
| C888 | natural_unemployment_rate_cbo † | -0.2% | 38.5% | -19.4% | 0.2% [0.1%, 1.7%] | 87.8% / 86.7% |

## Leading pairs

| Target | Driver(s) | R² h=1 | R² h=4 | Bank-only R² h=4 | FEVD h=4 (90% band) | In-sample R² / adjusted |
|---|---|---:|---:|---:|---:|---:|
| PPNR | ms_subordinated_debt + spread_10y_3m † | -152.6% | -54.3% | -167.7% | 11.5% [2.9%, 32.2%] | 36.9% / 29.6% |
| NIR | gdp_gap_cbo_log + ms_interest_bearing_balances † | 19.3% | 37.3% | 36.5% | 1.7% [1.0%, 14.2%] | 21.2% / 10.4% |
| NIE | ms_interest_bearing_balances + spread_10y_3m † | 30.4% | 42.2% | 27.3% | 7.0% [5.5%, 20.9%] | 10.4% / -1.9% |
| NNI | fed_funds_rate + ms_interest_bearing_balances † | -98.4% | 2.2% | -2.9% | 7.3% [3.4%, 19.4%] | 22.5% / 11.8% |
| C888 | gdp_growth_qoq_ann + spread_10y_3m † | -18.5% | 44.9% | -19.4% | 6.2% [3.1%, 33.8%] | 87.6% / 86.2% |

## Lag-test survivors

| Target | Driver | Raw p | BH q | BY q | R² h=4 | R² h=4 vs bank-only |
|---|---|---:|---:|---:|---:|---:|
| PPNR | natural_unemployment_rate_cbo | 0.00008 | 0.0183 | 0.1092 | 5.7% | 66.7% |

## Lead single-driver sensitivity

| Target | Driver(s) | Two-lag R² h=4 | Change-model R² h=4 | Early FEVD h=4 | Late FEVD h=4 |
|---|---|---:|---:|---:|---:|
| PPNR | natural_unemployment_rate_cbo | -113.9% | -14.3% | 4.8% | 1.0% |
| NIR | unemployment_gap_kcfed | -25.8% | -18.8% | 1.2% | 21.4% |
| NIE | natural_unemployment_rate_cbo | -84.1% | -8.4% | 5.6% | 0.2% |
| NNI | payrolls_growth_yoy | -18.4% | -75.6% | 2.7% | 15.4% |
| C888 | natural_unemployment_rate_cbo | 4.0% | -24.7% | 7.5% | 0.0% |

The two FEVD columns use independently refitted 2009 Q1–2016 Q4 and 2017 Q1–2024 Q2 samples. Splits have fewer observations and target dynamics may shift.

## Pair selection and scope

Shortlist = cpi_inflation_qoq_ann, fed_funds_rate, gdp_gap_cbo_log, gdp_growth_qoq_ann, ms_interest_bearing_balances, ms_subordinated_debt, ms_total_assets, spread_10y_3m. Unmatched anchor roles = none.

The pair shortlist uses targets through 2016 Q4. Every ranked forecast uses targets through 2024 Q2. Pair lag tests and specification sensitivities are exploratory. A strong impact FEVD can coexist with weak forecasts because the future innovation is unknown at the forecast origin.

Elapsed time was 43.0 seconds with 199 bootstrap draws per full-training fit.
