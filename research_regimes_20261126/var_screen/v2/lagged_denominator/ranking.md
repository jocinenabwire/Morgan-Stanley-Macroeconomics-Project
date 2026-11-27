# Morgan Stanley VAR driver screen — Full database

The screen attempted 44 single drivers and 28 pairs. Benjamini–Hochberg retained **1 of 220** main single-driver lag tests at 5%. Benjamini–Yekutieli retained **0**.

Under a complete null, expect 11.00 raw p-values below 0.05 with valid marginal p-values. The observed count was 26. A 20,000-run simulation of independent uniform p-values averaged 0.055 BH survivors per screen. The actual tests share drivers and outcomes.

The count of BH survivors with positive four-quarter forecast skill against both repeat-last and the same-rows bank-only model was **1**, using the 26 common internal validation origins.

R² values in the forecast columns are reductions in squared forecast error relative to repeat-last. Negative values indicate higher squared error. FEVD measures the fraction of forecast error variance attributed to the driver block under the fixed recursive order. In-sample values are ordinary and adjusted R² of the fitted outcome. † indicates exposure to revisions in the driver snapshot. All results use the historical bank outcomes file.

Every ranked PPNR pair trailed repeat-last at four quarters.

The catalog contains 60 IDs, including 10 without training values, 4 scaled copies of tested drivers, and 1 using a two-sided GDP trend. See the driver audit for eligibility and aliases.

For C888, the Nasdaq-return VAR attributed 28.3% of four-quarter forecast error variance to equity innovations. Its four-quarter rolling R² versus repeat-last was -25.8%.

## Leading single drivers

| Target | Driver(s) | R² h=1 | R² h=4 | Bank-only R² h=4 | FEVD h=4 (90% band) | In-sample R² / adjusted |
|---|---|---:|---:|---:|---:|---:|
| PPNR | natural_unemployment_rate_cbo † | -30.6% | 0.3% | -156.0% | 2.2% [0.7%, 4.8%] | 43.7% / 38.5% |
| NIR | unemployment_gap_kcfed † | 9.9% | 33.7% | 27.7% | 0.5% [0.2%, 14.3%] | 23.4% / 14.7% |
| NIE | unemployment_gap_kcfed † | 11.7% | 44.9% | 36.9% | 0.5% [0.1%, 5.6%] | 3.3% / -7.7% |
| NNI | payrolls_growth_yoy † | -52.0% | 4.6% | -1.7% | 5.4% [0.3%, 18.9%] | 25.9% / 17.6% |
| C888 | spread_10y_3m † | -0.4% | 29.3% | -27.5% | 5.7% [0.9%, 29.4%] | 86.4% / 85.1% |

## Leading pairs

| Target | Driver(s) | R² h=1 | R² h=4 | Bank-only R² h=4 | FEVD h=4 (90% band) | In-sample R² / adjusted |
|---|---|---:|---:|---:|---:|---:|
| PPNR | ms_subordinated_debt + spread_10y_3m † | -132.8% | -50.0% | -157.9% | 11.3% [3.1%, 31.1%] | 37.8% / 30.7% |
| NIR | gdp_gap_cbo_log + gdp_growth_qoq_ann † | -35.5% | 32.1% | 27.7% | 5.9% [2.2%, 26.5%] | 27.7% / 18.0% |
| NIE | ms_interest_bearing_balances + spread_10y_3m † | 33.0% | 51.0% | 32.6% | 7.3% [4.8%, 21.4%] | 13.7% / 1.9% |
| NNI | ms_deposits_interest_bearing + ms_interest_bearing_balances † | -50.8% | -3.0% | -5.7% | 4.6% [1.8%, 19.9%] | 25.9% / 15.7% |
| C888 | gdp_growth_qoq_ann + spread_10y_3m † | -6.1% | 33.1% | -27.5% | 6.7% [3.6%, 32.3%] | 87.3% / 85.8% |

## Lag-test survivors

| Target | Driver | Raw p | BH q | BY q | R² h=4 | R² h=4 vs bank-only |
|---|---|---:|---:|---:|---:|---:|
| PPNR | natural_unemployment_rate_cbo | 0.00007 | 0.0153 | 0.0912 | 0.3% | 61.0% |

## Lead single-driver sensitivity

| Target | Driver(s) | Two-lag R² h=4 | Change-model R² h=4 | Early FEVD h=4 | Late FEVD h=4 |
|---|---|---:|---:|---:|---:|
| PPNR | natural_unemployment_rate_cbo | -130.1% | -36.5% | 15.6% | 0.9% |
| NIR | unemployment_gap_kcfed | -2169.5% | 5.6% | 15.0% | 38.3% |
| NIE | unemployment_gap_kcfed | -36950.6% | 27.8% | 5.4% | 17.2% |
| NNI | payrolls_growth_yoy | -221.0% | -23.9% | 1.7% | 19.6% |
| C888 | spread_10y_3m | 11.2% | -8.2% | 10.1% | 1.5% |

The two FEVD columns use independently refitted 2009 Q1–2016 Q4 and 2017 Q1–2024 Q2 samples. Splits have fewer observations and target dynamics may shift.

## Pair selection and scope

Shortlist = gdp_gap_cbo_log, gdp_growth_minus_potential, gdp_growth_qoq_ann, ms_deposits_interest_bearing, ms_interest_bearing_balances, ms_subordinated_debt, ms_total_assets, spread_10y_3m. Unmatched anchor roles = none.

The pair shortlist uses targets through 2016 Q4. Every ranked forecast uses targets through 2024 Q2. Pair lag tests and specification sensitivities are exploratory. A strong impact FEVD can coexist with weak forecasts because the future innovation is unknown at the forecast origin.

Elapsed time was 42.6 seconds with 199 bootstrap draws per full-training fit.
