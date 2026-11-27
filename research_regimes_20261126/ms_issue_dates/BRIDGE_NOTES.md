# Morgan Stanley issue dates and SEC / Y-9C bridge

## What this build does

This is a deterministic source-date and arithmetic audit. No forecast, regression, or other statistical model was fit. It reads the existing fee-assets and fee-bridge panels and adds outputs only in this folder. The source panels were not edited.

The main proposed issue schedule remains the one in the shared rebuild protocol: for target quarter `q`, issue after the first public availability of the prior quarter's FR Y-9C record, at 23:59 America/New_York on that date. The public date is not recoverable for the historic NIC records in this checkout, so `proposed_cutoff_date` and prior-Y-9C eligibility are blank/`UNKNOWN` for all 50 target quarters. Do not substitute a due date, SEC filing date, or current download timestamp for a historical NIC release date.

The calendar also records a nominal regulatory filing deadline reference and a literal origin-quarter-end cutoff. Federal Reserve instructions say the FR Y-9C submission is due 40 calendar days after March/June/September quarter ends and 45 days after December 31; a weekend or holiday deadline moves to the next business day, and earlier filing is encouraged. NIC says financial statements are posted on a flow basis as received, refreshed daily around 5 a.m. EST, and may be incomplete or change before the reporting deadline. Those sources support a filing schedule and a changing-flow process, not a historic first-public timestamp for Morgan Stanley's record. Sources: [current Federal Reserve FR Y-9C general instructions](https://www.federalreserve.gov/apps/reportingforms/Download/DownloadAttachment?guid=4a1c6ae2-9eea-4a6b-8263-78a741cf7f4f), [FFIEC/NIC Financial Data Download](https://www.ffiec.gov/npw/FinancialReport/FinancialDataDownload), [FFIEC/NIC financial data help](https://www.ffiec.gov/npw/Help/FinancialReports).

## SEC dates and what they prove

`source_register.csv` has one row per quarter for each of: (1) an SEC Form 8-K earnings release / supplement exhibit, (2) that quarter's 10-Q or 10-K primary filing, and (3) the preceding-quarter NIC/Y-9C source. SEC filing dates and accepted timestamps come from the SEC submissions records, with direct SEC exhibit or primary-document URLs. These are confirmed SEC-public-by timestamps. Issuer IR pages can distribute an exhibit before SEC acceptance, so the timestamps are not always the earliest possible public release. The date granularity is sufficient for a day-level calendar; intraday release timestamps from issuer IR archives were not consistently preserved.

The 8-K register resolves 50/50 release exhibits. The 2019 Q2 exception is SEC accession `0001157523-19-001537`: its items are not the usual Item 2.02 label, but the SEC filing says Exhibit 99.1 is the press release and 99.2 is the financial supplement. The source register links both exhibits and gives the accepted time.

For 10-Q/K segment tables, `public_by_date` is the filing date and `sec_acceptance_timestamp_utc` is the acceptance time. Quarterly values in `fee_banking_bridge_quarterly.csv` retain their source URL and row/table reference from the original input; the exact SEC filing or earnings supplement used for each value is recorded per series. A filing date is not automatically a metric's first public date because the earnings release may have published the value earlier.

## Y-9C timing and prior-record eligibility

The fee bridge's Y-9C `BHCKC888` observations can be retrieved from the FFIEC/NIC quarter file and the entity is keyed to RSSD 2162966. The NIC page explicitly says the downloaded quarter file can be incomplete or subject to change before filing deadlines and refreshes on a daily flow basis. The currently retrievable ZIP/CSV is a current database view, not a dated first-published snapshot. No archived dated NIC response or download timestamp was found for any of the 50 quarters here. Accordingly:

- Historical first-public dates: **0/50 verified**.
- Prior Y-9C eligibility at the proposed first-public cutoff: **unknown for all 50 origins** until an archived NIC snapshot or a dated capture is recovered.
- At a literal origin quarter-end, the prior-quarter Y-9C is not yet due under the normal filing schedule. NIC may show an early filing before its deadline, but the date cannot be assumed without a capture; the calendar labels this `UNKNOWN`.
- The nominal due date in the calendar is a regulatory deadline reference only. It is not used as an availability date.

For future/prospective scoring, archive the NIC response daily and retain capture time, exact URL, RSSD/report-date identity, response hash, and whether the row is present. Define a conservative first-observed cutoff from the first dated capture containing the Morgan Stanley record; retain the previous capture showing it absent so the publication interval is documented. Historical score eligibility should remain missing where that evidence does not exist.

## Fee data vintages and definitions

