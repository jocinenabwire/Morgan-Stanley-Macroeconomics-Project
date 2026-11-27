#!/usr/bin/env python3
"""Build a period-bounded peer IB/Equities release panel for D01.

The SEC earnings-release register is reused for clocks and accessions. Existing
generic IB candidates seed the first-pass IB layer; Equities values are extracted
from the same-period release exhibits. All rows remain explicitly unverified
until included in spot_checks.csv.
"""
from __future__ import annotations

import csv
import io
import re
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
REG = ROOT / "research_regimes_20261126/peer_release_panel/release_register.csv"
PANEL = ROOT / "research_regimes_20261126/peer_release_panel/peer_release_panel.csv"
XBRL = ROOT / "research_regimes_20261126/peer_xbrl_panel/peer_revenue_quarterly.csv"
BANKS = ("GS", "JPM", "BAC", "C")
METRICS = ("ib", "equity")
FIRST_Q = "2014Q1"
LAST_Q = "2024Q2"
ET = ZoneInfo("America/New_York")
UA = "research@example.org"


def rows_bounded(path: Path):
    """Read CSV records only after checking their leading fiscal-quarter field.

    The mixed-period inputs start bank,cik,fiscal_quarter. The prefix check is
    done on the physical record before csv.reader parses any financial fields.
    """
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        header_line = f.readline()
        header = next(csv.reader([header_line]))
        for physical in f:
            prefix = physical.split(",", 3)
            if len(prefix) < 3:
                continue
            q = prefix[2].strip().strip('"')
            if FIRST_Q <= q <= LAST_Q:
                parsed = next(csv.reader([physical]))
                if len(parsed) != len(header):
                    continue
                yield dict(zip(header, parsed))


def parse_et(s: str):
    if not s:
        return None
    try:
        return datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=ET)
    except ValueError:
        return None


def q_end(q: str) -> date:
    y, n = int(q[:4]), int(q[-1])
    return date(y, n * 3, (date(y, n * 3 + 1, 1) - timedelta(days=1)).day if n < 4 else 31)


def normalized(s: str) -> str:
    s = BeautifulSoup(str(s), "html.parser").get_text(" ", strip=True)
    s = s.replace("\u200b", "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip().lower().rstrip(":")


def amount_tokens(cells):
    vals = []
    for cell in cells:
        text = normalized(cell)
        if not text or text in {"$", "%", "(", ")"}:
            continue
        if re.fullmatch(r"[-–—]", text):
            continue
        for m in re.finditer(r"\(?\d[\d,]*(?:\.\d+)?\)?", text):
            token = m.group(0).replace(",", "")
            neg = token.startswith("(") and token.endswith(")")
            token = token.strip("()")
            try:
                val = float(token) * (-1 if neg else 1)
            except ValueError:
                continue
            # Consecutive duplicate values are caused by merged cells in SEC HTML.
            if not vals or val != vals[-1]:
                vals.append(val)
    return vals


def table_date_hint(text: str, q: str) -> bool:
    months = {1: "march", 2: "june", 3: "september", 4: "december"}
    m = months[int(q[-1])]
    t = normalized(text)
    if any(x in t for x in ("six months ended", "nine months ended", "year ended", "six-month", "year-to-date")):
        return False
    y2, qn = q[:4][-2:], q[-1]
    qlabels = (f"{qn}q{y2}", f"{qn}q {y2}", f"{qn}q {q[:4]}",
               f"q{qn} {q[:4]}", f"q{qn}{y2}", f"{qn}q{q[:4]}")
    return (str(q[:4]) in t and m in t and "three months" in t) or any(z in t for z in qlabels)


def fetch(url: str) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=35) as r:
        return r.read(), r.headers.get("Content-Type", "")


def exhibit_urls(reg):
    return [x for x in (reg.get("evidence_url") or "").split(";") if x]


def expected_equity_labels(bank):
    return {
        "GS": {"total equities", "equities"},
        "JPM": {"equity markets"},
        "C": {"equity markets"},
        "BAC": {"equities (excl. net dva)", "equities (excluding net dva)"},
    }[bank]


