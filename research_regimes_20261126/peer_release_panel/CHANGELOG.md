# CHANGELOG — peer release panel (P0.1)

Taken over from the interrupted GPT-6 Luna run (its outputs were the first pass: a 2024Q4 test and a v1 script). Nothing outside `research_regimes_20261126/peer_release_panel/` was modified.

## Inherited (first pass, interrupted)

- `scripts/build_panel.py` (v1): SEC submissions, Item 2.02 screen, table extraction. Kept as `scripts/build_panel_v1_interrupted_run.py` for provenance.
- v1 output had 0/255 slots located and 0/1020 values. A 2024Q4-only test run then produced 5 located slots.
- Verified defects in v1 that were fixed:
  - `issuer_public_timestamp` picked up `11:59 p.m. ET` (a period-end phrase) for BAC 2024Q4. Fixed: only explicit release-time sentences count.
  - `find_candidate` used a loose quarter check, and the quarter labels did not survive the header variants used by the banks.
  - The first matching table in document order was taken, which selected segment tables (MS Wealth "Net interest" 1,885 instead of the consolidated 2,552; GS full-year opex 33,767 instead of 4Q 8,261).
  - Full-year and quarter columns were not distinguished.
  - Percent cells split across table cells (e.g. `(6` + `%)`) were read as negative numbers.
- The v1 `coverage_report.md` and `availability_matrix.csv` were stale and have been regenerated.

## Changed in this session

1. **`scripts/build_panel_v2.py` (new, replaces v1 as the producer).**
   - Slot selection: first 8-K or 8-K/A filed in (quarter end, quarter end + 90 days] whose primary document contains Item 2.02, whose filing index lists EX-99.1 or EX-99.2, and whose exhibit header names the quarter (including `FIRST-QUARTER 2014`, `3Q24`, `Q1-17`, `4Q’24`).
   - Values: exact normalized labels (no substring matching). Each candidate row keeps exhibit, table, row, all numeric values and its period-kind; each table is classified from its header as quarter, mixed, annual, or a multi-quarter trend. Trend tables use the fifth value only when the first and last bare quarter tokens equal the target quarter (Citi supplement, oldest-first); other trend tables are excluded as unverified.
   - Segment-titled tables are excluded for NII, NIR and NIE. IB may use a segment business-line row, which is flagged.
   - Eligibility: `eligible_before_ms_eve` = 1 when the peer's accepted NY timestamp is on or before 23:59 NY on the calendar day before the MS accepted NY date (the fixed rule in the brief).
   - Clock fields: `accepted_timestamp_utc` is the submissions-API value (its Z suffix is UTC; checked against the full-submission header, which is US Eastern). `issuer_public_timestamp` is blank unless an explicit release-time sentence exists.
2. **`scripts/postprocess_panel.py` (new).** Plausibility flags (negative size line; outside 0.4–2.5× the bank-series median), `value_status` (`candidate_unverified`, `candidate_outlier_excluded_pending_review`, `spot_checked_match`, `missing`), and the spot-check notes.
3. **`scripts/write_coverage_report_v2.py` (new).** Regenerates `coverage_report.md` and `availability_matrix.csv` from the outputs. `scripts/write_coverage_report.py` (v1) is superseded.
4. **Outputs regenerated:** `release_register.csv` (255 slots), `peer_release_panel.csv` (1020 rows), `availability_matrix.csv`, `coverage_report.md`. `data_dictionary.md` is partly out of date: the column set changed in v2 (see the panel header); treat the v2 CSV headers as authoritative.

## Decisions and reasons

- **User-Agent.** SEC returned HTTP 403 ("Undeclared Automated Tool") for a generic research string without a contact. The contact placeholder from the interrupted run (`research@example.org`, a reserved example domain, not a personal address) is kept. No personal email is used anywhere.
- **Timezone.** The submissions-API acceptance time is UTC (Z); the full-submission header is US Eastern. Verified on 9 filings (see below); no offset adjustment is applied to stored values.
- **Calendar quarters** are assumed for all five banks. No fiscal-calendar deviation was found.
- **Citi IB** = Banking segment "Investment Banking fees" (segment scope). Not comparable with consolidated IB lines; flagged.
- **GS IB** = supplement "Investment banking fees" (2,054 in 4Q24), not the consolidated "Investment banking" line (2,056) in the same release. Both are kept in `conflicting_matches`.
- **BAC values not extracted.** BAC's exhibits are text runs without HTML tables (verified: 0 `<table>` tags in 99.1 and 99.2 for 2024Q4). Left missing; a text parser is a follow-up.

## Verification performed

- **Timestamps (9 filings, all MATCH):** MS 2024Q4 `0000895421-25-000079`; GS 2019Q2 `0001193125-19-194371`; JPM 2014Q1 `0000019617-14-000328`; JPM 2021Q3 `0000019617-21-000446`; C 2024Q4 `0001104659-25-003638`; BAC 2015Q3 `0000070858-15-000098`; MS 2016Q2 `0001157523-16-006117`; GS 2025Q1 `0001193125-25-079625`; C 2020Q2 `0001104659-20-083277`. Each exhibit also contains the quarter phrase.
- **Values (9 cells marked `spot_checked_match`):** read against the cited exhibit row and column:
  - MS 2024Q4 NII 2,552 (= 13,491 − 10,939 in the same table) and IB 1,791.
  - GS 2024Q4 NII 2,345.
  - JPM 2024Q4 NIR 19,418.
  - C 2024Q4 NII 13,733 and NIE 13,186. NII + NIR (5,848) = total revenue 19,581 in the earnings release.
  - GS 2019Q2 NIE 6,120; MS 2016Q2 NIR 7,996; JPM 2014Q1 NII 10,667.
  - Note: this is 9 cells across about 8 filings, fewer than the 10 filings requested. The rest of the value layer is unverified.
- **2024Q4 date pattern:** accepted NY dates MS 2025-01-16, GS 01-15, JPM 01-15, BAC 01-16, C 01-15, matching the audit pattern.

## Known problems not fixed

- 805 candidate values are unverified. Some are visibly wrong in later years (e.g. Citi 2026 NIR/NIE, GS NII 2025–26 at 3–4k, MS NII 2014 values near 300). Only the 9 spot-checked cells are usable.
- 19 values were excluded as outliers and are kept in the file for review.
- BAC has 0 usable IB values and 6–7 usable NII/NIR/NIE values.
- Citi 2021Q1 has no located exhibits (index page did not parse).
- `issuer_public_timestamp` is blank for all rows; issuer IR pages were not checked.

## Concurrent changes in this folder (not made by this session)

While this session was running, other files appeared here and `scripts/build_panel.py` (the v1 script) was edited. They were not created or run by this session and were left untouched:

- `ir_time_crosschecks.csv`: issuer IR publication metadata. Only BAC 2024Q4 has an observed page time (06:45 ET, newsroom page); the other 2024Q4 rows are date-only or scheduled-approximate and are not treated as observed times.
- `scripts/apply_ir_crosschecks.py`: rewrites `release_register.csv` and `peer_release_panel.csv`, blanking `issuer_public_*` fields and filling them from the cross-check table. Not run by this session. If it is run later, it will overwrite the register and panel in place and should be re-checked against this CHANGELOG.
- `.bac_refresh/`: a v1-format BAC rerun (51 register rows, 204 panel rows). It extracted 0 BAC values (195 `pdf_or_no_unambiguous_table_row`, 9 multiple-candidate rows), so it adds no values to the panel.

Ownership of the register and panel should be confirmed before any further run of either pipeline.
