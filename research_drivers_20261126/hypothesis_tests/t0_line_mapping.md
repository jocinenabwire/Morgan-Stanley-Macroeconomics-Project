# T0: does Y-9C `nir_investment_banking` (C888) contain asset-management fees?

**Conclusion: confirmed.** C888 is not investment banking alone. It includes investment advisory and management fees, which are most of the Y-9C line. The asset-management part is about 80% of the line in every quarter checked. C888 is therefore not an issuance-and-M&A series.

## 1. Official definition (FR Y-9C Schedule HI, item 5)

The instruction text was extracted from `FR_Y-9C20090331_i.pdf` (fetched from federalreserve.gov, HTTP 200; the instruction edition in that file is labelled **"Schedule HI June 2008"**, so it is the nearest official text available here; the 2024 instruction URLs returned 404).

- **Line Item 5(d)(2), "Investment banking, advisory, and underwriting fees and commissions":** "Report fees and commissions from underwriting (or participating in the underwriting of) securities, private placements of securities, **investment advisory and management services**, merger and acquisition services, and other related consulting fees."
- **Line Item 5(d)(1), "Fees and commissions from securities brokerage":** securities brokerage, "from the sale and servicing of mutual funds", agency purchases and sales of securities, securities lending.
- **Line Item 5(a), "Income from fiduciary activities":** trust-department income. This is the line that would hold trust and fiduciary income. In the Y-9C data it is 0 in every quarter checked (`nir_fiduciary`), so asset-management fees for MS are not in 5(a).

The mnemonics follow the repository's mapping: C888 = 5(d)(2), C886 = 5(d)(1).

## 2. Data check against SEC consolidated income statement lines (USD bn)

SEC figures are the consolidated non-interest revenue lines. The 1Q22 and 1Q23 values come from the Form 10-Q for the quarter ended 31 March 2023 (local extract, consolidated income statement). The 2Q24 values are the brief's figures, not re-fetched.

| Quarter | Y-9C C888 | SEC investment banking | SEC asset management | (C888 - SEC IB) / SEC AM | Y-9C C886 + C888 | SEC IB + AM + commissions | Gap | Y-9C A220 (trading) | SEC trading |
|---|---|---|---|---|---|---|---|---|---|
| 1Q22 | 5.910 | 1.758 | 5.119 | **81%** | 8.129 | 8.293 | -0.164 | 3.574 | 3.983 |
| 1Q23 | 5.113 | 1.330 | 4.728 | **80%** | 7.150 | 7.297 | -0.147 | 4.058 | 4.477 |
| 2Q24 | 6.176 | 1.735 | 5.424 | **82%** | 8.163 | 8.342 | -0.179 | 2.770 | 4.131 |

Reading:
1. **C888 - SEC IB is about 80% of SEC asset-management revenue in all three quarters.** That stable ratio is what the instruction text predicts, since asset-management advisory fees are reported in 5(d)(2).
2. **C888 + C886 matches SEC investment banking + asset management + commissions to about 2%** (gap -0.15 to -0.18bn, i.e. 2.0–2.1% of the total, in each quarter). The residual is stable, so the mapping is not an accident of one quarter.
3. **A220 does not map to SEC trading.** The gap is -0.41bn, -0.42bn and -1.36bn. The 2Q24 gap widens sharply. Likely reasons: the Y-9C trading line excludes net interest on trading positions (which the SEC table counts), and SEC "trading" is a broader segment view. This is not resolved here and should not be used as a proxy for trading NIR.

## 3. Implications for the NIR drivers

- **C888 is mostly an asset-linked fee.** About 80% is advisory and management fees, plausibly driven by fee-bearing client assets and the equity index, with flows and fee rates as second-order channels. The remaining ~20% is underwriting, private placement and M&A advisory (SEC IB of 1.3–1.8bn per quarter), which is driven by issuance and M&A volumes.
- The earlier reading of C888 as "investment banking / deal activity" (in `NIR_drivers.md` section 2 and `followup/revenue_line_composition.csv`) is too narrow. It applies to the minority component. For forecasting, the equity index and client assets should be the main C888 driver. This supports the NASDAQ term in models E to G and in H6.
- C886 (brokerage and mutual-fund sales) combines with C888 in the SEC mapping. Its volume driver is separate from the 5(d)(2) asset-fee component.

## 4. Limitations

- **Definition edition.** The instruction text is the June 2008 edition of Schedule HI. Item definitions may have changed by 2024. The 2024 instruction files were unavailable (HTTP 404).
- **SEC access.** `sec.gov` returned HTTP 403 to curl. The 2Q24 line values rely on the figures quoted in the brief and `NII_drivers.md`. The 1Q22 and 1Q23 values come from the local 10-Q extract. No other SEC page was retrieved.
- **Accounting scope.** SEC asset-management revenue is a segment measure. It can include items outside the Y-9C consolidated lines. The 80% share is a consistency check, not an exact mapping.
- **Sample.** Three quarters. The two-quarter requirement is met with 1Q22 and 1Q23 from the local 10-Q extract, plus 2Q24.

Values table: `t0_line_mapping_values.csv`. Script: `t0_line_mapping.py`.
