#!/usr/bin/env python3
"""Summarize the generated release panel and its unresolved coverage."""
import csv
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def main():
    panel, releases, matrix = read("peer_release_panel.csv"), read("release_register.csv"), read("availability_matrix.csv")
    banks = ["MS", "GS", "JPM", "BAC", "C"]
    series = ["net_interest_revenue", "noninterest_revenue", "noninterest_expense", "investment_banking_fees"]
    quarters = sorted({r["fiscal_quarter"] for r in matrix})
    filing_by = {(r["bank"], r["fiscal_quarter"]): r for r in releases}
    value_by = {(r["bank"], r["fiscal_quarter"], r["series"]): r for r in matrix}
    nfiling = sum(r.get("filing_status") == "located" for r in releases)
    nvalues = sum(r.get("has_value") == "1" for r in matrix)
    ntimestamps = sum(bool(r.get("issuer_public_timestamp")) for r in releases)
    q4 = {r["bank"]: r for r in releases if r["fiscal_quarter"] == "2024Q4"}
    lines = [
        "# Coverage report — peer release panel",
        "",
        "## Coverage summary",
        "",
        f"- Requested grid: {len(banks)} banks × {len(quarters)} quarters × {len(series)} series ({len(matrix)} cells).",
        f"- SEC filing/exhibit candidates located: {nfiling}/{len(releases)} bank-quarter slots.",
        f"- Unique candidate numeric cells surfaced by the conservative table matcher: {nvalues}/{len(matrix)}. These are **not certified harmonized values**; unit and source-column review remains required.",
        f"- Observed issuer-public timestamps verified from issuer IR pages: {ntimestamps}/{len(releases)}. Other release clocks remain missing; scheduled times are kept in a separate field.",
        "- SEC acceptance timestamps preserve the submissions API Z-suffixed UTC values. SEC FAQ notes that EDGAR does not expose a timestamp for when filing content first became available on sec.gov; acceptance time is therefore not substituted for issuer-public time.",
        "",
        "## Coverage by bank and series",
        "",
        "Counts below show candidate numeric rows / quarters in the requested grid. Each candidate needs manual inspection of its target-period column, unit, and reporting basis before use.",
        "",
        "| Bank | Series | Candidate values / quarters | Filing located / quarters | Main unresolved status |",
        "|---|---|---:|---:|---|",
    ]
    for bank in banks:
        for s in series:
            rows=[value_by.get((bank,q,s),{}) for q in quarters]
            nval=sum(r.get("has_value")=="1" for r in rows)
            nf=sum(r.get("has_filing")=="1" for r in rows)
            reasons=Counter(r.get("reason", "not in matrix") for r in rows if r.get("has_value")!="1")
            why = "; ".join(f"{k}: {v}" for k,v in reasons.most_common(2)) or "candidate rows require review"
            lines.append(f"| {bank} | {s} | {nval}/{len(quarters)} | {nf}/{len(quarters)} | {why} |")
    lines += ["", "## Gaps by bank-quarter", "", "Quarter slots with no qualifying Item 2.02 8-K and 99.1/99.2 exhibit found by the screen:", ""]
    missing = [(b,q) for b in banks for q in quarters if filing_by.get((b,q),{}).get("filing_status") != "located"]
    if not missing:
        lines.append("None under the automated filing screen. This does not validate every row's first-publication status or completeness of the source document set.")
    else:
        groups=defaultdict(list)
        for b,q in missing: groups[b].append(q)
        for b in banks:
            if groups[b]: lines.append(f"- **{b}:** {', '.join(groups[b])} — no qualifying filing/exhibit found in the automated screen; needs manual SEC/IR search.")
    lines += ["", "## 2024Q4 date-pattern check", "", "The audit context reports issuer release dates of Jan 15, 2025 for GS, JPM and Citi, and Jan 16 for MS and BAC. The SEC filing date detected here is checked against that pattern; issuer release clocks remain separate.", "", "| Bank | Expected audit release date | SEC filing date found | Accession | Pattern status |", "|---|---|---|---|---|"]
    expected={"GS":"2025-01-15","JPM":"2025-01-15","C":"2025-01-15","MS":"2025-01-16","BAC":"2025-01-16"}
    for b in banks:
        r=q4.get(b,{})
        dt=r.get("filing_date", "")
        status="matches" if dt==expected[b] else "not confirmed / mismatch"
        lines.append(f"| {b} | {expected[b]} | {dt or 'missing'} | {r.get('accession','')} | {status} |")
    lines += ["", "## Harmonization issues and limits", "",
        "- Banks use different reported, managed, segment, and consolidated scopes. The source row label is retained; labels are not assumed equivalent.",
        "- Some banks disclose net interest income and total net revenues rather than a separate noninterest-revenue line. No residual is computed in this panel.",
        "- Investment-banking line items can differ in advisory, underwriting and financing scope. Comparable business-supplement definitions require manual source-table review.",
        "- The script selects Exhibits 99.1 and 99.2 when found and surfaces a candidate amount only for a single matching table row. It does not certify that the amount is from the intended consolidated/segment scope or current-quarter column.",
        "- Public release times are not accepted timestamps. Missing release clocks stay missing pending issuer IR page verification; the SEC filing API does not expose a page-publication timestamp.",
        "- Fiscal quarter labels currently assume calendar quarters. Any issuer-specific fiscal calendar deviation must be identified before modeling.",
        "",
        "## Exact record-level sources",
        "",
        "Each located row in `peer_release_panel.csv` and `release_register.csv` contains the exact SEC primary filing URL and selected exhibit URL. The submissions endpoint is recorded per issuer. Official references: [SEC EDGAR API documentation](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), [SEC timestamp FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions).",
        ""]
    (ROOT/"coverage_report.md").write_text("\n".join(lines),encoding="utf-8")

if __name__ == "__main__": main()