def scrape_equity(reg):
    bank, q = reg["bank"], reg["fiscal_quarter"]
    labels = expected_equity_labels(bank)
    candidates = []
    for doc_i, url in enumerate(exhibit_urls(reg), 1):
        try:
            raw, content_type = fetch(url)
        except Exception as e:
            candidates.append({"error": type(e).__name__ + ": " + str(e), "url": url})
            continue
        if "html" not in content_type.lower():
            continue
        if bank == "BAC":
            soup = BeautifulSoup(raw, "html.parser")
            text = normalized(soup.get_text(" ", strip=True))
            # BAC's presentation exhibit stores slide text outside parseable HTML tables.
            pat = re.compile(r"equities\s*\(\s*excl\s*\.?\s*net\s*dva\s*\)(.{0,110})", re.I)
            for m in pat.finditer(text):
                vals = re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?", m.group(1))
                # The deck inserts a superscript footnote number before amounts.
                if vals and len(vals) > 1 and float(vals[0].replace(",", "")) <= 6:
                    vals = vals[1:]
                if vals:
                    candidates.append({"value": float(vals[0].replace(",", "")), "doc_i": doc_i, "url": url,
                                       "table": "presentation text", "row": "Equities (excl. net DVA)",
                                       "period_header": "presentation text; quarter label requires manual check",
                                       "basis": "Equities sales and trading revenue excluding net DVA; rounded USD billions"})
            continue
        try:
            tables = pd.read_html(io.BytesIO(raw), flavor="lxml", header=None)
        except Exception:
            continue
        for ti, table in enumerate(tables, 1):
            flattened = " ".join(str(x) for x in table.astype(str).to_numpy().ravel())
            date_hint = table_date_hint(flattened, q)
            for _, row in table.iterrows():
                cells = [str(x) for x in row.tolist()]
                nonempty = [normalized(x) for x in cells if normalized(x)]
                if not nonempty:
                    continue
                label = nonempty[0].rstrip(":")
                if label not in labels:
                    continue
                vals = amount_tokens(cells[1:])
                if not vals:
                    continue
                candidates.append({"value": vals[0], "doc_i": doc_i, "url": url,
                                   "table": ti, "row": label, "period_header": flattened[:1200],
                                   "date_hint": date_hint,
                                   "basis": "issuer-reported Equities/Equity Markets business-line revenue"})
        time.sleep(0.12)
    # Prefer the primary 99.1 exhibit when it contains a metric row. Within that
    # exhibit, prefer a standalone-quarter table over a YTD table. If the primary
    # exhibit has no row, use the first matching 99.2 supplement row.
    if not candidates:
        return None, "no_exact_source_row", []
    first_doc = min(x.get("doc_i", 9) for x in candidates)
    best = [x for x in candidates if x.get("doc_i", 9) == first_doc]
    if any(x.get("date_hint", False) for x in best):
        best = [x for x in best if x.get("date_hint", False)]
    if any("total " in normalized(x.get("row", "")) for x in best):
        best = [x for x in best if "total " in normalized(x.get("row", ""))]
    values = {x["value"] for x in best if "value" in x}
    if len(values) != 1:
        return None, "ambiguous_source_rows", candidates
    return best[0], "candidate_unverified", candidates


def scrape_bac_ib(reg):
    """Use a firmwide amount only if the original release states that amount.

    Headline narrative values may be rounded to $0.1bn; that precision and
    exclusion language are retained. YTD Global Markets IB fee rows are not
    substituted for this firmwide series.
    """
    urls = exhibit_urls(reg)
    if not urls:
        return None
    try:
        raw, content_type = fetch(urls[0])
    except Exception:
        return None
    if "html" not in content_type.lower():
        return None
    text = normalized(BeautifulSoup(raw, "html.parser").get_text(" ", strip=True))
    patterns = (
        r"firmwide investment banking fees of\s*\$?\s*([\d,.]+)\s*(billion|million)",
        r"total firmwide fees of\s*\$?\s*([\d,.]+)\s*(billion|million)",
    )
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            amount = float(m.group(1).replace(",", ""))
            if m.group(2).lower().startswith("m"):
                amount /= 1000
            return {"value": amount, "url": urls[0], "row": "Firmwide investment banking fees",
                    "basis": "BofA Merrill Lynch firmwide fees; rounded to one decimal USD bn; excludes self-led deals where stated",
                    "table": "release narrative; rounded", "period_header": "reported for fiscal quarter in exhibit"}
    return None


