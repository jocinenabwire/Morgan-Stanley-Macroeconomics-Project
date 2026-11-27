# Step 6 bridge check: IS IB / WM fee → C888 or another Y-9C NIR line

**Verdict: `unbridged`** for IS investment-banking revenue and for WM fee revenue (asset-management, transactional or fee-based assets). The arithmetic residual does not establish a mapping.

## Evidence
- Y-9C C888 is "investment banking plus investment advisory/management services" (`fee_bridge_data/definitions_and_breaks.md`). The SEC lines that could carry a revision (IS IB, SEC consolidated IB and asset management) are different perimeters, and no source document in the repo maps C888 line items to SEC segment or consolidated lines.
- IS IB is only part of C888: its share ranges from 18% to 43% (`bridge_residuals.csv`). The rest is advisory/management fees and deal-fee detail that the SEC segment lines do not isolate.
- The residual C888 − SEC consolidated IB, divided by SEC consolidated asset management, has median 0.780 over 42 quarters (range 0.639–0.826). SPEC_V2's "approximately 80–82%" describes the 2021 Q1+ subperiod, not the full window.
- That ratio shifts with documented perimeter changes (median ~0.71 before 2020 Q4 vs ~0.81 from 2021 Q1), so the residual has a level break at E*TRADE and Eaton Vance, not a stable pass-through.
- The residual also mixes deal fees, IM fees and advisory with no line-level Y-9C breakdown, so it cannot isolate a WM advisory numerator (definitions note).
- The C888 values in the fee file match the lines extract exactly for all 42 quarters (max |diff| 0.0000 bn), so the Y-9C source side is consistent; the bridge problem is the mapping, not the data copy.

## Consequence
- H-IB and H-FEE may report SEC sublines (`subline-only`). They may not add a bridged revision to NIR without a documented mapping. SPEC_V2 (Sol 4) keeps the fee line deferred for the same reason.
- Reopening needs an origin-available advisory numerator mapped into C888 and a separate residual for the remaining deal/IM revenue, with predeclared E*TRADE and Eaton Vance treatment.
