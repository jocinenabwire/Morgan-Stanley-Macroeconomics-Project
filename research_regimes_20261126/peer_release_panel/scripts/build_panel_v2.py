#!/usr/bin/env python3
"""Peer release panel, v2 (replaces the interrupted first pass).

Usage: python3 build_panel_v2.py [--output-dir PATH] [--start-quarter 2014Q1] [--end-quarter 2026Q3]

For each bank x calendar quarter slot:
  1. take the submissions-API 8-K / 8-K/A filings dated in (quarter end, quarter end + 90 days];
  2. keep the first one (by acceptance time) whose primary document contains Item 2.02, whose
     filing index lists an EX-99.1 or EX-99.2 exhibit, and whose exhibit header names the quarter;
  3. extract the four harmonization series from exhibit rows with exact normalized labels.

Every value keeps its exhibit, table and row position, raw row text, numeric column order and the
number of competing label matches. Nothing is harmonized here; see data_dictionary.md.

Clock fields:
  accepted_timestamp_utc  - submissions-API acceptanceDateTime (its trailing Z is UTC; verified against
                            the full-submission ACCEPTANCE-DATETIME header, which is US Eastern time).
  issuer_public_timestamp - only an explicit release-time sentence in the exhibit body; otherwise blank.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time as dtime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

# SEC fair-access policy asks for a contact string in the User-Agent. This is a generic
# placeholder domain, not a personal address.
UA = "Research Data Project research@example.org"
NY = ZoneInfo("America/New_York")
ISSUERS = [
    ("MS", "Morgan Stanley", "0000895421"),
    ("GS", "Goldman Sachs", "0000886982"),
    ("JPM", "JPMorgan Chase", "0000019617"),
    ("BAC", "Bank of America", "0000070858"),
    ("C", "Citigroup", "0000831001"),
]
# Normalized row labels (lowercase, alphanumerics only). Exact match only: no substring matching.
SERIES_LABELS = {
    "net_interest_revenue": {"netinterestincome", "netinterestrevenue", "netinterest"},
    "noninterest_revenue": {"totalnoninterestrevenues", "totalnoninterestrevenue", "totalnoninterestincome",
                            "noninterestincome", "noninterestrevenue", "noninterestrevenues"},
    "noninterest_expense": {"totalnoninterestexpenses", "totalnoninterestexpense", "noninterestexpenses",
                            "noninterestexpense", "totaloperatingexpenses", "totaloperatingexpense"},
    "investment_banking_fees": {"investmentbankingfees", "investmentbankingfee", "investmentbankingrevenues",
                                "investmentbankingrevenue", "investmentbanking", "investmentbankingincome"},
}
SERIES = list(SERIES_LABELS)
QWORD = {1: "first", 2: "second", 3: "third", 4: "fourth"}
QEND = {1: ("March", 31), 2: ("June", 30), 3: ("September", 30), 4: ("December", 31)}
SEC_MIN_INTERVAL = 0.15  # seconds between SEC requests across threads (SEC asks for <= 10 req/s)
_rate_lock = threading.Lock()
_last_request = [0.0]


def get(url: str, cache_dir: Path, binary: bool = True):
    """Fetch a SEC URL with a throttle and an on-disk cache keyed by URL hash."""
    key = hashlib.sha1(url.encode()).hexdigest()
    path = cache_dir / "raw" / key
    if path.exists():
        raw = path.read_bytes()
    else:
        for attempt in range(3):
            with _rate_lock:
                wait = SEC_MIN_INTERVAL - (time.time() - _last_request[0])
                if wait > 0:
                    time.sleep(wait)
                _last_request[0] = time.time()
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip",
                                                       "Accept": "*/*"})
            try:
                with urllib.request.urlopen(req, timeout=30) as response:
                    raw = response.read()
                    if response.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                        raw = gzip.decompress(raw)
                break
            except (urllib.error.URLError, TimeoutError) as exc:
                if attempt == 2:
                    raise RuntimeError(f"GET failed {url}: {exc}") from exc
                time.sleep(1.5 * (attempt + 1))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return raw if binary else raw.decode("utf-8", "replace")


def load_submissions(cik: str, cache_dir: Path) -> dict:
    """Read the submissions cache written by the first pass (accession -> filing row)."""
    cache_path = cache_dir / f"submissions_{cik}.json"
    if not cache_path.exists():
        raise RuntimeError(f"missing submissions cache {cache_path}; run v1 first or fetch it")
    return json.loads(cache_path.read_text(encoding="utf-8"))


def plain_text(html: str) -> str:
    html = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)
    html = re.sub(r"(?s)<[^>]+>", " ", html)
    html = html.replace("&nbsp;", " ").replace("&#160;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", html)


class TableParser(HTMLParser):
    """Collects every <table> as a list of rows; each row is a list of stripped cell strings."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.stack = [], []
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.stack.append([])
        elif self.stack and tag == "tr":
            self.row = []
        elif self.row is not None and tag in ("td", "th"):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            text = "".join(self.cell).replace("​", "").replace("‌", "").replace("﻿", "")
            self.row.append(re.sub(r"\s+", " ", text).strip())
            self.cell = None
        elif tag == "tr" and self.row is not None and self.stack:
            if any(c for c in self.row):
                self.stack[-1].append(self.row)
            self.row = None
        elif tag == "table" and self.stack:
            rows = self.stack.pop()
            if rows:
                self.tables.append(rows)


