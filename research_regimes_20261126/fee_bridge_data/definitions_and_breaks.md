# Fee-bridge inputs: definitions, provenance limits and breaks

## Series and units

The CSV has one row for each reporting quarter (2014 Q1–2026 Q3). Each metric has its own value, unit, source URL, table/row reference, first-public-date, document-type and restatement fields. Revenues are USD millions; fee-based client assets and Investment Management AUM are USD billions. Blank values mean not extracted or not verified; they are not zero.

| CSV series | Meaning / scope |
|---|---|
| `wm_asset_management_revenue` | Wealth Management segment asset management revenue. |
| `wm_transactional_revenue` | Wealth Management transactional revenue when separately reported. |
| `wm_fee_based_client_assets` | Period-end WM fee-based client assets, carried over from the existing fee-assets extract for cross-checking; it is not IM AUM or total WM client assets. |
| `im_asset_management_and_related_fees` | Investment Management segment asset management and related fees. |
| `im_aum` | Investment Management point-in-time assets under management. This is the end-period AUM measure where found, not average AUM used to earn quarterly fees. |
| `wm_reported_fee_based_asset_fee_rate` | Existing extract's reported annualized fee rate for advisory services associated with total WM fee-based assets. This is not a quarterly yield or an observed dollar advisory numerator. |
| `is_investment_banking_revenue` | IS segment investment banking revenue. |
| `is_advisory_revenue` | IS investment banking advisory revenue. |
| `is_equity_underwriting_revenue`, `is_fixed_income_underwriting_revenue` | IS underwriting subcomponents, where disclosed separately. They sum to total underwriting; advisory plus underwriting sums to IS investment banking revenue subject to source rounding. |
| `consolidated_investment_banking_revenue`, `consolidated_asset_management_revenue`, `consolidated_commissions_and_fees_revenue` | Consolidated SEC income-statement categories. They are SEC GAAP lines, not FR Y-9C BHCKC888 components. Consolidated asset management includes fees from multiple business segments; its name does not imply a WM-only scope. |
| `fr_y9c_bhckc888` | Reported FR Y-9C C888 (investment banking plus investment advisory/management services) as standalone quarterly USD millions. Raw FFIEC/NIC schedule values are YTD USD thousands, converted by same-year differencing. |
| `c888_less_consolidated_sec_investment_banking` | Arithmetic residual: quarterly FR Y-9C C888 less consolidated SEC income-statement investment banking revenue. It is not an identified WM advisory numerator: deal-fee detail and Investment Management fees remain mixed in it. |

`Q1`–`Q3` segment and consolidated revenue values come from that quarter's SEC 10-Q. For Q4, the script calculates annual 10-K reported value less the Q1, Q2 and Q3 10-Q quarterly values only when all four inputs are found; the source URL field lists the 10-K and all three 10-Qs, and the table reference records the annual-minus-quarterly calculation. A derived Q4 is not a directly reported value. Wealth Management asset-management values found in the existing extract retain its source references; existing IM fees/AUM and fee-based-asset values are reused where the filing parser did not find them.

`merge_y9c_residual.py` joins the repository's `y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv` by report date and carries its per-quarter FFIEC/NIC source URL. The Y9C residual is a transparent arithmetic check; it does not isolate the asset-linked advisory component required to promote the fee bridge.

## First-public date and restatement vintage

`filing_date` is the confirmed SEC filing date for the row's primary 10-Q/10-K. The series-level `first_public_date` is intentionally blank until the relevant quarter's earnings release or financial supplement is matched to that exact metric, perimeter and value. Earnings releases often precede the 10-Q; treating the filing date as first public would be unsafe. This is demonstrated by Morgan Stanley's [2Q 2014 earnings release](https://www.morganstanley.com/about-us-ir/shareholder/2q2014.pdf), dated July 17, 2014, which says the Firm reported updated results in the 10-Q filed August 5, 2014. Accordingly the filing values are retained as a distinct SEC-filing vintage and the release originals have not been populated as verified restatements.

`*_restated_value` and the restatement source/date columns remain blank. `*_restatement_status=UNKNOWN` means later comparative filings were not systematically checked; it does not mean the value was never revised. Where the existing extract supplied a value, its own source is retained but the value's public-release-vintage status has not been independently re-audited. Until a quarter-by-quarter comparison is finished, do not use this dataset as proof of release-audited real-time availability.

## Known definitions and perimeter breaks

| Period | Change / evidence | Implication for a C888 bridge |
|---|---|---|
| 2014 Q1 onward | Historical consolidated statements may label the consolidated asset-management category “Asset management, distribution and administration fees”; later filings shorten this to “Asset management.” 2014 segment tables also use “Advisory revenues,” “Equity underwriting revenues” and “Fixed income underwriting revenues,” while later tables shorten some labels. | Similar labels do not ensure identical product scope; retain source row labels and do not equate this consolidated line with WM advisory revenue. |
| 2014 Q2 | The release-to-10-Q update noted above is an observed vintage/revision event. | A later 10-Q value must not silently replace its release original in an origin-available dataset. |
| 2020 Q4 | Morgan Stanley completed the E*TRADE acquisition on October 2, 2020; see the [2020 Form 10-K](https://www.sec.gov/Archives/edgar/data/895421/000089542121000286/ms-20201231.htm). | First quarter-end under the expanded WM perimeter. Pre-close WM FBA/revenue observations are not restated on the acquired perimeter here. |
| 2021 Q1 | Eaton Vance acquisition completed March 1, 2021; see the [2021 Q1 Form 10-Q](https://www.sec.gov/Archives/edgar/data/895421/000089542121000334/ms-20210331.htm). | IM AUM and fees step up with the acquired business; they can affect C888 without a corresponding WM FBA change. |
| 2023 reporting / 2024 Q2 disclosure | The 2024 Q2 10-Q describes combining Retail Municipal and Corporate Fixed Income with Parametric retail customized solutions, shifting $6bn of AUM from Fixed Income to Alternatives and Solutions. See the [2024 Q2 Form 10-Q](https://www.sec.gov/Archives/edgar/data/895421/000089542124000403/ms-20240630.htm), Investment Management AUM discussion. | Total IM AUM is unchanged by this category move, but component mix and fee yield can change. |

These are documented material events and label changes, not a complete historical audit of every segment redefinition or reclassification. The SEC segment tables and release supplements should be compared quarter by quarter before fitting a fee yield across any transition.
