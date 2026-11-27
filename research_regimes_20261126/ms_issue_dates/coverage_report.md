# Coverage and validation report

## Output coverage

| Artifact | Rows / scope | Result |
|---|---:|---|
| `source_register.csv` | 150 rows: 50 earnings 8-K exhibits, 50 primary 10-Q/K filings, 50 prior-quarter Y-9C links | All 50 quarters have an exact SEC exhibit link and an SEC 10-Q/K primary-document URL. The Y-9C file URL is recorded, but no historical first-public date was established. |
| `issue_date_calendar.csv` | 50 target quarters, 2014 Q2–2026 Q3 | All SEC 8-K and 10-Q/K dates filled. Historical proposed Y-9C cutoff date and eligibility are `UNKNOWN` in all 50 rows. |
| `fee_banking_bridge_quarterly.csv` | 50 quarters, 2014 Q2–2026 Q3 | Copies the selected fee and banking observations with the existing value-level source URLs/definitions; adds two-vintage 2025Q3 and 2026Q3 advisory-rate provenance. |
| `fee_vintage_register.csv` | 11 metric-period vintage records | Nine Q4 2023 contemporaneous-release values compared to the Q4 2024 comparative column, plus the 2025Q3 / 2026Q3 fee-rate vintages. |
| Scripts | 2 | `build_issue_date_audit.py` assembles output tables from SEC submissions and local input panels. `validate_bridge.py` checks source coverage and residual arithmetic. |

## SEC earnings exhibits and 10-Q/K

- SEC Form 8-K earnings exhibits with a direct SEC exhibit URL: **50/50**.
- SEC acceptance date/time in UTC for the 8-Ks: **50/50**. One 2019 Q2 filing used a documented exception because its item labels do not follow the common earnings-release pattern; its 8-K exhibits are [99.1](https://www.sec.gov/Archives/edgar/data/895421/000115752319001537/a52013522ex99_1.htm) and [99.2](https://www.sec.gov/Archives/edgar/data/895421/000115752319001537/a52013522ex99_2.htm).
- Primary 10-Q/K filing dates, accession numbers and document URLs: **50/50**.
- Filing acceptance date/time in UTC after matching SEC submission records or SEC index headers: **50/50**.
- Earnings-release public-by dates span 2014-07-17 through 2026-10-14. Quarterly 10-Q/K public-by dates span 2014-08-05 through 2026-11-05.
- The 8-K time is an EDGAR acceptance time. A company IR release may have circulated earlier on the same day, and no uniformly archived issuer-side timestamp was established. The calendar is reliable at day resolution, not as a complete intraday earliest-publication history.

## FR Y-9C public availability

- Quarter-specific Y-9C source URLs are in the register, including the raw `BHCFYYYYMMDD.ZIP` links or the input panel's institution-report URL.
- Historical first-public Y-9C release dates from 2014 Q1 through 2026 Q2: **0/50 verified** for the prior-quarter records used in the calendar.
- RSSD 2162966 identity and current raw quarter data are represented in the input Y-9C bridge. The current downloadable copy is not proof of its original publication date.
- FFIEC/NIC says records are posted as received, daily refreshed around 5 a.m. EST, and can be incomplete or subject to change before filing deadlines. Federal Reserve instructions state quarterly submission deadlines (40 days for March/June/September, 45 days for December, with a next-business-day adjustment when needed). Neither source identifies the actual date Morgan Stanley's historic record first appeared in NIC.
- Therefore `proposed_cutoff_date` and `prior_y9c_available_at_proposed_cutoff` remain blank/`UNKNOWN` throughout the calendar. Nominal deadlines are recorded as references only, never used to impute availability.

Sources: [FFIEC/NIC Financial Data Download](https://www.ffiec.gov/npw/FinancialReport/FinancialDataDownload), [FFIEC/NIC data help](https://www.ffiec.gov/npw/Help/FinancialReports), [Federal Reserve FR Y-9C General Instructions](https://www.federalreserve.gov/apps/reportingforms/Download/DownloadAttachment?guid=4a1c6ae2-9eea-4a6b-8263-78a741cf7f4f).

## Fee-vintage audit

- For 2023 Q4, the input fee-assets extract points the 2023-Q4 flow and segment-fee values to the 4Q 2024 release comparison. The contemporary 4Q 2023 release (2024-01-16) was recovered. For the nine metrics listed in `fee_vintage_register.csv`, the contemporary and 4Q 2024 comparative values match exactly at reported precision.
- The register preserves both source dates and URLs; the older source is not overwritten or relabeled as first-public.
- For Q3 2025, the contemporary WM annualized fee rate is 63 bps in the September 2025 Form 10-Q, table 59, filed 2025-11-03. The September 2026 Form 10-Q, filed 2026-11-05, shows 63 bps for the 2025 comparative and 60 bps for Q3 2026. These are in separate source columns in both outputs.
- Full release-original recovery and later-comparative checking across every fee metric and quarter remains incomplete. The source input's `restated_flag` / `restatement_status` fields should stay unknown outside the listed comparisons.

Sources: [4Q 2023 earnings release](https://www.morganstanley.com/about-us-ir/shareholder/4q2023.pdf), [4Q 2024 earnings release](https://www.morganstanley.com/about-us-ir/shareholder/4q2024.pdf), [Q3 2025 Form 10-Q](https://www.sec.gov/Archives/edgar/data/895421/000089542125000539/ms-20250930.htm), [Q3 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/895421/000089542126000293/ms-20260930.htm).

## Q4 data availability

- Q4 2014–Q4 2025: **12** standalone Q4 rows.
- Consolidated SEC investment banking revenue is flagged as annual 10-K less Q1–Q3 10-Q for **12/12** Q4 observations. The values and all four filing source URLs are preserved per observation.
- Other segment / consolidated series use the same annual-minus-quarterly derivation where populated; missing Q4 metrics remain blank rather than imputed.
- The selected 10-K-derived vintage is confirmed no earlier than its 10-K filing date. The earnings 8-K was often public earlier and can contain a direct Q4 value, but that value was not cross-checked line by line for all series. The calendar records both dates and warns against backdating the selected 10-K-derived series.
- 2023 Q4 is partially resolved: the contemporary earnings release confirms nine Q4 metrics and their exact match to the 2024 comparative release. It does not settle every 2023 Q4 source-panel column.

## Arithmetic and output check

`validate_bridge.py` ran successfully:

- 50/50 quarterly Y-9C C888 minus consolidated SEC Investment Banking residuals match the supplied residual at USD million precision.
- No populated metric is missing its source URL in the selected 15-series bridge output.
- 50/50 quarters have SEC 8-K dates; 50/50 have SEC 10-Q/K dates; 50/50 prior-Y-9C issue dates remain unknown.
- 10 of the 11 vintage rows with a later comparative show exact matches; the remaining Q3 2026 value has no later comparative vintage as of 2026-11-27.

No statistical model ran. The checks are deterministic retrieval, source-row mapping and arithmetic only.
