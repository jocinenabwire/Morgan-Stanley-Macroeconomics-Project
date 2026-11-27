#!/usr/bin/env python3
"""Build a provenance-first SEC earnings-release candidate panel.

Usage: python3 build_panel.py [--output-dir PATH]

SEC company submissions and filing index/exhibit documents are accessed with a
generic User-Agent. SEC acceptance time is kept distinct from issuer-public
time. This first pass deliberately leaves amounts blank unless a table row can
be mapped unambiguously by the automated extractor; see the coverage report.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path

UA = "Research Data Project research@example.org"
ISSUERS = [
    ("MS", "Morgan Stanley", "0000895421"),
    ("GS", "Goldman Sachs", "0000886982"),
    ("JPM", "JPMorgan Chase", "0000019617"),
    ("BAC", "Bank of America", "0000070858"),
    ("C", "Citigroup", "0000831001"),
]
SERIES = [
    ("net_interest_revenue", re.compile(r"\bnet interest (?:income|revenue)\b", re.I)),
    ("noninterest_revenue", re.compile(r"\bnon[- ]interest (?:income|revenue)\b", re.I)),
    ("noninterest_expense", re.compile(r"\b(?:total )?non[- ]interest expenses?\b|\bnon[- ]interest expense\b", re.I)),
    ("investment_banking_fees", re.compile(r"\binvestment banking\b.{0,45}\b(?:fees?|revenue|revenues|income)\b|\b(?:fees?|revenue|revenues|income)\b.{0,45}\binvestment banking\b", re.I)),
]
FIELDS = ["bank", "cik", "fiscal_quarter", "series", "accepted_timestamp", "acceptance_timezone",
          "issuer_public_timestamp", "issuer_public_timezone", "accession", "exhibit", "table_number",
          "row_number", "reported_value", "unit", "reported_definition", "amendment_flag",
          "sec_filing_url", "evidence_url", "timestamp_evidence_url", "extraction_status", "row_text"]


def get(url: str, binary: bool = True):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip", "Accept": "*/*"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                raw = response.read()
                if response.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                    raw = gzip.decompress(raw)
                time.sleep(0.12)
                return raw if binary else raw.decode("utf-8", "replace")
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt == 1:
                raise RuntimeError(f"GET failed {url}: {exc}") from exc
            time.sleep(0.8 * (attempt + 1))


def submissions(cik: str, cache_dir: Path):
    root_url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    cache_path = cache_dir / f"submissions_{cik}.json"
    if cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        return root_url, cached
    data = json.loads(get(root_url, False))
    rows = []
    def add(part):
        n = len(part["form"])
        for i in range(n):
            rows.append({k: part[k][i] if i < len(part.get(k, [])) else "" for k in
                         ("form", "filingDate", "reportDate", "acceptanceDateTime", "accessionNumber", "primaryDocument")})
    add(data["filings"]["recent"])
    archives = [old for old in data["filings"].get("files", []) if old.get("filingTo", "") >= "2013-01-01"]
    def fetch_archive(old):
        archived_url = "https://data.sec.gov/submissions/" + old["name"]
        try: return old["name"], json.loads(get(archived_url, False))
        except Exception as exc:
            print(f"WARN historical submissions file {archived_url}: {exc}", file=sys.stderr)
            return old["name"], None
    with ThreadPoolExecutor(max_workers=6) as pool:
        for _, part in pool.map(fetch_archive, archives):
            if part: add(part)
    # Some archive files overlap; accession is the stable key.
    result = {r["accessionNumber"]: r for r in rows if r["accessionNumber"]}
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(result), encoding="utf-8")
    return root_url, result


def quarter_ends():
    out = []
    for year in range(2014, 2027):
        for q, md in enumerate(((3, 31), (6, 30), (9, 30), (12, 31)), 1):
            if year == 2026 and q > 3:
                continue
            out.append((f"{year}Q{q}", date(year, *md)))
    return out


def archive_index(cik: str, accession: str):
    accession_nodash = accession.replace("-", "")
    url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession_nodash}/index.json"
    return url, json.loads(get(url, False))


def plain_text(html: str):
    html = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)
    html = re.sub(r"(?s)<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", html.replace("&nbsp;", " ").replace("&#160;", " "))


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.rows, self.row, self.cell = [], [], [], []
        self.intable = self.inrow = self.incell = False
    def handle_starttag(self, tag, attrs):
        if tag == "table": self.intable = True; self.rows = []
        elif self.intable and tag == "tr": self.inrow = True; self.row = []
        elif self.inrow and tag in ("td", "th"): self.incell = True; self.cell = []
    def handle_data(self, data):
        if self.incell: self.cell.append(data)
    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.incell:
            self.row.append(re.sub(r"\s+", " ", " ".join(self.cell)).strip()); self.incell = False
        elif tag == "tr" and self.inrow:
            if self.row: self.rows.append(self.row)
            self.inrow = False
        elif tag == "table" and self.intable:
            if self.rows: self.tables.append(self.rows)
            self.intable = False


def quarter_label_in_table(rows, quarter):
    year, q = int(quarter[:4]), int(quarter[-1])
    months = {1: ("March", "Mar"), 2: ("June", "Jun"), 3: ("September", "Sep"), 4: ("December", "Dec")}[q]
    flat = " ".join(" ".join(r) for r in rows[:8]).lower()
    return (str(year) in flat and any(m.lower() in flat for m in months)) or (f"{q}q{str(year)[-2:]}" in flat)


def parse_amount(cell):
    # Accept a single plain financial amount only; reject percentages, dates,
    # and cells containing multiple candidate numbers.
    s = cell.replace(",", "").replace("$", "").replace(" ", "")
    if not s or "%" in s or re.search(r"\b(?:bp|bps)\b", s, re.I) or s in ("—", "–", "-", "n/a", "NM"):
        return None
    m = re.fullmatch(r"\(?-?\d+(?:\.\d+)?\)?", s)
    if not m: return None
    try: return -float(s[1:-1]) if s.startswith("(") and s.endswith(")") else float(s)
    except ValueError: return None


def extract_rows(html, quarter):
    p = TableParser(); p.feed(html)
    found = {k: [] for k, _ in SERIES}
    for ti, table in enumerate(p.tables, 1):
        if not quarter_label_in_table(table, quarter):
            continue
        for ri, cells in enumerate(table, 1):
            if not cells: continue
            row_text = " | ".join(cells)
            for key, pattern in SERIES:
                if pattern.search(cells[0]) or (len(cells) > 1 and pattern.search(row_text)):
                    vals = [parse_amount(x) for x in cells[1:]]
                    vals = [x for x in vals if x is not None]
                    if vals:
                        found[key].append((ti, ri, cells[0], vals[0], row_text))
    return found


def find_candidate(cik, records, q, qend):
    # Earnings releases generally follow quarter-end promptly. A 75-day window
    # catches Q4/JPM timing while limiting unrelated later quarterly filings.
    candidates=[]
    for r in records.values():
        if r["form"] not in ("8-K", "8-K/A") or not r["filingDate"]: continue
        try: filed = date.fromisoformat(r["filingDate"])
        except ValueError: continue
        if qend < filed <= qend + timedelta(days=75): candidates.append(r)
    for r in sorted(candidates, key=lambda x: (x["filingDate"], x["acceptanceDateTime"])):
        try:
            primary = r["primaryDocument"]
            accession_nodash = r["accessionNumber"].replace("-", "")
            base = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession_nodash}/"
            primary_url = base + primary
            primary_html = get(primary_url, False)
            if not re.search(r"Item\s*2\.02", plain_text(primary_html), re.I): continue
            idx_url, idx = archive_index(cik, r["accessionNumber"])
            files = idx.get("directory", {}).get("item", [])
            if not any(f.get("name") == primary for f in files): continue
            # index.json often omits exhibit document types. The full submission
            # carries exact <TYPE> and <FILENAME> headers for exhibits 99.1/99.2.
            complete = get(base + r["accessionNumber"] + ".txt", False)
            exs=[]
            for block in re.findall(r"(?is)<DOCUMENT>(.*?)</DOCUMENT>", complete):
                tm=re.search(r"(?im)^<TYPE>\s*(EX-99\.[12])\s*$", block)
                fm=re.search(r"(?im)^<FILENAME>\s*(\S+)\s*$", block)
                if tm and fm: exs.append({"name":fm.group(1),"type":tm.group(1)})
            if not exs: continue
            exs.sort(key=lambda f: (0 if f["type"] == "EX-99.1" else 1, f["name"]))
            exhibit_data=[]
            for ex in exs:
                ex_url=base+ex["name"]
                raw=get(ex_url)
                ex_html="" if ex["name"].lower().endswith(".pdf") else raw.decode("utf-8","replace")
                exhibit_data.append({"name":ex["name"],"type":ex["type"],"url":ex_url,"html":ex_html,
                                     "text":plain_text(ex_html) if ex_html else ""})
            text=" ".join(x["text"] for x in exhibit_data)
            # Avoid accidentally assigning a bank's next quarter to this slot
            # when a close report date is present in the release body.
            months = {1: ("march", "mar"), 2: ("june", "jun"), 3: ("september", "sep"), 4: ("december", "dec")}[int(q[-1])]
            if text and not (str(q[:4]) in text and any(m in text.lower() for m in months)):
                # The 8-K may contain a retrospective date only; retain source as candidate
                # but do not silently call it a quarter-confirmed release.
                continue
            return {"filing": r, "index_url": idx_url, "filing_url": primary_url,
                    "exhibits": exhibit_data, "text": text, "release_confirmed": bool(text)}
        except Exception as exc:
            print(f"WARN {q} {cik} {r['accessionNumber']}: {exc}", file=sys.stderr)
    return None


def find_public_time(text):
    # Search only explicit release/publication clock language; do not treat an
    # SEC acceptance time as the issuer's release time.
    pats = [r"(?:issued|released|published|announced)\s+(?:at|as of)\s+(\d{1,2}:\d{2}\s*(?:a\.?m\.?|p\.?m\.?))\s*(ET|EST|EDT|Eastern Time)?",
            r"(\d{1,2}:\d{2}\s*(?:a\.?m\.?|p\.?m\.?))\s*(ET|EST|EDT|Eastern Time)\s*(?:on|,)"]
    for pat in pats:
        m = re.search(pat, text, re.I)
        if m: return (m.group(1), m.group(2) or "")
    return ("", "")


def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output-dir", default=str(Path(__file__).resolve().parents[1])); ap.add_argument("--start-quarter", default="2014Q1"); ap.add_argument("--end-quarter", default="2026Q3"); args=ap.parse_args()
    out=Path(args.output_dir); out.mkdir(parents=True, exist_ok=True)
    allrows=[]; release_rows=[]; matrix=[]
    qtrs=[x for x in quarter_ends() if args.start_quarter <= x[0] <= args.end_quarter]
    for ticker,name,cik in ISSUERS:
        print(f"Loading SEC submission history for {ticker}", file=sys.stderr)
        submissions_url, recs = submissions(cik, out / ".sec_cache")
        for q,qend in qtrs:
            candidate=find_candidate(cik,recs,q,qend)
            if not candidate:
                release_rows.append({"bank":ticker,"cik":cik,"fiscal_quarter":q,"filing_status":"no_qualifying_filing_found",
                                     "submissions_url":submissions_url})
                for series,_ in SERIES:
                    allrows.append({"bank":ticker,"cik":cik,"fiscal_quarter":q,"series":series,"extraction_status":"no_qualifying_filing_found"})
                    matrix.append({"bank":ticker,"fiscal_quarter":q,"series":series,"has_filing":0,"has_value":0,"reason":"No first Item 2.02 8-K with 99.1/99.2 located by automated screen"})
                continue
            f=candidate["filing"]; pub_time,pub_tz=find_public_time(candidate["text"])
            rel={"bank":ticker,"cik":cik,"fiscal_quarter":q,"filing_status":"located",
                 "accepted_timestamp":f["acceptanceDateTime"],"acceptance_timezone":"UTC (Z timestamp in SEC submissions API)",
                 "issuer_public_timestamp":pub_time,"issuer_public_timezone":pub_tz,
                 "filing_date":f["filingDate"],"accession":f["accessionNumber"],"exhibit":";".join(x["name"] for x in candidate["exhibits"]),
                 "exhibit_type":";".join(x["type"] for x in candidate["exhibits"]),"primary_document":f["primaryDocument"],
                 "sec_filing_url":candidate["filing_url"],"evidence_url":";".join(x["url"] for x in candidate["exhibits"]),
                 "timestamp_evidence_url":";".join(x["url"] for x in candidate["exhibits"]) if pub_time else "",
                 "amendment_flag":1 if f["form"] == "8-K/A" else 0,"submissions_url":submissions_url}
            release_rows.append(rel)
            parsed={k:[] for k,_ in SERIES}
            for exhibit in candidate["exhibits"]:
                for k, vals in extract_rows(exhibit["html"],q).items():
                    parsed[k].extend([(exhibit["name"],)+v for v in vals])
            for series,_ in SERIES:
                matches=parsed.get(series,[])
                # Keep a value only when exactly one matching row exists; multiple
                # candidate definitions need human review to prevent false harmonization.
                val=matches[0] if len(matches)==1 else None
                row={"bank":ticker,"cik":cik,"fiscal_quarter":q,"series":series,
                     "accepted_timestamp":f["acceptanceDateTime"],"acceptance_timezone":rel["acceptance_timezone"],
                     "issuer_public_timestamp":pub_time,"issuer_public_timezone":pub_tz,
                     "accession":f["accessionNumber"],"exhibit":val[0] if val else ";".join(x["name"] for x in candidate["exhibits"]),
                     "table_number":val[1] if val else "","row_number":val[2] if val else "",
                     "reported_value":val[4] if val else "","unit":"USD millions only when explicitly shown in source; otherwise unverified",
                     "reported_definition":val[3] if val else "","amendment_flag":rel["amendment_flag"],
                     "sec_filing_url":candidate["filing_url"],"evidence_url":next((x["url"] for x in candidate["exhibits"] if val and x["name"]==val[0]),rel["evidence_url"]),
                     "timestamp_evidence_url":rel["timestamp_evidence_url"],
                     "extraction_status":("single_candidate_row_value_needs_unit_review" if val else
                        "multiple_candidate_rows_manual_review" if len(matches)>1 else
                        "pdf_or_no_unambiguous_table_row"),"row_text":val[5] if val else ""}
                allrows.append(row)
                matrix.append({"bank":ticker,"fiscal_quarter":q,"series":series,"has_filing":1,"has_value":1 if val else 0,"reason":row["extraction_status"]})
    def write_csv(path,rows,fields):
        with path.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(rows)
    write_csv(out/"peer_release_panel.csv",allrows,FIELDS)
    release_fields=list(dict.fromkeys(k for r in release_rows for k in r))
    write_csv(out/"release_register.csv",release_rows,release_fields)
    write_csv(out/"availability_matrix.csv",matrix,["bank","fiscal_quarter","series","has_filing","has_value","reason"])
    print(f"Wrote {len(allrows)} series rows and {len(release_rows)} release slots to {out}",file=sys.stderr)

if __name__=="__main__": main()
