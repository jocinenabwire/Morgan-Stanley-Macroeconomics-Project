#!/usr/bin/env python3
"""Append FR Y-9C C888 and C888 less SEC consolidated investment-banking values.

Uses the repository's dated raw-source CSV. Y-9C income fields are year-to-date
USD thousands; this script converts them to standalone quarterly USD millions.
"""
import csv
from pathlib import Path

BASE=Path(__file__).resolve().parent
REPO=BASE.parents[1]
Y9C=REPO/'y9c_source'/'Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv'
CSV=BASE/'fee_bridge_inputs_quarterly.csv'

def add_fields(row,key,value,unit,url,ref,doc):
    row[f'{key}_value']=value
    row[f'{key}_unit']=unit
    row[f'{key}_source_url']=url
    row[f'{key}_table_reference']=ref
    row[f'{key}_first_public_date']=''
    row[f'{key}_document_type']=doc+'; public availability date not verified'
    row[f'{key}_restated_value']=''
    row[f'{key}_restated_source_url']=''
    row[f'{key}_restated_filing_date']=''
    row[f'{key}_restatement_status']='UNKNOWN'

def main():
    yrows=list(csv.DictReader(Y9C.open())); ym={r['ReportDate']:r for r in yrows}
    rows=list(csv.DictReader(CSV.open())); fields=list(rows[0])
    for key in ['fr_y9c_bhckc888','c888_less_consolidated_sec_investment_banking']:
        for suffix in ['value','unit','source_url','table_reference','first_public_date','document_type','restated_value','restated_source_url','restated_filing_date','restatement_status']:
            col=f'{key}_{suffix}'
            if col not in fields: fields.append(col)
    prior_ytd=None
    for r in rows:
        y9=ym.get(r['report_period'])
        if not y9 or not y9.get('BHCKC888'): continue
        raw=float(y9['BHCKC888'])
        # Q1 is standalone. Later quarters equal this YTD value less prior YTD in the same year.
        quarter=int(r['quarter'][-1]); ytd=raw/1000.0
        if quarter==1: flow=ytd
        else:
            prev=ym.get({'2':f"{r['report_period'][:4]}-03-31",'3':f"{r['report_period'][:4]}-06-30",'4':f"{r['report_period'][:4]}-09-30"}[str(quarter)])
            if not prev or not prev.get('BHCKC888'): continue
            flow=ytd-float(prev['BHCKC888'])/1000.0
        yurl=y9.get('SourceURL','')
        yref=f"FR Y-9C Schedule HI, item 5(d)(2), field BHCKC888; raw YTD USD thousands {raw:g}; converted to quarterly USD millions by same-year YTD difference"
        add_fields(r,'fr_y9c_bhckc888',flow,'USD million',yurl,yref,'FR Y-9C data download')
        sec=r.get('consolidated_investment_banking_revenue_value','')
        if sec:
            residual=flow-float(sec)
            sources=' | '.join([yurl,r.get('consolidated_investment_banking_revenue_source_url','')])
            rref=f"Derived: quarterly BHCKC888 minus SEC consolidated Investment banking; C888 source: {yref}; SEC row: {r.get('consolidated_investment_banking_revenue_table_reference','')}"
            add_fields(r,'c888_less_consolidated_sec_investment_banking',residual,'USD million',sources,rref,'Derived Y-9C less SEC filing values')
    with CSV.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    vals=[r for r in rows if r.get('fr_y9c_bhckc888_value')]
    print(f"Appended C888 and residual to {len(vals)}/{len(rows)} quarters")
    for r in vals:
        if r['quarter']=='2024 Q2':
            print('2024 Q2',r['fr_y9c_bhckc888_value'],r['c888_less_consolidated_sec_investment_banking_value'])

if __name__=='__main__': main()
