# Peer release panel — data dictionary

## Scope and source method

Quarterly slots are 2014Q1–2026Q3 for MS, GS, JPM, BAC and Citi. The acquisition script reads the SEC submissions API and filing archives, screens post-quarter Form 8-K filings for an Item 2.02 reference and their Exhibits 99.1/99.2, then links both selected earnings-release exhibits. SEC sources: [EDGAR API guide](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), [SEC timestamp FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions) and [SEC filing archive](https://www.sec.gov/Archives/). SEC acceptance timestamps are separate from issuer-public times.

## Files

- peer_release_panel.csv: long-format bank × fiscal quarter × series panel with filing and row provenance.
- release_register.csv: one row per bank-quarter filing slot, including slots where no filing was found.
- availability_matrix.csv: coverage status by bank, quarter and series.
- ir_time_crosschecks.csv: manually verified official IR release-date and release-time checks; scheduled times are kept distinct from observed times.
- coverage_report.md: observed counts, gaps and limitations.
- scripts/build_panel.py: SEC acquisition and conservative table-row extraction.
- scripts/apply_ir_crosschecks.py: apply manually verified issuer IR time evidence.
- scripts/write_coverage_report.py: summarize coverage.

## peer_release_panel.csv fields

| Field | Definition |
|---|---|
| bank | Issuer ticker: MS, GS, JPM, BAC or C. |
| cik | SEC Central Index Key, zero-padded to 10 digits. |
| fiscal_quarter | Issuer fiscal quarter label, YYYYQn; standard calendar quarter is assumed in this first pass. |
| series | Requested line: net interest revenue, noninterest revenue, noninterest expense, or investment banking fees. |
| accepted_timestamp | SEC submissions API acceptanceDateTime string, including the Z suffix. |
| acceptance_timezone | UTC, as represented by the Z suffix in the SEC submissions API. |
| issuer_public_timestamp | Observed issuer IR publication time when the official page shows a timestamp. Blank means no actual publication time was verified. |
| issuer_public_timezone | Official IR timezone when available; blank when absent. |
| issuer_public_date | Date confirmed by the issuer IR result page, even when the exact time is unavailable. |
| ir_release_url | Official issuer IR release page used for cross-check. |
| issuer_public_time_status | Whether an actual timestamp was observed, only a date was confirmed, only an approximate scheduled time was found, or no cross-check was completed. |
| scheduled_release_timestamp, scheduled_timezone, scheduled_time_evidence_url | Approximate announced schedule, kept separate from the observed publication timestamp. |
| accession | SEC accession number. |
| exhibit | Source exhibit filename for the row. Release-register entries list both 99.1/99.2 separated by semicolons. |
| table_number, row_number | 1-based position in the linked HTML exhibit as parsed by the script. Blank for PDF or unresolved rows. |
| reported_value | Candidate value parsed from a uniquely matching row only. Blank when missing, ambiguous or unavailable as HTML. Requires manual unit, column and scope review before analytical use. |
| unit | Unit status. The automated pass does not certify units across banks; inspect the source table. |
| reported_definition | First cell label for the candidate row, preserving issuer wording. |
| amendment_flag | 1 if the selected filing form is 8-K/A, else 0. The expected first-publication source is the original 8-K. |
| sec_filing_url | Exact SEC URL for the primary 8-K document. |
| evidence_url | Exact SEC URL for the source exhibit row. |
| timestamp_evidence_url | Official issuer IR URL supporting an observed publication timestamp; blank when no actual time is verified. |
| extraction_status | Automated extraction result; a candidate amount still needs manual source-table review. |
| row_text | Whole source table row, retaining adjacent comparative values for review. |

## Release-register fields

filing_date is the SEC filing date. filing_status distinguishes a located filing from no automated match. primary_document and exhibit_type preserve the underlying filing-document selection. exhibit and evidence_url list the 99.1/99.2 documents separated by semicolons. submissions_url links to the issuer SEC submissions JSON. Other fields have the same definitions as above.

## Series definitions and harmonization cautions

- net_interest_revenue: row label matching net interest income/revenue. Banks may report interest expense netting, taxable-equivalent measures, or managed values differently; retain the displayed definition.
- noninterest_revenue: row label matching noninterest income/revenue. Some releases report total net revenue only; no residual is backsolved.
- noninterest_expense: row label matching total/noninterest expenses. Compensation, provision, restructuring and managed/segment expense scope may differ.
- investment_banking_fees: business-supplement row matching investment banking fees/revenue/income. Segment/business-supplement line definitions and included advisory/underwriting/financing categories are issuer-specific; do not assume they are identical.

Missing or unresolved values remain empty. The automated matcher is an inventory aid, not a harmonized data certification. Candidate amounts are not approved for model use until table scope, column, units, reported/managed basis and consolidated/segment basis are reviewed.