def parse_tables(html: str) -> list:
    p = TableParser()
    p.feed(html)
    p.close()
    return p.tables


def norm_label(text: str) -> str:
    text = re.sub(r"\([^)]{0,40}\)", "", text)  # footnote markers and acronyms: (1), (a), (NII), (NIR)
    text = re.sub(r"[¹²³⁴⁵⁶⁷⁸⁹⁰*†‡]", "", text)
    return re.sub(r"[^a-z0-9]", "", text.lower())


def to_number(tokens: list[str]) -> list[float | None]:
    """Turn raw row cells (after the label) into numbers. Percent, bp and dash cells become None."""
    out, neg_next = [], False
    skip = set()
    for i, raw in enumerate(tokens):
        # a percentage split across cells: "(6" followed by "%)" or "14" followed by "%"
        if i + 1 < len(tokens) and tokens[i + 1].strip().startswith("%") and re.fullmatch(r"\(?\d+(?:\.\d+)?", raw.strip()):
            skip.add(i)
            skip.add(i + 1)
    for i, raw in enumerate(tokens):
        if i in skip:
            continue
        t = raw.strip()
        if t in ("", "$", ")"):
            if t == ")":
                neg_next = False
            continue
        if t == "(":
            neg_next = True
            continue
        if t.endswith("%") or re.search(r"\bbps?\b", t, re.I):
            continue
        if re.fullmatch(r"\(\d{1,2}\)", t):  # footnote marker such as (1)
            continue
        if t in ("—", "–", "-", "n/a", "NM", "N/A", "nm"):
            out.append(None)
            neg_next = False
            continue
        s = t.replace("$", "").replace(",", "").strip()
        neg = s.startswith("(") or s.startswith("-") or neg_next
        s = s.strip("()").lstrip("-").strip()
        if re.fullmatch(r"\d+(?:\.\d+)?", s):
            out.append(-float(s) if neg else float(s))
            neg_next = False
        elif neg_next and not t.startswith("("):
            neg_next = False
    return out


IS_SIGNATURE = {"interestincome", "interestexpense", "netinterestincome", "netinterest", "netinterestrevenue",
                "totalnoninterestrevenues", "totalnoninterestrevenue", "noninterestincome", "noninterestrevenue",
                "totalnoninterestexpenses", "totalnoninterestexpense", "noninterestexpense", "noninterestexpenses",
                "totaloperatingexpenses", "netrevenues", "totalrevenues", "totalrevenue",
                "incomebeforeincometaxes", "incomebeforetaxes", "netincome"}


