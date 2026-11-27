# D02 training snapshot coverage

Built UTC: 2026-11-27T02:52:09+00:00. Cutoff: 2024 Q2. No models fitted or scored.

| Series | Rows/quarters | Coverage | Clock/vintage status |
|---|---:|---|---|
| Cboe shares/session | 62 | 2009Q1–2024Q2 | Cboe official historical archive; row-level public-by and revision vintage unknown |
| VIX mean | 66 | 2008Q1–2024Q2 | FRED observation history; local download vintage and release lag unknown |
| NASDAQ log change | 65 | 2008Q2–2024Q2 | local daily close history; public-by unproved |
| DGS3MO mean | 66 | 2008Q1–2024Q2 | local FRED daily source; exact daily release lag not verified |
| Treasury 3m cross-check | 66 | 2008Q1–2024Q2 | driver DB quarterly series |
| MS balance | 62 | 2009Q1–2024Q2 | period matched; Y-9C public-by unknown |
| fee source-quarter records | 62 | 2009Q1–2024Q2 | 62 filing-indexed source rows; per-series nonmissing coverage follows |
| Fee-based client assets | 33 | 2014Q2–2024Q2 | value-level URL must match original period SEC filing; later Q4 comparative values excluded |
| Comparable fee-based asset flows | 25 | 2014Q1–2024Q2 | value-level URL must match original period SEC filing; later Q4 comparative values excluded |
| WM asset-management revenue | 16 | 2019Q2–2024Q2 | value-level URL must match original period SEC filing; later Q4 comparative values excluded |

IPO proceeds (0 quarters), SIFMA gross corporate bond issuance (0 quarters), and completed M&A (0 quarters) were not populated. These gaps affect H-IB's SEC IPO/corporate issuance/M&A explanatory checks; peer IB fees remain D01's task. No quarterly completion data for M&A were found.

## Quality / timing limitations

- The FRED HTTP/1.1 availability check succeeded (HTTP 200), but this build relies on the existing local DGS3MO/VIX/NASDAQ files and does not claim a historical FRED vintage.
- Daily observation dates do not prove public-by dates. Cboe, VIX, NASDAQ and Treasury-derived market features therefore remain association-only until their publication clocks are evidenced.
- Y-9C first-public flags are unknown in the existing training calendar. Balance inputs are period matched, not certified strict-EVE/P public.
- The three balance measures cross-check to the local driver DB with maximum absolute difference below 1e-12 USD bn; total assets also match the D00 Y-9C line extract at the same tolerance. Interest-bearing deposits/assets is a balance exposure proxy.
- The Cboe file schema has venue/TRF rows but no explicit market-wide daily total row in the downloaded annual files. The retained daily sums have no independent source-total comparison, so this validation gate remains open. `cboe_daily_reconciliation.csv` records duplicate participant keys; `cboe_no_volume_dates.csv` lists dates without rows, distinguishing weekends from weekdays whose holiday/closure status is unverified.
- Cboe duplicate participant rows counted: 0; weekday dates with no volume row: 144; weekends without rows: 1618.
- Cross-checked 2023 Q4 fee-based client assets against the original SEC 2023 Form 10-K (filed 2024-02-22, accession 0000895421-24-000300, table 95): USD 1,983bn. The local Q4 2023 flows and WM asset-management revenue point to the 4Q 2024 comparative column, so those values are left blank in this training snapshot.
- Inventory-only product-mix/sweep disclosures were not found in the sources examined; interest-bearing deposits/assets is an exposure proxy.

## Firewall incident disclosure

An initial diagnostic script used DictReader and compared quarter strings only after parsing complete rows. It therefore materialized post-cutoff 2024 Q3/Q4 rows from the existing fee, balance, and Y-9C source files; one 2024 Q4 fee row was printed in the diagnostic output. Separately, while checking the SEC workbook structure, the first six rows of its non-training visual sheets were printed, including current 2025 entries; none of these later values were saved or used in snapshots. No model was fit, no score was computed, and no later value was written to this output folder or used in the generated snapshots. The final extractor uses raw-line leading-quarter gating before parsing the payload. The coordinator should record both data-agent firewall incidents before any historical test release is authorized.
