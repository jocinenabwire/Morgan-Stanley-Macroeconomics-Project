#!/usr/bin/env python3
"""Extract quarterly Wealth Management fee-asset disclosures from Morgan Stanley SEC filings.

Uses SEC submissions metadata and the primary 10-Q/10-K HTML documents. Every extracted
observation carries the filing URL and zero-based HTML table index plus the row label.
Missing values are left blank; this script does not interpolate.
"""
from __future__ import annotations
import csv, json, re, time, warnings
from datetime import date
from pathlib import Path
from urllib.parse import quote
import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

CIK = "0000895421"
UA = "Morgan Stanley SEC quarterly fee-asset research project; contact secdata@example.org"
BASE = Path(__file__).resolve().parent
OUT = BASE / "fee_based_assets_quarterly.csv"
HEADERS = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate"}
SESSION = requests.Session(); SESSION.headers.update(HEADERS)
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)


def get_json(url):
    r = SESSION.get(url, timeout=60); r.raise_for_status(); return r.json()


def report_quarter(dt):
    y, m = map(int, dt[:7].split("-"))
    q = (m - 1) // 3 + 1
    return f"{y} Q{q}", q


def filing_index():
    root = get_json(f"https://data.sec.gov/submissions/CIK{CIK}.json")
    arrays = [root["filings"]["recent"]]
    for f in root["filings"].get("files", []):
        if f.get("filingTo", "") >= "2009-01-01":
            arrays.append(get_json("https://data.sec.gov/submissions/" + f["name"]))
    byq = {}
    for d in arrays:
        n = len(d.get("form", []))
        for i in range(n):
            form = d["form"][i]; period = d.get("reportDate", [""] * n)[i]
            if form not in ("10-Q", "10-K") or not period or not ("2009-01-01" <= period <= "2026-09-30"):
                continue
            label, q = report_quarter(period)
            if (q < 4 and form != "10-Q") or (q == 4 and form != "10-K"):
                continue
            acc = d["accessionNumber"][i]
            item = {"quarter": label, "report_date": period, "form": form,
                    "filing_date": d["filingDate"][i], "accession": acc,
                    "primary_document": d["primaryDocument"][i]}
            old = byq.get(label)
            if old is None or item["filing_date"] < old["filing_date"]:
                byq[label] = item
    return byq


def cell_rows(table):
    rows=[]
    for tr in table.find_all("tr"):
        cells=[c.get_text(" ", strip=True).replace("\xa0", " ").strip()
               for c in tr.find_all(["th", "td"], recursive=False)]
        if not cells:
            cells=[c.get_text(" ", strip=True).replace("\xa0", " ").strip()
                   for c in tr.find_all(["th", "td"])]
        if cells and any(c for c in cells): rows.append(cells)
    return rows


def norm(s):
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip().lower()

NUM = re.compile(r"^\(?\s*-?\d[\d,]*(?:\.\d+)?\s*\)?%?$")
def number_cells(cells):
    vals=[]
    for c in cells:
        x=c.strip().replace("$", "").replace("€", "").replace("£", "").replace(" ", "")
        if x in ("—", "–", "-", "-—", ""):
            continue
        if x in ("(", ")"):
            continue
        # Older SEC HTML often places the opening and closing parentheses in separate cells.
        neg=x.startswith("(")
        if neg: x=x[1:]
        pct=x.endswith("%"); x=x[:-1] if pct else x
        if x.endswith(")"): x=x[:-1]
        if NUM.match(x):
            try:
                v=float(x.replace(",", ""))
                if neg: v=-v
                vals.append((v, pct))
            except ValueError: pass
    return vals


def row_hit(rows, prefix, exact=False):
    p=norm(prefix)
    for row in rows:
        if not row: continue
        lab=norm(row[0]).rstrip("0123456789. )(")
        if (lab == p if exact else lab.startswith(p)):
            return row
    return None


def table_text(table): return norm(" ".join(table.stripped_strings))


def ref(i, label): return f"SEC primary filing HTML table #{i} (zero-based), row: {label}"


def row_metrics(table, prefix, exact=False):
    return row_hit(cell_rows(table), prefix, exact=exact)


def quarter_end(y, q):
    return {1:f"{y}-03-31",2:f"{y}-06-30",3:f"{y}-09-30",4:f"{y}-12-31"}[q]