MONTH_RE = {1: r"(?:March|Mar\.?)", 2: r"(?:June|Jun\.?)", 3: r"(?:September|Sept?\.?)", 4: r"(?:December|Dec\.?)"}


def classify_table(table: list, year: int, q: int) -> dict:
    """Period kind from the header rows (rows above the first numeric row, at most 10), whether the
    quarter-end date appears there, and an income-statement signature (IS-type labels in the body)."""
    head_rows = []
    data_like = re.compile(r"^\(?\$?\s?\d{1,3}(?:,\d{3})+\)?$|^\(?\$?\s?\d+\.\d+\)?$")
    for r in table[:10]:
        if any(data_like.match(c.strip()) for c in r[1:] if c.strip()):
            break  # first body row: year-like numbers such as 2024 do not count as data
        head_rows.append(r)
    head = " ".join(" ".join(r) for r in head_rows)
    q_mark = re.search(r"three\s+months|quarter|\b[1-4]Q[’'\s]?\d{2}\b|\bQ[1-4]\s?\d{4}\b|\b[1-4]Q\b", head, re.I)
    y_mark = re.search(r"year\s+ended|full[\s-]+year|twelve\s+months|\bFY\s?\d{2,4}\b|\byears?\s+ended|\byear\b",
                       head, re.I)
    if q_mark and not y_mark:
        kind = "quarter"
    elif q_mark and y_mark:
        kind = "mixed_quarter_first" if q_mark.start() < y_mark.start() else "mixed_year_first"
    elif y_mark:
        kind = "annual"
    else:
        kind = "unknown"
    month, day = QEND[q]
    date_pats = [rf"{MONTH_RE[q]}\s+{day}\s*,?\s*{year}", rf"\b{q}Q[’'\s]?{str(year)[-2:]}\b",
                 rf"{QWORD[q]}\s+quarter\W{{0,30}}{year}", rf"\bQ{q}\s?{year}\b"]
    date_in_header = any(re.search(p, head, re.I) for p in date_pats)
    # Bare quarter tokens (no year attached), e.g. "4Q 1Q 2Q 3Q 4Q": a multi-quarter trend table.
    # Citi's supplement trend tables run oldest to newest: prior-year 4Q first, current 4Q last.
    bare = [m.group(1) for m in re.finditer(r"\b([1-4])Q\b(?![’'\s]?\d)", head)]
    value_index, trend_unverified = 0, False
    if len(bare) >= 3:
        target = f"{q}"
        if len(bare) == 5 and bare[0] == target and bare[-1] == target:
            kind, value_index = "trend5_oldest_first", 4
        else:
            trend_unverified = True
    sig = 0
    for r in table:
        cells = [c for c in r if c.strip()]
        if cells and norm_label(cells[0]) in IS_SIGNATURE:
            sig += 1
    title = ""
    for r in table[:3]:
        cells = [c for c in r if c.strip()]
        if cells:
            title = cells[0]
            break
    segment_titled = bool(SEGMENT_TITLE.match(title.strip()))
    return {"period_kind": kind, "date_in_header": date_in_header, "is_table_score": sig,
            "value_index": value_index, "trend_unverified": trend_unverified,
            "segment_titled": segment_titled, "table_title": title[:80]}


SEGMENT_TITLE = re.compile(
    r"^(services|markets|banking|wealth|uspb|all other|legacy|institutional|consumer|corporate|global|"
    r"asset management|investment management|wealth management|personal|commercial|card|cib|ccb|"
    r"global banking|global markets|global wealth|institutional securities|investment banking)\b", re.I)


