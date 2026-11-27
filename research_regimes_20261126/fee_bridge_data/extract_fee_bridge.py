#!/usr/bin/env python3
"""Extract Morgan Stanley quarterly fee-bridge inputs from SEC 10-Q/10-K tables.

Missing or ambiguous table values stay blank. Q4 is derived only for series where
the annual filing and the first three quarterly filings expose the same measure.
The script never edits the existing fee_assets_data extract.
"""
from __future__ import annotations
import csv, re, time, warnings
from datetime import date
from pathlib import Path
import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

CIK = "0000895421"
UA = "Quarterly filing research; contact research@example.org"
HEADERS = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate"}
BASE = Path(__file__).resolve().parent
OUT = BASE / "fee_bridge_inputs_quarterly.csv"
EXISTING = BASE.parent / "fee_assets_data" / "fee_based_assets_quarterly.csv"
S = requests.Session(); S.headers.update(HEADERS)
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

# Requested measures. Values are USD millions unless identified otherwise.
SERIES = {
    "wm_asset_management_revenue": ("USD million", "Wealth Management segment revenue table; Asset management"),
    "wm_transactional_revenue": ("USD million", "Wealth Management segment revenue table; Transactional"),
    "wm_fee_based_client_assets": ("USD billion", "Wealth Management fee-based client assets; cross-check existing extract"),
    "wm_reported_fee_based_asset_fee_rate": ("basis points, annualized", "Reported annualized advisory fee rate on total fee-based assets; existing extract"),
    "im_asset_management_and_related_fees": ("USD million", "Investment Management segment revenue table; Asset management and related fees"),
    "im_aum": ("USD billion", "Investment Management assets-under-management roll-forward; total ending AUM"),
    "is_investment_banking_revenue": ("USD million", "Institutional Securities segment revenue table; Total Investment Banking"),
    "is_advisory_revenue": ("USD million", "Institutional Securities segment revenue table; Advisory"),
    "is_equity_underwriting_revenue": ("USD million", "Institutional Securities segment revenue table; Equity underwriting"),
    "is_fixed_income_underwriting_revenue": ("USD million", "Institutional Securities segment revenue table; Fixed Income underwriting"),
    "consolidated_investment_banking_revenue": ("USD million", "Consolidated income statement; Investment banking"),
    "consolidated_asset_management_revenue": ("USD million", "Consolidated income statement; Asset management"),
    "consolidated_commissions_and_fees_revenue": ("USD million", "Consolidated income statement; Commissions and fees"),
}

def qlabel(period):
    y, m = map(int, period[:7].split("-")); return f"{y} Q{(m-1)//3+1}", (m-1)//3+1

def get_json(url):
    r=S.get(url,timeout=60); r.raise_for_status(); return r.json()

def filing_index():
    root=get_json(f"https://data.sec.gov/submissions/CIK{CIK}.json")
    arrays=[root["filings"]["recent"]]
    for f in root["filings"].get("files",[]):
        if f.get("filingTo","") >= "2014-01-01": arrays.append(get_json("https://data.sec.gov/submissions/"+f["name"]))
    out={}
    for d in arrays:
        n=len(d.get("form",[]))
        for i in range(n):
            form=d["form"][i]; period=d.get("reportDate",[""]*n)[i]
            if form not in ("10-Q","10-K") or not period or not ("2014-01-01" <= period <= "2026-09-30"): continue
            qlabel_,q=qlabel(period)
            if (q==4 and form!="10-K") or (q<4 and form!="10-Q"): continue
            item={"quarter":qlabel_,"period":period,"form":form,"filing_date":d["filingDate"][i],"accession":d["accessionNumber"][i],"doc":d["primaryDocument"][i]}
            if qlabel_ not in out or item["filing_date"]<out[qlabel_]["filing_date"]: out[qlabel_]=item
    return out