def extract_core(html, row):
    soup=BeautifulSoup(html, "lxml")
    tables=soup.find_all("table")
    y,q=map(int,[row["quarter"][:4], row["quarter"][-1]])
    qend=quarter_end(y,q)
    # Units inferred from the table's own heading and recorded in columns.
    vals={"fee_based_client_assets_USD_bn":"", "total_client_assets_USD_bn":"",
          "fee_based_inflows_USD_bn":"", "fee_based_outflows_USD_bn":"",
          "fee_based_market_impact_USD_bn":"", "fee_based_net_new_assets_USD_bn":"",
          "fee_based_other_change_USD_bn":"",
          "fee_based_asset_flows_USD_bn":"", "wealth_management_net_new_assets_USD_bn":"",
          "fee_based_opening_assets_USD_bn":"", "advisory_fee_rate_bps":"",
          "wm_asset_management_revenue_USD_mn":"", "im_aum_USD_bn":"",
          "im_asset_management_revenue_USD_mn":"", "consolidated_asset_management_revenue_USD_mn":""}
    refs={k:"" for k in vals}; units={k:"" for k in vals}
    # Point-in-time Wealth Management client balances.
    for i,t in enumerate(tables):
        tx=table_text(t)
        if "total client assets" in tx:
            rr=row_metrics(t,"Total client assets",exact=True)
            if rr:
                ns=number_cells(rr[1:]);
                if ns and not vals["total_client_assets_USD_bn"]:
                    vals["total_client_assets_USD_bn"]=ns[0][0]; refs["total_client_assets_USD_bn"]=ref(i,rr[0]); units["total_client_assets_USD_bn"]="USD billions"
        if "fee-based client assets" in tx:
            rr=row_metrics(t,"Total fee-based client assets",exact=True) or row_metrics(t,"Fee-based client assets",exact=True)
            if rr:
                ns=number_cells(rr[1:])
                if ns and not vals["fee_based_client_assets_USD_bn"]:
                    # Roll-forward tables end in the closing balance; point-in-time tables carry a date pair.
                    v=ns[-1][0] if ("inflows" in tx and "outflows" in tx) else ns[0][0]
                    vals["fee_based_client_assets_USD_bn"]=v; refs["fee_based_client_assets_USD_bn"]=ref(i,rr[0]); units["fee_based_client_assets_USD_bn"]="USD billions"
    # Quarter roll-forward: choose a table with the adjacent quarter opening and closing dates.
    start=quarter_end(y-1,4) if q==1 else quarter_end(y,{2:1,3:2,4:3}[q])
    flow_candidates=[]
    for i,t in enumerate(tables):
        tx=table_text(t)
        if "inflows" not in tx or "outflows" not in tx or "market impact" not in tx or "total fee-based client assets" not in tx:
            continue
        # Prefer the table with the start/end quarter dates; date spellings vary, so compare month/day fragments.
        start_md=f"{int(start[5:7])}/{int(start[8:10])}"
        end_md=f"{int(qend[5:7])}/{int(qend[8:10])}"
        # Table date text is natural language. Require current-year closing month/date words when possible.
        rowflow=row_metrics(t,"Total fee-based client assets")
        if not rowflow: continue
        date_score=int(str(int(qend[5:7])) in tx and str(int(qend[8:10])) in tx)
        prior=quarter_end(y-1,4) if q==1 else start
        # Match month names and day in the raw text.
        datescore=0
        month_names={1:["january"],2:["february"],3:["march"],4:["april"],5:["may"],6:["june"],7:["july"],8:["august"],9:["september"],10:["october"],11:["november"],12:["december"]}
        start_match = month_names[int(start[5:7])][0] in tx and str(int(start[8:10])) in tx
        end_match = month_names[int(qend[5:7])][0] in tx and str(int(qend[8:10])) in tx
        if start_match: datescore+=1
        if end_match: datescore+=2
        # Current-quarter tables usually have only one flows set; annual/YTD comparative tables score lower.
        if "three months ended" in tx: datescore+=1
        if "six months ended" in tx or "nine months ended" in tx: datescore-=1
        # Do not mislabel a year-to-date or annual roll-forward as a single quarter.
        if start_match and end_match:
            flow_candidates.append((datescore,i,t,rowflow))
    if flow_candidates:
        flow_candidates.sort(key=lambda z:(z[0],-z[1]),reverse=True)
        score,i,t,rr=flow_candidates[0]
        ns=number_cells(rr[1:])
        if len(ns)>=5:
            # The filing prints outflows in parentheses; store outflow magnitude as a positive amount.
            # Some older tables append a fee-rate column after the closing balance. Only treat an
            # extra column as Other when the table has an explicit Other header.
            vals["fee_based_opening_assets_USD_bn"]=ns[0][0]
            vals["fee_based_inflows_USD_bn"]=ns[1][0]
            vals["fee_based_outflows_USD_bn"]=abs(ns[2][0])
            vals["fee_based_market_impact_USD_bn"]=ns[3][0]
            has_other_header=any(norm(c).rstrip("0123456789. )(")=="other" for rr0 in cell_rows(t)[:8] for c in rr0)
            has_fee_rate="fee rate" in table_text(t)
            if has_other_header and len(ns)>=6:
                vals["fee_based_other_change_USD_bn"]=ns[4][0]
                closing=ns[-1][0]
            elif has_fee_rate and len(ns)>=6:
                closing=ns[4][0]
            else:
                closing=ns[-1][0]
            vals["fee_based_client_assets_USD_bn"]=closing
            vals["fee_based_net_new_assets_USD_bn"]=ns[1][0]-abs(ns[2][0])
            for k in ["fee_based_opening_assets_USD_bn","fee_based_inflows_USD_bn","fee_based_outflows_USD_bn","fee_based_market_impact_USD_bn","fee_based_client_assets_USD_bn","fee_based_net_new_assets_USD_bn"]:
                refs[k]=ref(i,rr[0]); units[k]="USD billions"
            if vals["fee_based_other_change_USD_bn"] != "":
                refs["fee_based_other_change_USD_bn"]=ref(i,rr[0]); units["fee_based_other_change_USD_bn"]="USD billions"
    # Reported annualized fee rates, where table row explicitly identifies the total fee-based rate.
    for i,t in enumerate(tables):
        tx=table_text(t)
        if "fee rate in bps" in tx and "inflows" not in tx and "outflows" not in tx and "market impact" not in tx:
            rr=row_metrics(t,"Total fee-based client assets",exact=True)
            if rr:
                ns=number_cells(rr[1:])
                if ns:
                    vals["advisory_fee_rate_bps"]=ns[0][0]; refs["advisory_fee_rate_bps"]=ref(i,rr[0]); units["advisory_fee_rate_bps"]="basis points, annualized"
                    break
    # Aggregate flow and net-new-asset metrics used in the newer presentation.
    for i,t in enumerate(tables):
        tx=table_text(t)
        if "three months ended" not in tx and "quarter ended" not in tx:
            continue
        rr=row_metrics(t,"Fee-based asset flows")
        if rr and not vals["fee_based_asset_flows_USD_bn"]:
            ns=number_cells(rr[1:])
            if ns:
                vals["fee_based_asset_flows_USD_bn"]=ns[0][0]
                refs["fee_based_asset_flows_USD_bn"]=ref(i,rr[0]); units["fee_based_asset_flows_USD_bn"]="USD billions"
        rr=row_metrics(t,"Net new assets",exact=True)
        if rr and not vals["wealth_management_net_new_assets_USD_bn"]:
            ns=number_cells(rr[1:])
            if ns:
                vals["wealth_management_net_new_assets_USD_bn"]=ns[0][0]
                refs["wealth_management_net_new_assets_USD_bn"]=ref(i,rr[0]); units["wealth_management_net_new_assets_USD_bn"]="USD billions"
    # Revenue and AUM: select tables by their local section headings and explicit row labels.
    for i,t in enumerate(tables):
        tx=table_text(t)
        if not any(x in tx for x in ["three months ended", "quarter ended"]):
            continue
        prev=[]
        for x in t.find_all_previous(string=True, limit=18):
            z=norm(str(x))
            if z and z not in prev: prev.append(z)
        ctx=" | ".join(prev[:12])
        if "wealth management" in ctx and "income statement information" in ctx:
            rr=row_metrics(t,"Asset management",exact=True)
            if rr:
                ns=number_cells(rr[1:])
                if ns and not vals["wm_asset_management_revenue_USD_mn"]:
                    vals["wm_asset_management_revenue_USD_mn"]=ns[0][0]
                    refs["wm_asset_management_revenue_USD_mn"]=ref(i,rr[0]); units["wm_asset_management_revenue_USD_mn"]="USD millions"
        if "investment management" in ctx and "income statement information" in ctx:
            rr=row_metrics(t,"Asset management and related fees")
            if rr:
                ns=number_cells(rr[1:])
                if ns and not vals["im_asset_management_revenue_USD_mn"]:
                    vals["im_asset_management_revenue_USD_mn"]=ns[0][0]
                    refs["im_asset_management_revenue_USD_mn"]=ref(i,rr[0]); units["im_asset_management_revenue_USD_mn"]="USD millions"
        if "consolidated income statement" in ctx:
            rr=row_metrics(t,"Asset management",exact=True)
            if rr:
                ns=number_cells(rr[1:])
                if ns and not vals["consolidated_asset_management_revenue_USD_mn"]:
                    vals["consolidated_asset_management_revenue_USD_mn"]=ns[0][0]
                    refs["consolidated_asset_management_revenue_USD_mn"]=ref(i,rr[0]); units["consolidated_asset_management_revenue_USD_mn"]="USD millions"
    # Period-end Investment Management AUM from the asset-class roll-forward.
    for i,t in enumerate(tables):
        tx=table_text(t)
        if not all(x in tx for x in ["equity", "fixed income", "alternatives and solutions", "inflows", "outflows", "market impact", "liquidity and overlay services"]):
            continue
        rr=row_metrics(t,"Total",exact=True)
        if rr:
            ns=number_cells(rr[1:])
            if len(ns)>=5:
                vals["im_aum_USD_bn"]=ns[-1][0]
                refs["im_aum_USD_bn"]=ref(i,rr[0]); units["im_aum_USD_bn"]="USD billions"
                break
    for k in vals:
        if not units[k]: units[k]=""
    out={**row, **vals}
    out["source_url"]=f"https://www.sec.gov/Archives/edgar/data/{int(CIK)}/{row['accession'].replace('-','')}/{row['primary_document']}"
    out["table_reference"]="; ".join(f"{k}={v}" for k,v in refs.items() if v)
    for k,v in refs.items(): out[k+"_table_reference"]=v
    for k,v in units.items(): out[k+"_unit"]=v
    out["restated_flag"]="UNKNOWN"
    out["restatement_note"]="Original-period filing value; later-vintage restatements were not systematically compared"
    out["after_2024Q2"]="TRUE" if row["quarter"] > "2024 Q2" else "FALSE"
    for k in vals: out[k+"_source_url"]=out["source_url"]
    return out