def quarter_header_match(text: str, year: int, q: int) -> str:
    """Return the matched phrase if the first ~2500 characters of the release name the quarter."""
    head = text[:2500]
    month, day = QEND[q]
    pats = [
        rf"{QWORD[q]}[\s-]+quarter\W{{0,30}}{year}",
        rf"{month}\s+{day}\s*,?\s*{year}",
        rf"\b{q}Q[’'\s]?(?:{str(year)[-2:]}|{year})\b",  # abbreviated headers: "3Q24", "3Q’24", "3Q 2024"
        rf"\bQ{q}[-\s](?:{str(year)[-2:]}|{year})\b",  # "Q1-17", "Q1 2017" (BAC release headers)
    ]
    if q == 4:
        pats.append(rf"full[\s-]+year\W{{0,30}}{year}")
    for p in pats:
        m = re.search(p, head, re.I)
        if m:
            return m.group(0)
    return ""


def unit_hint(text: str) -> str:
    if re.search(r"in\s+millions", text, re.I):
        return "USD millions (exhibit text says 'in millions'; currency and table scope unverified)"
    if re.search(r"in\s+billions", text, re.I):
        return "USD billions (exhibit text says 'in billions')"
    return "unstated in exhibit text"


def find_public_time(text: str) -> tuple[str, str]:
    """Only an explicit release-time sentence counts; SEC acceptance time is never used here."""
    m = re.search(
        r"(?:released|issued|announced|will (?:be )?(?:released|report))[^.]{0,80}?"
        r"(\d{1,2}:\d{2}\s*[ap]\.?m\.?)\s*(ET|EST|EDT|Eastern)",
        text, re.I)
    if m:
        return m.group(1), m.group(2)
    return "", ""


def index_exhibits(cik: str, accession: str, cache_dir: Path):
    """Return ([(filename, type)], index_url) for EX-99.1 / EX-99.2 in the filing index."""
    acc_nodash = accession.replace("-", "")
    idx_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_nodash}/{accession}-index.htm"
    html = get(idx_url, cache_dir, binary=False)
    found = []
    for table in parse_tables(html):
        for row in table:
            typ = next((c for c in row if re.fullmatch(r"EX-99\.[12]", c)), None)
            fname = next((c for c in row if re.search(r"\.(?:htm|html|txt|pdf)$", c, re.I)), None)
            if typ and fname and (fname, typ) not in found:
                found.append((fname, typ))
    return found, idx_url


def candidate_filings(recs: dict, qend: date) -> list:
    out = []
    for r in recs.values():
        if r.get("form") not in ("8-K", "8-K/A") or not r.get("filingDate"):
            continue
        try:
            filed = date.fromisoformat(r["filingDate"])
        except ValueError:
            continue
        if qend < filed <= qend + timedelta(days=90):
            out.append(r)
    return sorted(out, key=lambda x: x["acceptanceDateTime"])


def find_release(cik: str, recs: dict, year: int, q: int, qend: date, cache_dir: Path):
    rejected = []
    for r in candidate_filings(recs, qend):
        acc = r["accessionNumber"]
        base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/"
        primary_url = base + r["primaryDocument"]
        try:
            primary_text = plain_text(get(primary_url, cache_dir, binary=False))
            if not re.search(r"Item\s*2\.02", primary_text, re.I):
                rejected.append((acc, "no_item_2.02"))
                continue
            exhibits, idx_url = index_exhibits(cik, acc, cache_dir)
            if not exhibits:
                rejected.append((acc, "no_EX-99.1/99.2_in_index"))
                continue
            ex_docs = []
            for fname, typ in sorted(exhibits, key=lambda x: x[1]):
                url = base + fname
                if fname.lower().endswith(".pdf"):
                    ex_docs.append({"file": fname, "type": typ, "url": url, "html": "", "text": "",
                                    "pdf": True})
                    continue
                html = get(url, cache_dir, binary=False)
                ex_docs.append({"file": fname, "type": typ, "url": url, "html": html,
                                "text": plain_text(html), "pdf": False})
            lead = next((d for d in ex_docs if d["type"] == "EX-99.1" and not d["pdf"]), None) or \
                   next((d for d in ex_docs if not d["pdf"]), None)
            if lead is None:
                rejected.append((acc, "exhibits_are_pdf_only"))
                continue
            phrase = quarter_header_match(lead["text"], year, q)
            if not phrase:
                rejected.append((acc, "quarter_not_named_in_release_header"))
                continue
            return {"record": r, "primary_url": primary_url, "index_url": idx_url, "exhibits": ex_docs,
                    "quarter_phrase": phrase, "rejected": rejected}
        except RuntimeError as exc:
            rejected.append((acc, f"fetch_error:{exc}"[:200]))
    return {"record": None, "rejected": rejected}