def num(x):
    x=x.strip().replace("$","").replace(",","").replace(" ","").replace("\xa0","")
    if x in ("","—","–","-","n/m","N/M"): return None
    neg=x.startswith("(") and x.endswith(")")
    x=x.strip("()")
    if re.fullmatch(r"-?\d+(?:\.\d+)?",x):
        v=float(x); return -v if neg else v
    return None

def rows(table):
    out=[]
    for tr in table.find_all("tr"):
        cells=[c.get_text(" ",strip=True).replace("\xa0"," ").strip() for c in tr.find_all(["th","td"],recursive=False)]
        if not cells: cells=[c.get_text(" ",strip=True).replace("\xa0"," ").strip() for c in tr.find_all(["th","td"])]
        if cells and any(cells): out.append(cells)
    return out

def norm(s): return re.sub(r"\s+"," ",s.replace("\xa0"," ")).lower().strip()

def rowvals(row):
    # Match table numeric cells. Currency signs and blank formatting cells are ignored.
    return [v for c in row[1:] if (v:=num(c)) is not None]

def pull_row(table, exact=None, prefix=None):
    for row in rows(table):
        if not row: continue
        lab=norm(row[0]).rstrip("0123456789. )(")
        if exact is not None and lab==norm(exact): return row
        if prefix is not None and lab.startswith(norm(prefix)): return row
    return None

def parse_filing(item):
    acc=item["accession"].replace("-",""); url=f"https://www.sec.gov/Archives/edgar/data/{int(CIK)}/{acc}/{item['doc']}"
    r=S.get(url,timeout=90); r.raise_for_status(); soup=BeautifulSoup(r.content,"lxml"); tables=soup.find_all("table")
    y=int(item["quarter"][:4]); q=int(item["quarter"][-1]); annual=(q==4)
    out={k:None for k in SERIES}; refs={k:"" for k in SERIES}; consolidated=[]
    # Select tables by distinctive table contents; current-period flows are first value in 10-Q tables.
    for i,t in enumerate(tables):
        tx=norm(" ".join(t.stripped_strings)); rr=rows(t)
        def put(key,row):
            if row and out[key] is None:
                vv=rowvals(row)
                if vv: out[key]=vv[0]; refs[key]=f"SEC primary filing HTML table #{i} (zero-based), row: {row[0]}"
        if "transactional" in tx and "asset management" in tx and "net revenues" in tx and ("three months ended" in tx or annual):
            put("wm_asset_management_revenue",pull_row(t,prefix="Asset management"))
            put("wm_transactional_revenue",pull_row(t,prefix="Transactional"))
        if "asset management and related fees" in tx and ("three months ended" in tx or annual):
            put("im_asset_management_and_related_fees",pull_row(t,prefix="Asset management and related fees"))
        if "total investment banking" in tx and "advisory" in tx and ("three months ended" in tx or annual):
            put("is_investment_banking_revenue",pull_row(t,prefix="Total Investment Banking"))
            put("is_advisory_revenue",pull_row(t,prefix="Advisory"))
            # The first Equity and Fixed Income rows in this table are underwriting components.
            equity_rows=[r0 for r0 in rr if norm(r0[0]).rstrip("0123456789. )(") in ("equity","equity underwriting revenues")]
            fi_rows=[r0 for r0 in rr if norm(r0[0]).rstrip("0123456789. )(") in ("fixed income","fixed income underwriting revenues")]
            if equity_rows: put("is_equity_underwriting_revenue",equity_rows[0])
            if fi_rows: put("is_fixed_income_underwriting_revenue",fi_rows[0])
        if "commissions and fees" in tx and "investment banking" in tx and "total non-interest revenues" in tx and ("three months ended" in tx or annual):
            # Several segment statements repeat the consolidated labels. Defer selection until
            # all candidates are seen, then choose the table with the largest total non-interest revenue.
            total=pull_row(t,prefix="Total non-interest revenues")
            tv=rowvals(total) if total else []
            if tv:
                consolidated.append((tv[0],i,t))
        qend={1:f"march 31, {y}",2:f"june 30, {y}",3:f"september 30, {y}",4:f"december 31, {y}"}[q]
        if out["im_aum"] is None and ("long-term aum subtotal" in tx or "total aum" in tx) and qend in tx:
            # Older AUM roll-forwards label the closing row Total AUM; newer tables
            # label the end-date row and show the total in its final column.
            row=pull_row(t,prefix="Total AUM")
            if not row:
                row=next((r0 for r0 in rr if qend in norm(r0[0])),None)
            if row:
                vv=rowvals(row)
                if vv: out["im_aum"]=vv[-1]; refs["im_aum"]=f"SEC primary filing HTML table #{i} (zero-based), row: {row[0]}"
    if consolidated:
        _,i,t=max(consolidated,key=lambda x:x[0])
        for key,row in [("consolidated_investment_banking_revenue",pull_row(t,prefix="Investment banking")),
                        ("consolidated_asset_management_revenue",pull_row(t,prefix="Asset management")),
                        ("consolidated_commissions_and_fees_revenue",pull_row(t,prefix="Commissions and fees"))]:
            if row:
                vv=rowvals(row)
                if vv: out[key]=vv[0]; refs[key]=f"SEC primary filing HTML table #{i} (zero-based), row: {row[0]}"
    return url,out,refs

