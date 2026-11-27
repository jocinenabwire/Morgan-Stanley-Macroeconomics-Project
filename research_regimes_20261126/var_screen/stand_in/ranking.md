# Morgan Stanley VAR driver screen — Stand-in database

The screen attempted 16 single drivers and 28 pairs. Benjamini–Hochberg retained **0 of 80** main single-driver lag tests at 5%. Benjamini–Yekutieli retained **0**.

Under a complete null, expect 4.00 raw p-values below 0.05 with valid marginal p-values. The observed count was 4. A 20,000-run simulation of independent uniform p-values averaged 0.055 BH survivors per screen. The actual tests share drivers and outcomes.

The count of BH survivors with positive four-quarter forecast skill against both repeat-last and the same-rows bank-only model was **0**, using the 26 common internal validation origins.

R² values in the forecast columns are reductions in squared forecast error relative to repeat-last. Negative values indicate higher squared error. FEVD measures the fraction of forecast error variance attributed to the driver block under the fixed recursive order. In-sample values are ordinary and adjusted R² of the fitted outcome. † indicates exposure to revisions in the driver snapshot. All results use the historical bank outcomes file.

Every ranked single driver for PPNR trailed repeat-last at four quarters.

Every ranked PPNR pair trailed repeat-last at four quarters.

These results are provisional and use the locally assembled candidate set.

For C888, the Nasdaq-return VAR attributed 30.4% of four-quarter forecast error variance to equity innovations. Its four-quarter rolling R² versus repeat-last was -16.7%.

## Leading single drivers

| Target | Driver(s) | R² h=1 | R² h=4 | Bank-only R² h=4 | FEVD h=4 (90% band) | In-sample R² / adjusted |
|---|---|---:|---:|---:|---:|---:|
| PPNR | term_spread_10y_3m | -124.9% | -68.1% | -183.5% | 2.9% [0.5%, 7.5%] | 31.0% / 24.7% |
| NIR | baa_spread | 26.5% | 40.9% | 38.4% | 6.3% [2.1%, 10.4%] | 21.7% / 13.0% |
| NIE | unemployment_gap † | 26.2% | 41.0% | 34.2% | 2.0% [0.3%, 8.1%] | 5.9% / -4.6% |
| NNI | fed_funds | -53.5% | 3.1% | -0.3% | 3.4% [0.4%, 9.8%] | 21.2% / 12.4% |
| C888 | term_spread_10y_3m | -0.7% | 27.8% | -19.4% | 3.9% [1.0%, 25.0%] | 87.1% / 85.9% |

## Leading pairs

| Target | Driver(s) | R² h=1 | R² h=4 | Bank-only R² h=4 | FEVD h=4 (90% band) | In-sample R² / adjusted |
|---|---|---:|---:|---:|---:|---:|
| PPNR | ms_deposits + term_spread_10y_3m † | -149.3% | -63.7% | -167.7% | 3.2% [1.1%, 10.9%] | 29.2% / 21.0% |
| NIR | gdp_real_level + vix † | -20.5% | 44.2% | 38.4% | 0.6% [1.0%, 12.8%] | 20.0% / 9.4% |
| NIE | ms_deposits + term_spread_10y_3m † | 29.5% | 41.0% | 27.3% | 9.5% [5.7%, 13.4%] | 10.0% / -2.4% |
| NNI | gdp_real_level + vix † | -131.0% | 16.3% | -0.3% | 3.6% [2.0%, 12.4%] | 21.3% / 11.0% |
| C888 | gdp_real_level + term_spread_10y_3m † | -18.5% | 44.9% | -19.4% | 6.2% [3.6%, 31.7%] | 87.6% / 86.2% |

## Lag-test survivors

No single-driver lag test passed the 5% BH threshold.

## Lead single-driver sensitivity

| Target | Driver(s) | Two-lag R² h=4 | Change-model R² h=4 | Early FEVD h=4 | Late FEVD h=4 |
|---|---|---:|---:|---:|---:|
| PPNR | term_spread_10y_3m | -72.7% | -48.7% | 0.6% | 16.2% |
| NIR | baa_spread | 37.2% | 4.1% | 9.9% | 14.1% |
| NIE | unemployment_gap | -212.4% | 14.2% | 1.2% | 8.6% |
| NNI | fed_funds | -4.6% | -271.1% | 0.7% | 30.2% |
| C888 | term_spread_10y_3m | 8.6% | -8.6% | 7.6% | 1.5% |

The two FEVD columns use independently refitted 2009 Q1–2016 Q4 and 2017 Q1–2024 Q2 samples. Splits have fewer observations and target dynamics may shift.

## Pair selection and scope

Shortlist = cbo_output_gap, fed_funds, gdp_growth_yoy, gdp_real_level, ms_deposits, ms_total_assets, term_spread_10y_3m, vix. Unmatched anchor roles = none.

The pair shortlist uses targets through 2016 Q4. Every ranked forecast uses targets through 2024 Q2. Pair lag tests and specification sensitivities are exploratory. A strong impact FEVD can coexist with weak forecasts because the future innovation is unknown at the forecast origin.

Elapsed time was 26.4 seconds with 199 bootstrap draws per full-training fit.
