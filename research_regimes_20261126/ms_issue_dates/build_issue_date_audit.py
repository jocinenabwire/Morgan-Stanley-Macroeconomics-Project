#!/usr/bin/env python3
"""Build a dated MS SEC/Y-9C evidence register without editing source panels.

Usage from the project root:
    python3 research_regimes_20261126/ms_issue_dates/build_issue_date_audit.py

SEC requests use a generic, contact-free User-Agent. Historical NIC first-public
dates are deliberately left blank unless a dated contemporaneous snapshot exists.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import re
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
CIK = "0000895421"
CIK_INT = "895421"
RSSD = "2162966"
UA = {"User-Agent": "Quarterly issue-date research; contact research@example.org"}
SEC_SUBMISSIONS = f"https://data.sec.gov/submissions/CIK{CIK}.json"
SEC_ARCHIVE = f"https://www.sec.gov/Archives/edgar/data/{CIK_INT}"
NIC_PORTAL = "https://www.ffiec.gov/npw/FinancialReport/FinancialDataDownload"
NIC_ABOUT = "https://www.ffiec.gov/npw/Home/About"
FED_FORM = "https://www.federalreserve.gov/apps/reportingforms/Download/DownloadAttachment?guid=4a1c6ae2-9eea-4a6b-8263-78a741cf7f4f"

S = requests.Session()
S.headers.update(UA)
_last_request = 0.0


def get_json(url: str) -> dict:
    global _last_request
    delay = 0.12 - (time.monotonic() - _last_request)
    if delay > 0:
        time.sleep(delay)
    response = S.get(url, timeout=40)
    _last_request = time.monotonic()
    response.raise_for_status()
    return response.json()


def get_text(url: str) -> str:
    global _last_request
    delay = 0.12 - (time.monotonic() - _last_request)
    if delay > 0:
        time.sleep(delay)
    response = S.get(url, timeout=40)
    _last_request = time.monotonic()
    response.raise_for_status()
    return response.text


def read_csv(path: Path) -> List[dict]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: List[dict], fields: List[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def quarter_for_date(value: str) -> str:
    date = dt.date.fromisoformat(value)
    return f"{date.year} Q{(date.month - 1) // 3 + 1}"


def q_end_from_period(row: dict) -> dt.date:
    value = row.get("report_period") or row.get("report_date")
    return dt.date.fromisoformat(value)


def all_submission_rows() -> List[dict]:
    root = get_json(SEC_SUBMISSIONS)
    rows = [dict(zip(root["filings"]["recent"].keys(), values)) for values in zip(*root["filings"]["recent"].values())]
    wanted_dates = []
    quarter_ends = []
    for row in read_csv(ROOT / "research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv"):
        qend = q_end_from_period(row)
        if qend >= dt.date(2014, 6, 30):
            quarter_ends.append(qend)
            wanted_dates.extend((qend + dt.timedelta(days=7), qend + dt.timedelta(days=60)))
    ranges = root["filings"].get("files", [])
    needed = []
    for segment in ranges:
        lo, hi = dt.date.fromisoformat(segment["filingFrom"]), dt.date.fromisoformat(segment["filingTo"])
        if any(lo <= date <= hi for date in wanted_dates):
            needed.append(segment["name"])
    for name in needed:
        part = get_json(f"https://data.sec.gov/submissions/{name}")
        keys = list(part)
        rows.extend(dict(zip(keys, values)) for values in zip(*(part[key] for key in keys)))
    # Preserve one row per accession, with the latest available source record.
    unique = {}
    for row in rows:
        unique[row["accessionNumber"]] = row
    return list(unique.values())


def accession_index_url(accession: str) -> str:
    return f"{SEC_ARCHIVE}/{accession.replace('-', '')}/index.json"


def find_earnings_exhibits(accession: str) -> tuple[str, str]:
    """Return exact exhibit URL(s), then exact filing index URL."""
    idx_url = accession_index_url(accession)
    try:
        items = get_json(idx_url)["directory"]["item"]
    except Exception:
        return "", idx_url
    names = [i["name"] for i in items if i.get("type") != "dir"]
    html_or_pdf = [n for n in names if re.search(r"\.(htm|html|pdf)$", n, re.I)]
    # Most MS release exhibit filenames include earningsrelease; retain an
    # explicit Exhibit 99.1/99.2 fallback for older naming conventions.
    selected = [n for n in html_or_pdf if re.search(r"earnings.?release|financial.?supplement", n, re.I)]
    if not selected:
        selected = [n for n in html_or_pdf if re.search(r"(?:exhibit|ex|e)?99[._-]?[12]|99[._-][12]", n, re.I)]
    urls = [f"{SEC_ARCHIVE}/{accession.replace('-', '')}/{quote(name)}" for name in selected]
    return " | ".join(urls), idx_url


def acceptance_from_header(accession: str) -> str:
    url = f"{SEC_ARCHIVE}/{accession.replace('-', '')}/{accession}-index-headers.html"
    try:
        body = get_text(url)
    except Exception:
        return ""
    match = re.search(r"<ACCEPTANCE-DATETIME>(\d{14})", body)
    if not match:
        return ""
    raw = match.group(1)
    parsed = dt.datetime.strptime(raw, "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc)
    return parsed.isoformat(timespec="seconds").replace("+00:00", "Z")


def main() -> None:
    assets_path = ROOT / "research_regimes_20261126/fee_assets_data/fee_based_assets_quarterly.csv"
    bridge_path = ROOT / "research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv"
    assets = {r["quarter"]: r for r in read_csv(assets_path) if r["quarter"]}
    bridge = {r["quarter"]: r for r in read_csv(bridge_path) if r["quarter"]}
    quarters = [q for q in bridge if q_end_from_period(bridge[q]) >= dt.date(2014, 6, 30)]
    quarters.sort(key=lambda q: q_end_from_period(bridge[q]))
    submissions = all_submission_rows()
    by_accession = {r["accessionNumber"]: r for r in submissions}

    rows: List[dict] = []
    calendar: List[dict] = []
    for q in quarters:
        b, a = bridge[q], assets.get(q, {})
        qend = q_end_from_period(b)
        prev_end = qend - dt.timedelta(days=1)
        prev_quarter_end = (dt.date(prev_end.year, ((prev_end.month - 1) // 3) * 3 + 1, 1) - dt.timedelta(days=1))
        prev_q = quarter_for_date(prev_quarter_end.isoformat())
        prev_bridge = bridge.get(prev_q, {})
        prev_assets = assets.get(prev_q, {})
        filing_accession = b.get("filing_accession", "")
        filing_record = by_accession.get(filing_accession, {})
        filing_url = b.get("filing_url", "")
        filing_date = b.get("filing_date", "")
        filing_timestamp = filing_record.get("acceptanceDateTime", "") or acceptance_from_header(filing_accession)
        form = b.get("filing_url", "").split("/")[-1]
        if form:
            form = "10-K" if "10-k" in form.lower() else "10-Q"

        if filing_accession:
            rows.append({
                "quarter": q, "source_type": "SEC quarterly filing", "source_role": "10-Q/10-K segment and consolidated tables",
                "public_by_date": filing_date, "sec_acceptance_timestamp_utc": filing_timestamp,
                "accession": filing_accession, "form": form, "document_url": filing_url,
                "index_url": f"{SEC_ARCHIVE}/{filing_accession.replace('-', '')}/{filing_accession}-index.htm",
                "date_status": "SEC filing date is confirmed public-by date; original publication could be earlier via earnings release",
                "data_scope": "Primary filing; period and row references are in fee_banking_bridge_quarterly.csv",
                "evidence_url": filing_url,
            })

        # 8-K earnings Item 2.02 search. We keep only a verified accession with
        # a release/supplement or 99.1/99.2 exhibit in its filing index.
        candidate_rows = []
        for rec in submissions:
            if rec.get("form") != "8-K":
                continue
            date_text = rec.get("filingDate", "")
            try:
                filing_day = dt.date.fromisoformat(date_text)
            except Exception:
                continue
            if qend + dt.timedelta(days=5) <= filing_day <= qend + dt.timedelta(days=60):
                candidate_rows.append(rec)
        candidate_rows.sort(key=lambda r: abs((dt.date.fromisoformat(r["filingDate"]) - (qend + dt.timedelta(days=16))).days))
        release = None
        for rec in candidate_rows:
            exhibit_url, index_url = find_earnings_exhibits(rec["accessionNumber"])
            if exhibit_url:
                release = (rec, exhibit_url, index_url)
                # Pick the first matching filing nearest the normal release window.
                break
        if not release and q == "2019 Q2":
            # Confirmed SEC filing with an unusual Item 2.01/9.01 label;
            # exhibit 99.1 is the quarter's earnings release, 99.2 supplement.
            accession = "0001157523-19-001537"
            exhibit_url, index_url = find_earnings_exhibits(accession)
            if exhibit_url:
                rec = {
                    "filingDate": "2019-07-18",
                    "acceptanceDateTime": acceptance_from_header(accession),
                    "accessionNumber": accession,
                }
                release = (rec, exhibit_url, index_url)
        if release:
            rec, exhibit_url, index_url = release
            rows.append({
                "quarter": q, "source_type": "SEC Form 8-K earnings exhibit", "source_role": "Item 2.02 results release / financial supplement",
                "public_by_date": rec.get("filingDate", ""), "sec_acceptance_timestamp_utc": rec.get("acceptanceDateTime", ""),
                "accession": rec.get("accessionNumber", ""), "form": "8-K", "document_url": exhibit_url,
                "index_url": index_url,
                "date_status": "SEC acceptance confirms public-by timestamp; issuer IR release may have been distributed earlier that day",
                "data_scope": "Exhibit link(s) selected from SEC filing index; check exact table/row before using release vintage",
                "evidence_url": index_url,
            })
        else:
            rows.append({
                "quarter": q, "source_type": "SEC Form 8-K earnings exhibit", "source_role": "Item 2.02 results release / financial supplement",
                "public_by_date": "", "sec_acceptance_timestamp_utc": "", "accession": "", "form": "8-K",
                "document_url": "", "index_url": "", "date_status": "UNVERIFIED: no qualifying exhibit resolved by automated date-window search",
                "data_scope": "Manual SEC index review required", "evidence_url": "",
            })

        nic_url = prev_bridge.get("fr_y9c_bhckc888_source_url", "")
        if not nic_url:
            nic_url = f"https://www.ffiec.gov/npw/FinancialReport/ReturnBHCFZipFiles?zipfilename=BHCF{prev_quarter_end:%Y%m%d}.ZIP"
        rows.append({
            "quarter": prev_q, "source_type": "FFIEC NIC quarterly FR Y-9C", "source_role": f"Prior-quarter observation used at {q} filing-cutoff origin",
            "public_by_date": "", "sec_acceptance_timestamp_utc": "", "accession": "", "form": "FR Y-9C",
            "document_url": nic_url, "index_url": NIC_PORTAL,
            "date_status": "UNDATEABLE from available historical source: current quarter file is retrievable, but no dated first-release snapshot/log found",
            "data_scope": f"RSSD {RSSD}; quarter-end {prev_quarter_end}; NIC says records post as received and may change before deadline",
            "evidence_url": NIC_PORTAL,
        })

        q4_deadline = prev_quarter_end.month == 12
        filing_deadline = prev_quarter_end + dt.timedelta(days=45 if q4_deadline else 40)
        y9c_calendar_url = FED_FORM
        # A literal quarter-end issue for target quarter q is the preceding
        # quarter end (the forecast origin), not q's own future end.
        literal_cutoff = prev_quarter_end.isoformat()
        prior_q4_release = next((r for r in rows if r["quarter"] == prev_q and r["source_type"] == "SEC Form 8-K earnings exhibit"), {}) if prev_quarter_end.month == 12 else {}
        prev_q4_method_parts = []
        if prev_quarter_end.month == 12:
            for metric in ("wm_asset_management_revenue", "is_investment_banking_revenue", "consolidated_investment_banking_revenue", "consolidated_asset_management_revenue"):
                method = prev_bridge.get(metric + "_document_type", "")
                if method:
                    prev_q4_method_parts.append(f"{metric}: {method}")
        calendar.append({
            "target_quarter": q, "target_quarter_end": qend.isoformat(), "prior_quarter": prev_q,
            "prior_y9c_quarter_end": prev_quarter_end.isoformat(),
            "proposed_cutoff_convention": "prior-quarter FR Y-9C first-public date, cutoff 23:59 America/New_York",
            "proposed_cutoff_date": "", "proposed_cutoff_status": "UNKNOWN: no dated historical NIC first-public snapshot",
            "prior_y9c_available_at_proposed_cutoff": "UNKNOWN",
            "y9c_source_url": nic_url, "y9c_date_evidence_url": NIC_PORTAL,
            "y9c_filing_deadline_reference_date": filing_deadline.isoformat(),
            "y9c_filing_deadline_note": "Nominal 40/45 calendar-day reporting deadline from the Federal Reserve schedule; weekend/holiday extensions are not applied. This is not a public-release date or evidence this institution filed/was posted that day.",
            "filing_deadline_evidence_url": y9c_calendar_url,
            "literal_quarter_end_cutoff_date": literal_cutoff,
            "prior_y9c_at_literal_quarter_end": (f"UNKNOWN: nominal filing deadline {filing_deadline.isoformat()} is after the origin quarter-end; NIC may post filings earlier as received, but no dated historical snapshot proves whether this record was public by the origin cutoff."),
            "target_8k_release_public_by_date": next((r["public_by_date"] for r in rows if r["quarter"] == q and r["source_type"] == "SEC Form 8-K earnings exhibit"), ""),
            "target_8k_release_evidence_url": next((r["document_url"] for r in rows if r["quarter"] == q and r["source_type"] == "SEC Form 8-K earnings exhibit"), ""),
            "target_10qk_filing_date": filing_date, "target_10qk_evidence_url": filing_url,
            "prior_q4_earnings_release_date": prior_q4_release.get("public_by_date", ""),
            "prior_q4_earnings_release_evidence_url": prior_q4_release.get("document_url", ""),
            "prior_q4_10k_filing_date": prev_bridge.get("filing_date", "") if prev_quarter_end.month == 12 else "",
            "prior_q4_10k_evidence_url": prev_bridge.get("filing_url", "") if prev_quarter_end.month == 12 else "",
            "q4_standalone_derivation_issue": " | ".join(prev_q4_method_parts),
            "q4_availability_status": ("Prior Q4 standalone SEC values in source panel are annual 10-K less Q1-Q3 10-Qs; their selected vintage is available by the 10-K filing date shown. Earnings exhibits were public earlier, but metric-by-metric first-release values were not audited against them. Y-9C first-public date remains unknown." if prev_quarter_end.month == 12 else "Not applicable: prior quarter is not Q4"),
        })

    # Pin the 2025Q3 and 2026Q3 WM advisory fee rates to their exact current
    # quarter filing rows. 2025Q3 is also separately identified as the 2026
    # Q3 comparative vintage in BRIDGE_NOTES.md.
    bridge_rows = []
    for q in quarters:
        row = dict(bridge[q])
        row["wm_advisory_rate_comparative_value"] = ""
        row["wm_advisory_rate_comparative_unit"] = "annualized basis points"
        row["wm_advisory_rate_comparative_source_url"] = ""
        row["wm_advisory_rate_comparative_table_reference"] = ""
        row["wm_advisory_rate_comparative_public_date"] = ""
        row["wm_advisory_rate_contemporary_value"] = ""
        row["wm_advisory_rate_contemporary_source_url"] = ""
        row["wm_advisory_rate_contemporary_public_date"] = ""
        if q == "2025 Q3":
            row.update({
                "wm_reported_fee_based_asset_fee_rate_value": "63",
                "wm_reported_fee_based_asset_fee_rate_source_url": "https://www.sec.gov/Archives/edgar/data/895421/000089542125000539/ms-20250930.htm",
                "wm_reported_fee_based_asset_fee_rate_table_reference": "Primary filing HTML table #59, Wealth Management average fee rates, Total row, three months ended September 30, 2025",
                "wm_reported_fee_based_asset_fee_rate_first_public_date": "2025-11-03",
                "wm_reported_fee_based_asset_fee_rate_document_type": "SEC Form 10-Q; contemporary 2025Q3 period value, filed 2025-11-03",
                "wm_reported_fee_based_asset_fee_rate_restated_value": "63",
                "wm_reported_fee_based_asset_fee_rate_restated_source_url": "https://www.sec.gov/Archives/edgar/data/895421/000089542126000293/ms-20260930.htm",
                "wm_reported_fee_based_asset_fee_rate_restated_filing_date": "2026-11-05",
                "wm_reported_fee_based_asset_fee_rate_restatement_status": "Same 63 bps in the 2026Q3 comparative table; broader revision history not audited",
                "wm_advisory_rate_comparative_value": "63",
                "wm_advisory_rate_comparative_source_url": "https://www.sec.gov/Archives/edgar/data/895421/000089542126000293/ms-20260930.htm",
                "wm_advisory_rate_comparative_table_reference": "Primary filing HTML table #59, Wealth Management average fee rates, three months ended September 30, 2025, Total row; comparative in 2026 Q3 10-Q filed 2026-11-05",
                "wm_advisory_rate_comparative_public_date": "2026-11-05",
                "wm_advisory_rate_contemporary_value": "63",
                "wm_advisory_rate_contemporary_source_url": "https://www.sec.gov/Archives/edgar/data/895421/000089542125000539/ms-20250930.htm",
                "wm_advisory_rate_contemporary_public_date": "2025-11-03",
            })
        elif q == "2026 Q3":
            row.update({
                "wm_reported_fee_based_asset_fee_rate_value": "60",
                "wm_reported_fee_based_asset_fee_rate_source_url": "https://www.sec.gov/Archives/edgar/data/895421/000089542126000293/ms-20260930.htm",
                "wm_reported_fee_based_asset_fee_rate_table_reference": "Primary filing HTML table #59, Wealth Management average fee rates, Total row, three months ended September 30, 2026",
                "wm_reported_fee_based_asset_fee_rate_first_public_date": "2026-11-05",
                "wm_reported_fee_based_asset_fee_rate_document_type": "SEC Form 10-Q; contemporary 2026Q3 period value, filed 2026-11-05",
                "wm_reported_fee_based_asset_fee_rate_restatement_status": "No later comparative available as of 2026-11-27",
                "wm_advisory_rate_comparative_value": "60",
                "wm_advisory_rate_comparative_source_url": "https://www.sec.gov/Archives/edgar/data/895421/000089542126000293/ms-20260930.htm",
                "wm_advisory_rate_comparative_table_reference": "Primary filing HTML table #59, Wealth Management average fee rates, three months ended September 30, 2026, Total row; filed 2026-11-05",
                "wm_advisory_rate_comparative_public_date": "2026-11-05",
                "wm_advisory_rate_contemporary_value": "60",
                "wm_advisory_rate_contemporary_source_url": "https://www.sec.gov/Archives/edgar/data/895421/000089542126000293/ms-20260930.htm",
                "wm_advisory_rate_contemporary_public_date": "2026-11-05",
            })
        bridge_rows.append(row)

    vintage_rows = []
    release_2023 = "https://www.morganstanley.com/about-us-ir/shareholder/4q2023.pdf"
    release_2024 = "https://www.morganstanley.com/about-us-ir/shareholder/4q2024.pdf"
    comparative_metrics = [
        ("wm_asset_management_revenue", "USD million", "3556", "Wealth Management table, Asset management row", "3556", "Wealth Management table, Asset management row"),
        ("im_asset_management_and_related_fees", "USD million", "1403", "Investment Management table, Asset management and related fees row", "1403", "Investment Management table, Asset management and related fees row"),
        ("wm_fee_based_client_assets", "USD billion", "1983", "Financial Summary, Fee-based client assets row", "1983", "Financial Summary, Fee-based client assets row"),
        ("wm_fee_based_asset_flows", "USD billion", "41.6", "Financial Summary, Fee-based asset flows row", "41.6", "Financial Summary, Fee-based asset flows row"),
        ("wm_net_new_assets", "USD billion", "47.5", "Financial Summary, Net new assets row", "47.5", "Financial Summary, Net new assets row"),
        ("is_investment_banking_revenue", "USD million", "1318", "Institutional Securities table, Investment Banking row", "1318", "Institutional Securities table, Investment Banking row"),
        ("is_advisory_revenue", "USD million", "702", "Institutional Securities table, Advisory row", "702", "Institutional Securities table, Advisory row"),
        ("is_equity_underwriting_revenue", "USD million", "225", "Institutional Securities table, Equity underwriting row", "225", "Institutional Securities table, Equity underwriting row"),
        ("is_fixed_income_underwriting_revenue", "USD million", "391", "Institutional Securities table, Fixed income underwriting row", "391", "Institutional Securities table, Fixed income underwriting row"),
    ]
    release_date_2023 = next(r["public_by_date"] for r in rows if r["quarter"] == "2023 Q4" and r["source_type"] == "SEC Form 8-K earnings exhibit")
    release_date_2024 = next(r["public_by_date"] for r in rows if r["quarter"] == "2024 Q4" and r["source_type"] == "SEC Form 8-K earnings exhibit")
    for metric, unit, first_value, first_ref, later_value, later_ref in comparative_metrics:
        vintage_rows.append({
            "period": "2023 Q4", "metric": metric, "unit": unit,
            "first_public_value": first_value, "first_public_date": release_date_2023,
            "first_public_source_url": release_2023, "first_public_table_reference": first_ref,
            "later_comparative_value": later_value, "later_comparative_date": release_date_2024,
            "later_comparative_source_url": release_2024, "later_comparative_table_reference": later_ref,
            "comparison_status": "Exact match at reported precision; later 4Q 2024 comparative is a separate vintage, not the first-public source",
        })
    rate_url_2025 = "https://www.sec.gov/Archives/edgar/data/895421/000089542125000539/ms-20250930.htm"
    rate_url_2026 = "https://www.sec.gov/Archives/edgar/data/895421/000089542126000293/ms-20260930.htm"
    vintage_rows.extend([
        {"period":"2025 Q3","metric":"wm_reported_fee_based_asset_fee_rate","unit":"annualized basis points","first_public_value":"63","first_public_date":"2025-11-03","first_public_source_url":rate_url_2025,"first_public_table_reference":"Primary filing HTML table #59, Wealth Management average fee rates, Total row, three months ended September 30, 2025","later_comparative_value":"63","later_comparative_date":"2026-11-05","later_comparative_source_url":rate_url_2026,"later_comparative_table_reference":"Primary filing HTML table #59, Wealth Management average fee rates, Total row, 2025 comparative column","comparison_status":"Exact match; the 2026 Q3 filing's comparative value was not public until 2026-11-05"},
        {"period":"2026 Q3","metric":"wm_reported_fee_based_asset_fee_rate","unit":"annualized basis points","first_public_value":"60","first_public_date":"2026-11-05","first_public_source_url":rate_url_2026,"first_public_table_reference":"Primary filing HTML table #59, Wealth Management average fee rates, Total row, three months ended September 30, 2026","later_comparative_value":"","later_comparative_date":"","later_comparative_source_url":"","later_comparative_table_reference":"","comparison_status":"Contemporary filing value; later comparative not yet available as of 2026-11-27"},
    ])

    source_fields = ["quarter", "source_type", "source_role", "public_by_date", "sec_acceptance_timestamp_utc", "accession", "form", "document_url", "index_url", "date_status", "data_scope", "evidence_url"]
    calendar_fields = list(calendar[0])
    bridge_fields = list(bridge_rows[0])
    write_csv(OUT / "source_register.csv", rows, source_fields)
    write_csv(OUT / "issue_date_calendar.csv", calendar, calendar_fields)
    write_csv(OUT / "fee_banking_bridge_quarterly.csv", bridge_rows, bridge_fields)
    vintage_fields = list(vintage_rows[0])
    write_csv(OUT / "fee_vintage_register.csv", vintage_rows, vintage_fields)

    unresolved_8k = sum(r["date_status"].startswith("UNVERIFIED") for r in rows if r["source_type"] == "SEC Form 8-K earnings exhibit")
    stats = {
        "quarter_count": len(quarters), "source_register_rows": len(rows),
        "verified_8k_exhibit_rows": len(quarters) - unresolved_8k,
        "unresolved_8k_exhibit_rows": unresolved_8k,
        "y9c_historical_first_public_dates": 0,
        "sec_primary_filing_rows": sum(r["source_type"] == "SEC quarterly filing" for r in rows),
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "sec_submissions_api": SEC_SUBMISSIONS,
        "nic_portal": NIC_PORTAL,
        "fee_assets_input": str(assets_path.relative_to(ROOT)),
        "fee_bridge_input": str(bridge_path.relative_to(ROOT)),
    }
    (OUT / "build_metadata.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