def copy_existing():
    rows0={}
    if EXISTING.exists():
        for r in csv.DictReader(EXISTING.open()): rows0[r["quarter"]]=r
    return rows0

def write_output():
    index=filing_index(); existing=copy_existing(); filings={}; parsed={}
    expected=[]
    for y in range(2014,2027):
        for q in range(1,5):
            lab=f"{y} Q{q}"
            if lab<"2014 Q1" or (y==2026 and q>3): continue
            expected.append(lab)
    for lab in expected:
        if lab not in index: continue
        print("Fetching",lab,flush=True)
        url,vals,refs=parse_filing(index[lab]); filings[lab]=(url,vals,refs,index[lab]); parsed[lab]=vals
        time.sleep(.15)
    # For Q4, derive comparable quarter flows from annual 10-K less the Q1-Q3 flows, documenting every source.
    q4series=[k for k in SERIES if k!="wm_fee_based_client_assets" and k!="im_aum"]
    for lab,(url,vals,refs,item) in filings.items():
        if not lab.endswith("Q4"): continue
        y=int(lab[:4]); prior=[filings.get(f"{y} Q{q}") for q in (1,2,3)]
        if any(p is None for p in prior): continue
        for key in q4series:
            annual=vals.get(key)
            qvals=[p[1].get(key) for p in prior]
            if annual is not None and all(v is not None for v in qvals):
                vals[key]=annual-sum(qvals)
                refs[key]+="; Q4 derived as annual value less Q1-Q3; inputs: "+" | ".join([refs[key]]+[p[2][key] for p in prior])
    # Output wide: one row per quarter, with a value and provenance set for every series.
    basecols=["quarter","report_period","after_2024Q2","filing_url","filing_date","filing_accession"]
    cols=basecols
    for k in SERIES:
        cols += [f"{k}_value",f"{k}_unit",f"{k}_source_url",f"{k}_table_reference",f"{k}_first_public_date",f"{k}_document_type",f"{k}_restated_value",f"{k}_restated_source_url",f"{k}_restated_filing_date",f"{k}_restatement_status"]
    output=[]
    for lab in expected:
        if lab not in filings: continue
        url,vals,refs,item=filings[lab]; rec={"quarter":lab,"report_period":item["period"],"after_2024Q2":str(lab>"2024 Q2").upper(),"filing_url":url,"filing_date":item["filing_date"],"filing_accession":item["accession"]}
        for k,(unit,description) in SERIES.items():
            v=vals.get(k); source=url; ref=refs.get(k,""); date_=item["filing_date"]; dtype=f"SEC Form {item['form']}"
            # The existing extract has more complete fee-assets observations and metadata; preserve them exactly.
            if k=="wm_fee_based_client_assets":
                old=existing.get(lab,{})
                v=old.get("fee_based_client_assets_USD_bn") or None; unit="USD billion"
                source=old.get("fee_based_client_assets_USD_bn_source_url","") or url
                ref=old.get("fee_based_client_assets_USD_bn_table_reference","") or "Not found in existing extract"
                date_=old.get("filing_date","") or item["filing_date"]
                dtype="Existing fee_assets_data extract; source document type retained as filing/release but not independently audited"
            elif k=="wm_reported_fee_based_asset_fee_rate":
                old=existing.get(lab,{})
                v=old.get("advisory_fee_rate_bps") or None; unit="basis points, annualized"
                source=old.get("advisory_fee_rate_bps_source_url","") or url
                ref=old.get("advisory_fee_rate_bps_table_reference","") or "Not found in existing extract"
                date_=old.get("filing_date","") or item["filing_date"]
                dtype="Existing fee_assets_data extract; reported annualized fee rate, not a calculated yield; public vintage not independently audited"
            elif k=="wm_asset_management_revenue":
                old=existing.get(lab,{})
                if v is None and old.get("wm_asset_management_revenue_USD_mn"):
                    v=old["wm_asset_management_revenue_USD_mn"]; source=old.get("wm_asset_management_revenue_USD_mn_source_url",url); ref=old.get("wm_asset_management_revenue_USD_mn_table_reference",""); date_=old.get("filing_date",item["filing_date"]); dtype="Existing fee_assets_data extract; source document type retained as filing/release but not independently audited"
            elif k=="im_aum":
                old=existing.get(lab,{})
                if old.get("im_aum_USD_bn"):
                    v=old["im_aum_USD_bn"]; source=old.get("im_aum_USD_bn_source_url",url); ref=old.get("im_aum_USD_bn_table_reference",""); date_=old.get("filing_date",item["filing_date"]); dtype="Existing fee_assets_data extract; SEC filing/release vintage not independently audited"
            elif k=="im_asset_management_and_related_fees":
                old=existing.get(lab,{})
                if v is None and old.get("im_asset_management_revenue_USD_mn"):
                    v=old["im_asset_management_revenue_USD_mn"]; source=old.get("im_asset_management_revenue_USD_mn_source_url",url); ref=old.get("im_asset_management_revenue_USD_mn_table_reference",""); date_=old.get("filing_date",item["filing_date"]); dtype="Existing fee_assets_data extract; SEC filing/release vintage not independently audited"
            if v is not None and lab.endswith("Q4") and "Q4 derived as annual value" in ref:
                y=int(lab[:4]); source=" | ".join([url]+[filings[f"{y} Q{qq}"][0] for qq in (1,2,3)]); dtype="Derived Q4 from 10-K annual less Q1-Q3 10-Qs"
            # The filing date is a confirmed public-by date. First public date stays blank until the
            # quarter's earnings release/supplement is matched metric-by-metric; Q2 2014 proves that
            # a release can precede an updated 10-Q.
            rec.update({f"{k}_value":"" if v is None else v,f"{k}_unit":unit,f"{k}_source_url":source if v is not None else "",f"{k}_table_reference":ref if v is not None else "",f"{k}_first_public_date":"",f"{k}_document_type":dtype + "; first public release date not audited" if v is not None else "",f"{k}_restated_value":"",f"{k}_restated_source_url":"",f"{k}_restated_filing_date":"",f"{k}_restatement_status":"UNKNOWN" if v is not None else "UNVERIFIED / NOT FOUND"})
        output.append(rec)
    with OUT.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(output)
    print(f"Wrote {len(output)} rows to {OUT}")
    for k in SERIES:
        have=sum(bool(r[f"{k}_value"]) for r in output)
        qs=[r["quarter"] for r in output if r[f"{k}_value"]]
        print(f"{k}: {have}/{len(output)}; {qs[0] if qs else '-'} to {qs[-1] if qs else '-'}")

if __name__=="__main__": write_output()
