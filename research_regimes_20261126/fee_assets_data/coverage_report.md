# Coverage and validation report

## What ran

`extract_fee_assets.py` queried SEC submissions for CIK 895421 and parsed the primary 10-Q/10-K HTML filing for each of the 71 quarter ends from 2009 Q1 through 2026 Q3. It used the descriptive SEC User-Agent `Morgan Stanley SEC quarterly fee-asset research project; contact secdata@example.org` (no personal email). `apply_q4_ir_supplements.py` adds Q4-only observations from official Morgan Stanley earnings releases, and `apply_rollforward_fee_rates.py` picks up bps columns embedded in older fee-asset roll-forward tables. No econometric forecast or model estimation was run.

Each observation has a primary SEC filing URL and accession. Each populated series also has its own source URL, unit and exact table/row reference. SEC HTML table references use zero-based positions in the source filing. `after_2024Q2` is `TRUE` for the nine rows from 2024 Q3 through 2026 Q3. All 71 primary filings were found; the extraction-error field is blank for all rows.

## Coverage by series

| Series | Non-missing / 71 | Observed quarters | Missing quarters in this extraction |
|---|---:|---|---|
| Fee-based client assets (USD bn) | 50 | 2014 Q2–2026 Q3, continuous | 2009 Q1–2014 Q1. Early filings include a fee-based share of total client assets but the absolute fee-based balance was not captured in this pass. |
| Total client assets (USD bn) | 45 | 2009 Q1–2014 Q1 and 2020 Q4–2026 Q3 | 2014 Q2–2020 Q3. The strict parser did not find the exact compatible row in the selected 10-Q/10-K; it may be under older/alternate labels or a separate supplement. |
| Fee-based opening assets, inflows, outflows, market impact, derived net flow (USD bn) | 29 each | 2015 Q2–Q3; 2016 Q1–Q3; 2017 Q1–Q3; 2018 Q1–Q3; 2019 Q1–Q3; 2020 Q1–Q3; 2021 Q1–Q3; 2022 Q1–Q3; 2023 Q1–Q3; 2024 Q1–Q2; 2025 Q2 | 2009 Q1–2015 Q1; 2015 Q4; 2016 Q4; 2017 Q4; 2018 Q4; 2019 Q4; 2020 Q4; 2021 Q4; 2022 Q4; 2023 Q4; 2024 Q3–2025 Q1; 2025 Q3–2026 Q3. Q4 annual filings generally do not supply quarter-only roll-forward components; later filings changed to aggregate flow reporting. |
| Separate fee-based Other adjustment (USD bn) | 0 | — | 2009 Q1–2026 Q3. No explicit Other column was found in the compatible Wealth Management fee-asset roll-forward tables. |
| Aggregate fee-based asset flows (USD bn) | 40 | 2014 Q1–2026 Q3, with gaps | 2009 Q1–2013 Q4; 2014 Q4; 2015 Q4; 2016 Q4; 2017 Q1–Q2 and Q4; 2018 Q4; 2019 Q4; 2020 Q4; 2021 Q4; 2022 Q4. Q4 2023–Q4 2025 were added from official earnings-release tables. |
| Reported Wealth Management net new assets (USD bn) | 21 | 2021 Q1–2026 Q3, with gaps | 2009 Q1–2020 Q4; 2021 Q4; 2022 Q4. Q4 2023–Q4 2025 were added from official earnings-release tables. |
| Reported total fee-based asset fee rate (bps) | 40 | 2015 Q2–2025 Q4, with gaps | 2009 Q1–2015 Q1; 2015 Q4; 2016 Q4; 2025 Q3; 2026 Q1–Q3. The rate is an annualized, quarterly-average rate where that table is reported. |
| WM asset-management revenue (USD mn) | 30 | 2018 Q1–2026 Q3, with gaps | 2009 Q1–2017 Q4; 2018 Q4; 2019 Q4; 2020 Q4; 2021 Q4; 2022 Q4. Q4 2023–Q4 2025 were added from official earnings releases. |
| Investment Management point-in-time AUM (USD bn) | 12 | 2023 Q4–2026 Q3, continuous | 2009 Q1–2023 Q3. This first pass only extracted the explicit asset-class roll-forward table. |
| Investment Management asset-management and related fees (USD mn) | 21 | 2021 Q1–2026 Q3, with gaps | 2009 Q1–2020 Q4; 2021 Q4; 2022 Q4. Q4 2023–Q4 2025 were added from official earnings releases. |
| Consolidated Asset management revenue (USD mn) | 27 | 2018 Q1–2026 Q3, excluding Q4 | 2009 Q1–2017 Q4 and each Q4 from 2018 through 2025. The selected SEC primary filings' consolidated quarterly income-statement table was captured from 2018 Q1; annual 10-K values were not presented as quarterly observations. |