def write_csv(path, rows, columns=None):
    if columns is None:
        columns = list(dict.fromkeys(k for r in rows for k in r.keys()))
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    regs = {(r["bank"], r["fiscal_quarter"]): r for r in rows_bounded(REG)
            if r.get("bank") in BANKS}
    ms = {(r["bank"], r["fiscal_quarter"]): r for r in rows_bounded(REG)
          if r.get("bank") == "MS"}
    source_ib = {(r["bank"], r["fiscal_quarter"]): r for r in rows_bounded(PANEL)
                 if r.get("bank") in BANKS and r.get("series") == "investment_banking_fees"}
    xbrl = defaultdict(list)
    for r in rows_bounded(XBRL):
        if r.get("bank") in BANKS and r.get("series") == "investment_banking_revenue":
            if r.get("namespace") == "us-gaap":
                xbrl[(r["bank"], r["fiscal_quarter"])].append(r)

    output = []
    candidate_audit = []
    equity_cache = {}
    for bank in BANKS:
        for year in range(2014, 2025):
            for qn in range(1, 5):
                q = f"{year}Q{qn}"
                if not FIRST_Q <= q <= LAST_Q:
                    continue
                reg = regs.get((bank, q), {})
                acc = reg.get("accession", "")
                accepted = reg.get("accepted_timestamp_utc", "")
                for metric in METRICS:
                    row = {"bank": bank, "fiscal_quarter": q, "metric": metric,
                           "vintage_id": acc + "_EX99" if acc else "",
                           "accession": acc, "form": reg.get("form", ""),
                           "accepted_timestamp_utc": accepted,
                           "accepted_timestamp_et": reg.get("accepted_timestamp_et", ""),
                           "filing_date": reg.get("filing_date", ""),
                           "issuer_public_timestamp": reg.get("issuer_public_timestamp", ""),
                           "issuer_public_date": reg.get("issuer_public_date", ""),
                           "evidence_url": "", "source": "SEC original earnings-release exhibit",
                           "source_label": "", "source_basis": "", "segment": "",
                           "document": "", "table_page_row": "", "current_period_column": "",
                           "amount_usd_bn": "", "unit_as_reported": "", "status": "missing", "missing_reason": "",
                           "xbrl_10q_crosscheck_usd_bn": "", "xbrl_tag": "", "xbrl_form": "",
                           "xbrl_accession": "", "xbrl_filed": "", "xbrl_method": ""}
                    if metric == "ib":
                        s = source_ib.get((bank, q), {})
                        try:
                            v = float(s.get("reported_value", ""))
                        except (TypeError, ValueError):
                            v = None
                        if v is not None and s.get("value_status") != "candidate_outlier_excluded_pending_review":
                            row.update({"evidence_url": s.get("evidence_url", ""),
                                        "source_label": s.get("row_label", ""),
                                        "source_basis": "First-pass source label from inherited exhibit parser; issuer definition not harmonized",
                                        "segment": "platform/business line when source so labels; see definition register",
                                        "document": s.get("exhibit", ""),
                                        "table_page_row": f"table {s.get('table_number','')}; row {s.get('row_number','')}: {s.get('row_label','')}",
                                        "current_period_column": s.get("period_in_table_header", "not preserved by inherited parser"),
                                        "amount_usd_bn": round(v / 1000, 6),
                                        "unit_as_reported": s.get("unit", "USD millions assumed from release tables"),
                                        "status": "candidate_unverified"})
                            candidate_audit.append({"bank": bank, "fiscal_quarter": q, "metric": "ib",
                                                    "source_url": s.get("evidence_url", ""),
                                                    "source_label": s.get("row_label", ""),
                                                    "candidate_value_usd_bn": round(v / 1000, 6),
                                                    "value_status_inherited": s.get("value_status", ""),
                                                    "selection_status": s.get("selection_status", ""),
                                                    "row_text": s.get("row_text", "")})
                        elif bank == "BAC":
                            bac_ib = scrape_bac_ib(reg)
                            if bac_ib:
                                row.update({"evidence_url": bac_ib["url"], "source_label": bac_ib["row"],
                                            "source_basis": bac_ib["basis"], "segment": "firmwide platform fee total",
                                            "document": bac_ib["url"].rsplit("/", 1)[-1],
                                            "table_page_row": bac_ib["table"],
                                            "current_period_column": bac_ib["period_header"],
                                            "amount_usd_bn": round(bac_ib["value"], 6),
                                            "unit_as_reported": "USD billions, one decimal (rounded in release narrative)",
                                            "status": "candidate_unverified_rounded"})
                        if row["status"] == "missing":
                            if s and s.get("value_status") == "candidate_outlier_excluded_pending_review":
                                row["missing_reason"] = "Inherited plausibility filter excluded this unverified candidate; pending source-table review."
                            elif bank == "BAC":
                                row["missing_reason"] = "Exact firmwide release amount not extracted; no economic-zero inference. The 10-Q/XBRL is not used as a release value."
                            elif bank == "C" and q == "2021Q1":
                                row["missing_reason"] = "Existing register did not confirm the Item 2.02 exhibit; no release value admitted."
                            else:
                                row["missing_reason"] = "No unique inherited current-quarter investment-banking row; retained as missing."
                    else:
                        if (bank, q) not in equity_cache:
                            equity_cache[(bank, q)] = scrape_equity(reg)
                        got, status, cand = equity_cache[(bank, q)]
                        if got:
                            # BAC decks use both USD billions (older slides) and
                            # USD millions (later slides); retain source scale.
                            bac_millions = bank == "BAC" and got["value"] >= 20
                            unit = ("USD millions (net DVA excluded)" if bac_millions else
                                    "USD billions (rounded; net DVA excluded)" if bank == "BAC" else "USD millions")
                            amount = got["value"] / 1000 if bank != "BAC" or bac_millions else got["value"]
                            row.update({"evidence_url": got["url"], "source_label": got["row"],
                                        "source_basis": got["basis"], "segment": "Equities/Equity Markets",
                                        "document": got["url"].rsplit("/", 1)[-1],
                                        "table_page_row": f"table {got['table']}; row label {got['row']}" if isinstance(got["table"], int) else f"presentation text; row label {got['row']}",
                                        "current_period_column": (got.get("period_header", "presentation text") if bank == "BAC"
                                                                  else "first amount column; quarter table selected; see candidate audit"),
                                        "amount_usd_bn": round(amount, 6), "unit_as_reported": unit,
                                        "status": status})
                        else:
                            row["missing_reason"] = ("No exact matching row in the training-period release exhibits."
                                                      if status == "no_exact_source_row" else
                                                      "Ambiguous same-vintage source rows; withheld pending definition/column review.")
                        if cand:
                            for c in cand:
                                candidate_audit.append({"bank": bank, "fiscal_quarter": q, "metric": "equity",
                                                        "source_url": c.get("url", ""), "source_label": c.get("row", ""),
                                                        "candidate_value_usd_bn": (round(float(c.get("value", 0)) / 1000, 6)
                                                                                    if bank != "BAC" or float(c.get("value", 0)) >= 20
                                                                                    else c.get("value", "")),
                                                        "table": c.get("table", ""), "date_hint": c.get("date_hint", ""),
                                                        "document_order": c.get("doc_i", ""),
                                                        "period_header_excerpt": c.get("period_header", ""),
                                                        "basis": c.get("basis", "")})
                    # XBRL investment-banking facts are a separate consolidated
                    # cross-check for IB only; they never fill a release value.
                    if metric == "ib":
                        eligible_x = [x for x in xbrl.get((bank, q), [])
                                      if x.get("is_first_filing") == "1" and x.get("form") == "10-Q"]
                        if eligible_x:
                            x = min(eligible_x, key=lambda a: a.get("filed", "9999"))
                            try:
                                xv = float(x["value"]) / 1e9
                            except (KeyError, ValueError):
                                xv = None
                            if xv is not None:
                                row.update({"xbrl_10q_crosscheck_usd_bn": round(xv, 6),
                                            "xbrl_tag": x.get("tag", ""), "xbrl_form": x.get("form", ""),
                                            "xbrl_accession": x.get("accession", ""),
                                            "xbrl_filed": x.get("filed", ""), "xbrl_method": x.get("method", "")})
                    output.append(row)

    # Clock availability is indexed by MS origin/target quarter. EVE uses that
    # quarter's same-period peer release. Q uses the latest dated peer release
    # from a completed quarter already public by the origin quarter-end.
    availability = []
    bykey = {(r["bank"], r["fiscal_quarter"], r["metric"]): r for r in output}
    quarters = sorted({r["fiscal_quarter"] for r in output})
    for origin_q in quarters:
        q_cut = datetime.combine(q_end(origin_q), dtime(23, 59, 59), ET)
        msrow = ms.get(("MS", origin_q), {})
        msdate = parse_et(msrow.get("accepted_timestamp_et", ""))
        eve_cut = (datetime.combine(msdate.date() - timedelta(days=1), dtime(23, 59, 59), ET)
                   if msdate else None)
        joint_period = {}
        for bank in BANKS:
            common = []
            for peer_q in quarters:
                if peer_q >= origin_q:
                    continue
                a = bykey.get((bank, peer_q, "ib"), {})
                b = bykey.get((bank, peer_q, "equity"), {})
                pa, pb = parse_et(a.get("accepted_timestamp_et", "")), parse_et(b.get("accepted_timestamp_et", ""))
                if a.get("amount_usd_bn") and b.get("amount_usd_bn") and pa and pb and pa <= q_cut and pb <= q_cut:
                    common.append(peer_q)
            joint_period[bank] = common[-1] if common else ""
        for bank in BANKS:
            for metric in METRICS:
                # Q: choose latest completed peer quarter with a release amount by origin cutoff.
                prior = []
                for peer_q in quarters:
                    if peer_q >= origin_q:
                        continue
                    candidate = bykey.get((bank, peer_q, metric), {})
                    pub = parse_et(candidate.get("accepted_timestamp_et", ""))
                    if candidate.get("amount_usd_bn") and pub and pub <= q_cut:
                        prior.append(candidate)
                q_source = prior[-1] if prior else {}
                qpub = parse_et(q_source.get("accepted_timestamp_et", ""))
                qdiff = (q_cut - qpub).total_seconds() / 60 if qpub else None
                availability.append({"bank": bank, "fiscal_quarter": origin_q, "metric": metric, "clock": "Q",
                                     "peer_fiscal_quarter": q_source.get("fiscal_quarter", ""),
                                     "vintage_id": q_source.get("vintage_id", ""),
                                     "amount_usd_bn": q_source.get("amount_usd_bn", ""),
                                     "source_label": q_source.get("source_label", ""),
                                     "cutoff_ny": q_cut.isoformat(),
                                     "cutoff_source": "program Q origin; fiscal-quarter-end 23:59:59 America/New_York",
                                     "ms_release_accepted_et": msrow.get("accepted_timestamp_et", ""),
                                     "peer_release_accepted_et": q_source.get("accepted_timestamp_et", ""),
                                     "public_by_evidence": "SEC accepted 8-K containing cited exhibit" if qpub else "",
                                     "public_by_url": q_source.get("evidence_url", ""),
                                     "minutes_before_cutoff": round(qdiff, 2) if qdiff is not None else "",
                                     "joint_peer_fiscal_quarter": joint_period[bank],
                                     "eligible": int(bool(q_source)),
                                     "availability_status": "eligible" if q_source else "no_prior_release_value"})
                # EVE: same target quarter's release, only if accepted before the MS eve cutoff.
                eve_source = bykey.get((bank, origin_q, metric), {})
                epub = parse_et(eve_source.get("accepted_timestamp_et", ""))
                ediff = (eve_cut - epub).total_seconds() / 60 if eve_cut and epub else None
                both = all(bykey.get((bank, origin_q, m), {}).get("amount_usd_bn") and
                           parse_et(bykey.get((bank, origin_q, m), {}).get("accepted_timestamp_et", "")) and
                           eve_cut and parse_et(bykey.get((bank, origin_q, m), {}).get("accepted_timestamp_et", "")) <= eve_cut
                           for m in METRICS)
                eligible = bool(eve_cut and epub and ediff >= 0 and eve_source.get("amount_usd_bn"))
                availability.append({"bank": bank, "fiscal_quarter": origin_q, "metric": metric, "clock": "EVE",
                                     "peer_fiscal_quarter": eve_source.get("fiscal_quarter", ""),
                                     "vintage_id": eve_source.get("vintage_id", ""),
                                     "amount_usd_bn": eve_source.get("amount_usd_bn", ""),
                                     "source_label": eve_source.get("source_label", ""),
                                     "cutoff_ny": eve_cut.isoformat() if eve_cut else "",
                                     "cutoff_source": f"MS {origin_q} 8-K acceptance date; prior NY calendar day 23:59:59",
                                     "ms_release_accepted_et": msrow.get("accepted_timestamp_et", ""),
                                     "peer_release_accepted_et": eve_source.get("accepted_timestamp_et", ""),
                                     "public_by_evidence": "SEC accepted 8-K containing cited exhibit" if epub else "",
                                     "public_by_url": eve_source.get("evidence_url", ""),
                                     "minutes_before_cutoff": round(ediff, 2) if ediff is not None else "",
                                     "joint_peer_fiscal_quarter": origin_q if both else "",
                                     "eligible": int(eligible),
                                     "availability_status": "eligible" if eligible else ("after_cutoff" if epub and eve_cut else "missing_clock_or_value")})

    coverage = []
    for q in quarters:
        for clock in ("Q", "EVE"):
            ar = [r for r in availability if r["fiscal_quarter"] == q and r["clock"] == clock]
            eligible = {(r["bank"], r["metric"]): r for r in ar if int(r["eligible"])}
            ib_banks = [b for b in BANKS if (b, "ib") in eligible]
            eq_banks = [b for b in BANKS if (b, "equity") in eligible]
            joint = [b for b in BANKS if any(r["bank"] == b and r["joint_peer_fiscal_quarter"] for r in ar)]
            coverage.append({"fiscal_quarter": q, "clock": clock,
                             "ib_eligible_banks": ";".join(ib_banks), "ib_n": len(ib_banks),
                             "equity_eligible_banks": ";".join(eq_banks), "equity_n": len(eq_banks),
                             "same_bank_joint_eligible": ";".join(joint), "joint_n": len(joint),
                             "joint_source_quarters": ";".join(f"{b}:{next(r['joint_peer_fiscal_quarter'] for r in ar if r['bank']==b and r['joint_peer_fiscal_quarter'])}" for b in joint),
                             "ib_at_least_two": int(len(ib_banks) >= 2),
                             "joint_at_least_two": int(len(joint) >= 2)})

    write_csv(OUT / "peer_capital_markets_training.csv", output)
    write_csv(OUT / "availability.csv", availability)
    write_csv(OUT / "feature_coverage.csv", coverage)
    write_csv(OUT / "candidate_audit.csv", candidate_audit)
    exclusions = [{"bank": r["bank"], "fiscal_quarter": r["fiscal_quarter"], "metric": r["metric"],
                   "accession": r["accession"], "reason": r["missing_reason"]}
                  for r in output if r["status"] == "missing"]
    write_csv(OUT / "exclusion_register.csv", exclusions)
    meta = [
        {"key": "scope", "value": "2014Q1-2024Q2; GS/JPM/BAC/C; IB and Equities"},
        {"key": "python", "value": sys.version.split()[0]},
        {"key": "sec_user_agent", "value": UA},
        {"key": "release_clock", "value": "SEC acceptance timestamp of original 8-K exhibit; issuer publication times unverified"},
        {"key": "Q_cutoff", "value": "same financial quarter end, 23:59:59 America/New_York"},
        {"key": "EVE_cutoff", "value": "23:59:59 America/New_York on day before MS results 8-K acceptance date"},
        {"key": "Q_feature_timing", "value": "latest completed peer quarter with source 8-K public by the MS origin quarter-end; latest joint source quarter retained for same-bank IB+Equity"},
        {"key": "method_limit", "value": "IB seeded from inherited unverified generic parser; Equity auto-extracts exact-row candidates; no 10-Q supplement or model fit"},
    ]
    write_csv(OUT / "build_metadata.csv", meta)
    print(f"wrote {len(output)} release rows, {len(availability)} availability rows, {len(coverage)} coverage rows")
    for b in BANKS:
        for metric in METRICS:
            rs = [r for r in output if r["bank"] == b and r["metric"] == metric]
            cnt = sum(r["status"] != "missing" for r in rs)
            print(f"{b} {metric}: {cnt}/{len(rs)} value candidates")
    print("coverage EVE at least two banks (IB, joint):",
          sum(x["ib_at_least_two"] for x in coverage if x["clock"] == "EVE"),
          sum(x["joint_at_least_two"] for x in coverage if x["clock"] == "EVE"))
    print("coverage Q at least two banks (IB, joint):",
          sum(x["ib_at_least_two"] for x in coverage if x["clock"] == "Q"),
          sum(x["joint_at_least_two"] for x in coverage if x["clock"] == "Q"))


if __name__ == "__main__":
    main()