def extract_series(exhibits: list, year: int, q: int) -> dict:
    """All label matches per series, in exhibit then table then row order."""
    out = {s: [] for s in SERIES}
    for ex in exhibits:
        if ex["pdf"]:
            continue
        tables = parse_tables(ex["html"])
        ex["n_tables"] = len(tables)
        for ti, table in enumerate(tables, 1):
            info = classify_table(table, year, q)
            period_ok = info["period_kind"] in ("quarter", "mixed_quarter_first", "trend5_oldest_first")
            for ri, row in enumerate(table, 1):
                cells = [c for c in row if c.strip()]
                if not cells:
                    continue
                label = cells[0]
                nl = norm_label(label)
                for series, labels in SERIES_LABELS.items():
                    if nl in labels:
                        values = to_number(cells[1:])
                        if not any(v is not None for v in values):
                            continue
                        out[series].append({
                            "exhibit": ex["file"], "exhibit_type": ex["type"], "table": ti, "row": ri,
                            "label": label, "values": values[:6], "period_in_table_header": period_ok,
                            "period_kind": info["period_kind"], "date_in_header": info["date_in_header"],
                            "is_table_score": info["is_table_score"], "value_index": info["value_index"],
                            "trend_unverified": info["trend_unverified"],
                            "segment_titled": info["segment_titled"], "table_title": info["table_title"],
                            "row_text": " | ".join(cells)[:900], "url": ex["url"],
                            "unit": unit_hint(ex["text"]),
                        })
    return out


def select_value(matches: list, series_name: str = ""):
    """Tiered choice of the current-quarter value.
    Tier 1: quarter-period table with the quarter-end date in its header that also looks like an
            income statement (>= 3 IS-type labels).  Tier 2: quarter-period table with the date.
    Tier 3: quarter-period table without the date.  Annual-only tables are never used for a quarter.
    Within a tier the first match in exhibit order is chosen."""
    if not matches:
        return None, "label_not_found"
    if all(m["trend_unverified"] for m in matches if m["period_in_table_header"]) and any(
            m["trend_unverified"] for m in matches):
        return None, "only_trend_table_column_order_unverified"
    quarterly = [m for m in matches if m["period_in_table_header"] and not m["trend_unverified"]]
    # Segment-titled tables are excluded for the consolidated lines; IB may use a segment business-line row.
    if series_name != "investment_banking_fees":
        quarterly = [m for m in quarterly if not m["segment_titled"]]
    else:
        quarterly = [m for m in quarterly if (not m["segment_titled"]) or "fee" in m["label"].lower()]
    if not quarterly:
        kinds = sorted({m["period_kind"] for m in matches})
        return None, "only_non_quarter_or_segment_tables:" + ",".join(kinds)
    cur = lambda m: m["values"][m["value_index"]] if len(m["values"]) > m["value_index"] else None
    tiers = [
        [m for m in quarterly if m["date_in_header"] and m["is_table_score"] >= 3],
        [m for m in quarterly if m["date_in_header"]],
        quarterly,
    ]
    tier_of = {}
    for i, tier in enumerate(tiers, 1):
        for m in tier:
            tier_of.setdefault(id(m), i)  # best (lowest) tier wins
    if series_name == "investment_banking_fees":
        # business-supplement "Investment banking fees" rows first, then Banking-titled tables, then tier
        ordered = sorted(quarterly, key=lambda m: (0 if "fee" in m["label"].lower() else 1,
                                                   0 if re.match(r"banking|investment banking", m["table_title"], re.I) else 1,
                                                   tier_of.get(id(m), 9)))
        ordered = [m for m in ordered if cur(m) is not None] or ordered
        chosen, tier_no = ordered[0], tier_of.get(id(ordered[0]), 9)
    else:
        chosen, tier_no = None, 0
        for tier_no, tier in enumerate(tiers, 1):
            if tier:
                chosen = tier[0]
                break
    if cur(chosen) is None:
        return None, "current_quarter_value_is_dash"
    distinct = {cur(m) for m in quarterly if cur(m) is not None}
    if len(distinct) <= 1:
        status = "selected_unique_value" if len(quarterly) == 1 else "selected_same_value_repeated"
    else:
        status = "selected_tier%d_of_conflicting_matches" % tier_no
    return chosen, status