The source panels deliberately distinguish WM and IM segment rows, client-asset balances, reported flow measures, consolidated SEC categories, and the regulatory C888 line. Their units are USD million, USD billion, or basis points as stated in each row; all monetary values remain USD. `fee_banking_bridge_quarterly.csv` contains 50 quarters from 2014 Q2 through 2026 Q3, retains the value-level source fields, and adds explicit provenance for the Q3 2025 / Q3 2026 WM fee-rate values.

The WM asset-management revenue row is a Wealth Management segment revenue figure from the segment table. It is not the reported advisory fee rate. The annualized advisory rate is based on asset-management revenues related to advisory services associated with fee-based assets, disclosed in a separate Wealth Management average-fee-rate table. For Q3 2025 the contemporary 10-Q reports 63 bps in table 59, filed November 3, 2025. The Q3 2026 10-Q, filed November 5, 2026, reports 60 bps for Q3 2026 and 63 bps in its Q3 2025 comparative column. The comparison is now dated and the 2025Q3 contemporary vintage was found before using the later comparative. Both source dates and values appear separately in `fee_vintage_register.csv` and `fee_banking_bridge_quarterly.csv`. Sources: [2025 Q3 10-Q](https://www.sec.gov/Archives/edgar/data/895421/000089542125000539/ms-20250930.htm), [2026 Q3 10-Q](https://www.sec.gov/Archives/edgar/data/895421/000089542126000293/ms-20260930.htm).

The 2023 Q4 fee-assets extract points several values to the 4Q 2024 release's 4Q 2023 comparative column. The contemporary 4Q 2023 release was recovered and compared in `fee_vintage_register.csv`. It reports 2023 Q4 WM asset-management revenue of USD 3,556 million, IM asset-management and related fees of USD 1,403 million, fee-based client assets of USD 1,983 billion, fee-based asset flows of USD 41.6 billion, WM net new assets of USD 47.5 billion, IS investment banking of USD 1,318 million, advisory of USD 702 million, equity underwriting of USD 225 million, and fixed-income underwriting of USD 391 million. The 4Q 2024 comparative repeats each at reported precision. Thus those nine examples are an exact match, but the later-comparative reference in the source extract must still be kept separate from the 2024-01-16 first-public source. Sources: [4Q 2023 release](https://www.morganstanley.com/about-us-ir/shareholder/4q2023.pdf), [4Q 2024 release](https://www.morganstanley.com/about-us-ir/shareholder/4q2024.pdf).

This is a bounded vintage check, not an exhaustive restatement audit. Release-original snapshots were recovered for the listed Q4 2023 metrics and for the two rate observations. `restatement_status` in the underlying source panels remains `UNKNOWN` for other series unless the local source explicitly says otherwise. Do not treat this output as a complete real-time release-vintage panel.

## Q4 annual-minus-quarterly timing

There are 12 Q4 observations from 2014 Q4 through 2025 Q4. For each, the source panel flags consolidated investment banking as a derived standalone quarter: fiscal-year value from the 10-K less Q1, Q2 and Q3 quarterly 10-Q values. The stored source URLs point to the relevant annual 10-K and three quarterly 10-Qs. The same method applies to several segment and consolidated lines; blanks remain blank where the source extraction did not populate a metric.

This arithmetic is available only when the annual filing is public if one uses the selected 10-K-minus-Q1–Q3 vintage. The 10-K filing date and that year's earnings-release date are both recorded in the calendar for the next Q1 origin. The earnings exhibit may itself already report quarter-only values, but the release values were not compared line by line for every Q4 series. Therefore the selected 10-K-derived value should not be backdated to the earlier earnings-release date. Q4 2023 is a documented exception for the nine selected metrics above, where the contemporary earnings release itself was recovered.

## Residual definition

For each quarter, the diagnostic residual is:

`FR Y-9C BHCKC888 (standalone-quarter USD millions) − consolidated SEC Investment Banking revenue (USD millions)`

It is an arithmetic difference across two reporting systems, not a mapped Wealth Management advisory numerator or a fee-revenue reconciliation. The Y-9C income-statement amount is year-to-date in the raw filing record and is differenced within each calendar year to obtain a standalone quarter; the stored conversion and raw YTD reference are in the source panel's table-reference field. `validate_bridge.py` checked all 50 populated residual rows and found no arithmetic mismatches; every populated metric has a source URL. The residual should remain diagnostic only.

## One decision question

Should the next historical timing pass prioritize obtaining archived NIC snapshots / historical capture logs so that the prior-Y-9C issue schedule can be scored, or prioritize extracting release-original fee and segment values for every quarter before any fee-based historical model run?
