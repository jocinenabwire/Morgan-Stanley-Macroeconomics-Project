# Fee-bridge inputs coverage and QA

## What ran

`extract_fee_bridge.py` queried SEC submissions for Morgan Stanley CIK 895421 and parsed the primary 10-Q/10-K HTML for each of the 51 quarter ends, 2014 Q1–2026 Q3. It used the generic contact-free User-Agent `Quarterly filing research; contact research@example.org`. For Q1–Q3 it extracts quarterly table values. For Q4, where source items are available, it derives the quarter as annual 10-K less Q1–Q3, retaining all four filing URLs and table references. `merge_aum_from_filings.py` checks older AUM roll-forward table layouts. `merge_y9c_residual.py` joins the existing repository Y-9C source file, converts BHCKC888 from YTD USD thousands to standalone quarterly USD millions, and computes the residual after SEC consolidated investment banking. No forecasting/model estimation was run.

`after_2024Q2=TRUE` for 2024 Q3–2026 Q3 (9 rows). Every populated value has a source URL and table/row reference. Each quarter also carries its SEC filing URL, filing date and accession. The original `research_regimes_20261126/fee_assets_data/` files were not modified.

## Coverage by series

| Series | Non-missing / 51 | Coverage / gaps |
|---|---:|---|
| WM asset management revenue | 39 | 2014 Q1–2026 Q3; missing 2015 Q4, 2016 Q1–Q4, 2017 Q1–Q4, 2018 Q4, 2019 Q4, 2020 Q4. Existing extract filled its WM revenue values where the new parser had no row. |
| WM transactional revenue | 30 | 2014 Q1–2015 Q3 and 2021 Q1–2026 Q3; missing 2015 Q4–2020 Q4. |
| WM fee-based client assets | 50 | 2014 Q2–2026 Q3 continuous; 2014 Q1 missing. |
| WM reported annualized fee rate | 40 | 2015 Q2–2025 Q4, with gaps: 2015 Q4, 2016 Q4, 2025 Q3, 2026 Q1–Q3; also pre-2015 Q2. |
| IM asset management and related fees | 23 | 2021 Q1–2026 Q3 continuous; 2014 Q1–2020 Q4 missing in the selected table layouts. |
| IM AUM | 37 | 2017 Q3–2026 Q3 continuous; 2014 Q1–2017 Q2 missing. |
| IS investment banking revenue | 51 | 2014 Q1–2026 Q3 continuous. |
| IS advisory revenue | 51 | 2014 Q1–2026 Q3 continuous. |
| IS equity underwriting revenue | 51 | 2014 Q1–2026 Q3 continuous. |
| IS fixed-income underwriting revenue | 51 | 2014 Q1–2026 Q3 continuous. |
| Consolidated investment banking revenue | 51 | 2014 Q1–2026 Q3 continuous. |
| Consolidated asset management revenue | 51 | 2014 Q1–2026 Q3 continuous. |
| Consolidated commissions and fees | 51 | 2014 Q1–2026 Q3 continuous. |
| FR Y-9C C888 | 51 | 2014 Q1–2026 Q3 continuous. |
| C888 less SEC consolidated investment banking | 51 | 2014 Q1–2026 Q3 continuous. This is an arithmetic residual, not a mapped advisory numerator. |

The three WM/IM measures with weaker historical coverage are left blank when the relevant table row was not found; no interpolation or annual-to-quarter allocation was performed for them. Q4 revenue values in other series are labeled as annual-minus-quarterly derived values and have both the annual and quarterly source URLs recorded.

## Existing extract cross-check

The new dataset was compared with the overlapping original `fee_based_assets_quarterly.csv` values. All compared rows match exactly at source precision:

| Overlapping series | Compared rows | Exact matches | Mismatches |
|---|---:|---:|---:|
| WM asset management revenue | 30 | 30 | 0 |
| IM asset management and related fees | 21 | 21 | 0 |
| Consolidated asset management revenue | 27 | 27 | 0 |
| WM fee-based client assets | 50 | 50 | 0 |
| IM AUM | 12 | 12 | 0 |
| Reported annualized fee rate | 40 | 40 | 0 |

IS investment banking equals advisory plus equity and fixed-income underwriting in all 51 quarters at the reported million-dollar precision. The C888 derivation reproduces 2024 Q2 Y-9C C888 of $6,176 million and C888 less consolidated SEC investment banking of $4,441 million, matching the prior line-mapping check. This validates arithmetic and source alignment for that check, not an advisory fee bridge.

## First-public and restatement audit limits

All series-level `first_public_date` fields are blank. The SEC filing dates are recorded, but they are only confirmed public-by dates; the earlier earnings-release/financial-supplement date was not matched per metric and quarter. This matters: the [2Q 2014 release](https://www.morganstanley.com/about-us-ir/shareholder/2q2014.pdf) says results were updated in the Form 10-Q filed August 5, after the July 17 release. Thus the release original and the later filing value cannot be collapsed into one value. Every populated `*_restatement_status` remains `UNKNOWN`; the release-original and post-release comparative vintage columns are blank pending a systematic audit.

The C888 source is the repository's raw Y-9C data file with an FFIEC/NIC source URL per quarter. Its public release/availability date and later filing revisions were not audited here. SEC data and Y-9C data are different accounting/reporting sources; calculated residuals should be treated as diagnostic pieces, not reconciliations.

## Structural breaks

The known segment/revenue label and scope changes are documented in [`definitions_and_breaks.md`](definitions_and_breaks.md): historical consolidated “asset management, distribution and administration fees” labels; E*TRADE's close on 2020-10-02; Eaton Vance's close on 2021-03-01; and the Investment Management AUM category reclassification disclosed in 2024 Q2. Pre-acquisition rows have not been recast to post-acquisition perimeters. This is a documented material-break pass, not an exhaustive restatement/reclassification audit.

## Open decision

For the origin-available fee bridge, should the next pass prioritize recovering each quarter's original earnings-release/supplement values and release dates (including the 2014 Q2 update), or prioritize a later-filing comparative restatement audit first?