“Missing” means blank in this extract, not proof that Morgan Stanley never published the value. Older segment names, inline XBRL table variation, and separate quarterly releases can contain additional comparable observations; these were not all harmonized. Do not interpolate or treat annual/YTD values as single-quarter numbers.

## Cross-check against the existing pilot

The three overlapping Q2 pilot rows match exactly on opening and closing fee assets, inflows, outflows, signed market impact, reported total fee-based asset rate, and WM asset-management revenue:

| Quarter | Fee assets open / close (USD bn) | Inflows / outflows (USD bn) | Market impact (USD bn) | Fee rate (bps) | WM asset-management revenue (USD bn) |
|---|---:|---:|---:|---:|---:|
| 2022 Q2 | 1,873 / 1,717 | 89 / 60 | -185 | 64 | 3.510 |
| 2023 Q2 | 1,769 / 1,856 | 90 / 67 | 64 | 64 | 3.452 |
| 2024 Q2 | 2,124 / 2,188 | 113 / 88 | 39 | 63 | 3.989 |

The derived quarterly simple net flow (inflows less outflows) is 29, 23 and 25 USD bn. The aggregate fee-based asset-flow disclosure is a separate measure (28.5, 22.7, 26.0 USD bn respectively), and reported WM net new assets is another series (52.9, 89.5, 36.4 USD bn). These values are not interchangeable.

The pilot's illustrative advisory amount also reproduces exactly from the new rows: average opening/closing fee-based assets × annualized fee rate ÷ 4. The resulting values are 2.872, 2.900 and 3.3957 USD bn. This is a mechanical fee-rate bridge, not a reconciliation to WM asset-management revenue.

The source table roll-forward identity was checked for all 29 rows with detailed components. Opening assets + inflows − outflows + signed market impact + any separately reported Other adjustment equals the closing balance within source rounding in all 29 rows.

## Source and vintage limits

- Q4 2023 observations are from the 4Q 2023 comparative column in Morgan Stanley's [4Q 2024 earnings release](https://www.morganstanley.com/about-us-ir/shareholder/4q2024.pdf). Q4 2024 and Q4 2025 observations use the current-quarter columns of the 4Q 2024 and [4Q 2025 earnings releases](https://www.morganstanley.com/about-us-ir/shareholder/4q2025.pdf), respectively. Each affected series records its own release URL and row reference in the CSV.
- `restated_flag` is `UNKNOWN` on all rows. The data keep original-period filing values, except for explicit Q4 release additions, but a quarter-by-quarter later-filing comparison was not completed. No later restated value was identified or silently substituted. A dedicated restatement/vintage pass remains necessary before modelling a final revision-aware series.
- The SEC consolidated Asset management revenue line is not reconciled to FR Y-9C C888 here. Differences in reporting perimeter/classification mean the SEC measure should be treated as a driver/proxy until a separate bridge is built.

## Decision question

Should the modelling series begin in 2014 Q2, when an absolute fee-based client-asset balance is continuously captured here, or should the 2009 Q1 start be retained with the fee-based balance left missing before that date?