def row_evidence_default(exhibits: list) -> str:
    return ";".join(e["url"] for e in exhibits)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-dir", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--start-quarter", default="2014Q1")
    ap.add_argument("--end-quarter", default="2026Q3")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    out = Path(args.output_dir)
    cache_dir = out / ".sec_cache"
    quarters = []
    for year in range(2014, 2027):
        for q in range(1, 5):
            label = f"{year}Q{q}"
            if args.start_quarter <= label <= args.end_quarter:
                qm, qd = QEND[q]
                quarters.append((label, year, q, date(year, {"March": 3, "June": 6, "September": 9,
                                                              "December": 12}[qm], qd)))

    tasks = [(t, cik, label, year, q, qend) for t, _, cik in ISSUERS for label, year, q, qend in quarters]
    subs = {cik: load_submissions(cik, cache_dir) for _, _, cik in ISSUERS}

    def run(task):
        ticker, cik, label, year, q, qend = task
        res = find_release(cik, subs[cik], year, q, qend, cache_dir)
        return task, res

    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, (task, res) in enumerate(pool.map(run, tasks), 1):
            results.append((task, res))
            print(f"[{i}/{len(tasks)}] {task[0]} {task[2]}: "
                  f"{'found ' + res['record']['accessionNumber'] if res['record'] else 'none'}",
                  file=sys.stderr)

    release_rows, panel_rows, matrix_rows = [], [], []
    for (ticker, cik, label, year, q, qend), res in results:
        rec = res["record"]
        base_fields = {"bank": ticker, "cik": cik, "fiscal_quarter": label, "quarter_end": qend.isoformat()}
        if rec is None:
            release_rows.append({**base_fields, "filing_status": "no_qualifying_filing_found",
                                 "rejected_candidates": ";".join(f"{a}:{why}" for a, why in res["rejected"]),
                                 "submissions_url": f"https://data.sec.gov/submissions/CIK{cik}.json"})
            for s in SERIES:
                panel_rows.append({**base_fields, "series": s, "selection_status": "no_qualifying_filing_found"})
                matrix_rows.append({"bank": ticker, "fiscal_quarter": label, "series": s,
                                    "has_filing": 0, "has_value": 0, "status": "no_qualifying_filing_found"})
            continue
        acc_utc = datetime.strptime(rec["acceptanceDateTime"], "%Y-%m-%dT%H:%M:%S.%fZ").replace(
            tzinfo=timezone.utc)
        acc_ny = acc_utc.astimezone(NY)
        exhibits = res["exhibits"]
        # issuer public time: only from exhibit text, restricted patterns
        pub_time, pub_tz, pub_url = "", "", ""
        for ex in exhibits:
            t, z = find_public_time(ex["text"])
            if t:
                pub_time, pub_tz, pub_url = t, z, ex["url"]
                break
        release_rows.append({
            **base_fields, "filing_status": "located",
            "accepted_timestamp_utc": acc_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "accepted_timestamp_et": acc_ny.strftime("%Y-%m-%d %H:%M:%S %Z"),
            "acceptance_timezone": "UTC (submissions-API Z value; header ACCEPTANCE-DATETIME is US Eastern)",
            "issuer_public_timestamp": pub_time, "issuer_public_timezone": pub_tz,
            "timestamp_evidence_url": pub_url,
            "filing_date": rec["filingDate"], "accession": rec["accessionNumber"], "form": rec["form"],
            "amendment_flag": 1 if rec["form"] == "8-K/A" else 0,
            "primary_document": rec["primaryDocument"], "sec_filing_url": res["primary_url"],
            "index_url": res["index_url"], "exhibit": ";".join(e["file"] for e in exhibits),
            "exhibit_type": ";".join(e["type"] for e in exhibits),
            "evidence_url": ";".join(e["url"] for e in exhibits),
            "quarter_header_phrase": res["quarter_phrase"],
            "rejected_candidates": ";".join(f"{a}:{why}" for a, why in res["rejected"]),
            "submissions_url": f"https://data.sec.gov/submissions/CIK{cik}.json",
        })
        matches = extract_series(exhibits, year, q)
        text_only = all(ex.get("n_tables", 0) == 0 for ex in exhibits if not ex["pdf"])
        for s in SERIES:
            chosen, status = select_value(matches[s], s)
            if chosen is None and text_only:
                status = "no_html_tables_text_layout_not_parsed"
            elif chosen is None and any(ex["pdf"] for ex in exhibits):
                status = "pdf_exhibit_not_parsed"
            row = {**base_fields, "series": s,
                   "accepted_timestamp_utc": acc_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "accepted_timestamp_et": acc_ny.strftime("%Y-%m-%d %H:%M:%S %Z"),
                   "issuer_public_timestamp": pub_time, "issuer_public_timezone": pub_tz,
                   "accession": rec["accessionNumber"], "form": rec["form"],
                   "amendment_flag": 1 if rec["form"] == "8-K/A" else 0,
                   "match_count": len(matches[s]), "selection_status": status,
                   "reported_value": "", "unit": "", "exhibit": "", "exhibit_type": "",
                   "table_number": "", "row_number": "", "row_label": "", "row_text": "",
                   "evidence_url": rec and res["primary_url"], "sign_convention": "as displayed; (x) = negative",
                   "other_values_in_row": "", "conflicting_matches": "",
                   "evidence_url": row_evidence_default(exhibits), "period_kind": "", "date_in_header": "",
                   "is_table_score": ""}
            if chosen:
                v = chosen["values"][chosen["value_index"]] if len(chosen["values"]) > chosen["value_index"] else None
                row.update({"reported_value": v, "unit": chosen["unit"], "exhibit": chosen["exhibit"],
                            "exhibit_type": chosen["exhibit_type"], "table_number": chosen["table"],
                            "row_number": chosen["row"], "row_label": chosen["label"],
                            "row_text": chosen["row_text"], "evidence_url": chosen["url"],
                            "other_values_in_row": "; ".join("" if x is None else f"{x:g}"
                                                             for x in chosen["values"][1:]),
                            "period_in_table_header": chosen["period_in_table_header"],
                            "period_kind": chosen["period_kind"], "date_in_header": chosen["date_in_header"],
                            "is_table_score": chosen["is_table_score"]})
                others = sorted({f"{m['exhibit']}#T{m['table']}R{m['row']}={m['values'][0]}"
                                 for m in matches[s] if m is not chosen})
                row["conflicting_matches"] = ";".join(others[:12])
            panel_rows.append(row)
            matrix_rows.append({"bank": ticker, "fiscal_quarter": label, "series": s,
                                "has_filing": 1, "has_value": 1 if chosen and chosen["values"][0] is not None
                                else 0, "status": status})

    # Eligibility under the fixed rule: peer data must be accepted by 23:59 New York time on the calendar
    # day before the Morgan Stanley release. MS's own accepted NY date defines the MS release date.
    ms_date = {}
    for r in release_rows:
        if r["bank"] == "MS" and r.get("accepted_timestamp_utc"):
            ms_date[r["fiscal_quarter"]] = datetime.strptime(r["accepted_timestamp_utc"],
                                                              "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=timezone.utc).astimezone(NY).date()
    acc_by = {(r["bank"], r["fiscal_quarter"]): r for r in release_rows if r.get("accepted_timestamp_utc")}
    for row in panel_rows:
        key = (row["bank"], row["fiscal_quarter"])
        if row["bank"] == "MS" or key not in acc_by or row["fiscal_quarter"] not in ms_date:
            row["eligible_before_ms_eve"] = ""
            continue
        d = ms_date[row["fiscal_quarter"]] - timedelta(days=1)
        cutoff = datetime.combine(d, dtime(23, 59), tzinfo=NY)
        acc_local = datetime.strptime(acc_by[key]["accepted_timestamp_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc).astimezone(NY)
        row["eligible_before_ms_eve"] = int(acc_local <= cutoff)
    for r in release_rows:
        if r["bank"] == "MS" or r.get("filing_status") != "located" or r["fiscal_quarter"] not in ms_date:
            r["eligible_before_ms_eve"] = ""
        else:
            d = ms_date[r["fiscal_quarter"]] - timedelta(days=1)
            cutoff = datetime.combine(d, dtime(23, 59), tzinfo=NY)
            acc_local = datetime.strptime(r["accepted_timestamp_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=timezone.utc).astimezone(NY)
            r["eligible_before_ms_eve"] = int(acc_local <= cutoff)
            r["ms_release_date_ny"] = ms_date[r["fiscal_quarter"]].isoformat()
            r["ms_earnings_eve_cutoff_ny"] = cutoff.strftime("%Y-%m-%d %H:%M %Z")

    def write_csv(path: Path, rows: list, preferred: list):
        keys = list(dict.fromkeys(preferred + [k for r in rows for k in r]))
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "peer_release_panel.csv", panel_rows, [
        "bank", "cik", "fiscal_quarter", "quarter_end", "series", "accepted_timestamp_utc",
        "accepted_timestamp_et", "issuer_public_timestamp", "issuer_public_timezone", "accession", "form",
        "amendment_flag", "exhibit", "exhibit_type", "table_number", "row_number", "row_label",
        "reported_value", "unit", "sign_convention", "other_values_in_row", "period_in_table_header",
        "match_count", "conflicting_matches", "selection_status", "eligible_before_ms_eve", "evidence_url",
        "row_text"])
    write_csv(out / "release_register.csv", release_rows, [
        "bank", "cik", "fiscal_quarter", "quarter_end", "filing_status", "accepted_timestamp_utc",
        "accepted_timestamp_et", "acceptance_timezone", "issuer_public_timestamp", "issuer_public_timezone",
        "timestamp_evidence_url", "filing_date", "accession", "form", "amendment_flag", "primary_document",
        "sec_filing_url", "index_url", "exhibit", "exhibit_type", "evidence_url", "quarter_header_phrase",
        "ms_release_date_ny", "ms_earnings_eve_cutoff_ny", "eligible_before_ms_eve",
        "rejected_candidates", "submissions_url"])
    write_csv(out / "availability_matrix.csv", matrix_rows,
              ["bank", "fiscal_quarter", "series", "has_filing", "has_value", "status"])
    print(f"Wrote {len(panel_rows)} panel rows, {len(release_rows)} slots to {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