def main():
    index=filing_index()
    # Expected calendar quarters, beginning 2009 Q1 and ending 2026 Q3.
    quarter_labels=[]
    for y in range(2009,2027):
        maxq=3 if y==2026 else 4
        for q in range(1,maxq+1): quarter_labels.append(f"{y} Q{q}")
    rows=[]
    for j,label in enumerate(quarter_labels,1):
        meta=index.get(label)
        if not meta:
            rows.append({"quarter":label,"report_date":"","form":"","filing_date":"","accession":"","primary_document":"","source_url":"","table_reference":"","restated_flag":"UNKNOWN","after_2024Q2":"TRUE" if label>"2024 Q2" else "FALSE"})
            print(f"[{j}/{len(quarter_labels)}] {label}: no filing metadata",flush=True); continue
        acc=meta["accession"].replace("-","")
        url=f"https://www.sec.gov/Archives/edgar/data/{int(CIK)}/{acc}/{quote(meta['primary_document'])}"
        try:
            r=SESSION.get(url,timeout=90); r.raise_for_status()
            out=extract_core(r.content,meta)
            rows.append(out)
            present=sum(bool(out.get(k)) for k in ["fee_based_client_assets_USD_bn","total_client_assets_USD_bn","fee_based_inflows_USD_bn","advisory_fee_rate_bps"])
            print(f"[{j}/{len(quarter_labels)}] {label}: {present}/4 core series; {meta['accession']}",flush=True)
        except Exception as e:
            print(f"[{j}/{len(quarter_labels)}] {label}: ERROR {type(e).__name__}: {e}",flush=True)
            rows.append({**meta,"source_url":url,"table_reference":"","restated_flag":"UNKNOWN","after_2024Q2":"TRUE" if label>"2024 Q2" else "FALSE","extraction_error":str(e)})
        time.sleep(0.12)
    # Stable full header, including series-specific source table references and units.
    base=["quarter","report_date","form","filing_date","accession","primary_document","source_url","table_reference"]
    vals=["fee_based_client_assets_USD_bn","fee_based_opening_assets_USD_bn","fee_based_inflows_USD_bn","fee_based_outflows_USD_bn","fee_based_market_impact_USD_bn","fee_based_other_change_USD_bn","fee_based_net_new_assets_USD_bn","fee_based_asset_flows_USD_bn","wealth_management_net_new_assets_USD_bn","total_client_assets_USD_bn","advisory_fee_rate_bps","wm_asset_management_revenue_USD_mn","im_aum_USD_bn","im_asset_management_revenue_USD_mn","consolidated_asset_management_revenue_USD_mn"]
    refs=[]; units=[]; urls=[]
    for k in vals:
        refs.append(k+"_table_reference"); units.append(k+"_unit"); urls.append(k+"_source_url")
    tail=["restated_flag","restatement_note","after_2024Q2","extraction_error"]
    headers=base+vals+refs+units+urls+tail
    with OUT.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=headers,extrasaction="ignore"); w.writeheader()
        for r in rows: w.writerow({k:r.get(k,"") for k in headers})
    print(f"Wrote {len(rows)} rows to {OUT}")

if __name__ == "__main__": main()
