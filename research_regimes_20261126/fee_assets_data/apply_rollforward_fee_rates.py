#!/usr/bin/env python3
"""Populate bps shown as the right-most column in older fee-asset roll-forwards."""
import csv,re,requests,importlib.util
from pathlib import Path
from bs4 import BeautifulSoup
base=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('extract',base/'extract_fee_assets.py')
ex=importlib.util.module_from_spec(spec);spec.loader.exec_module(ex)
p=base/'fee_based_assets_quarterly.csv'; rows=list(csv.DictReader(p.open(encoding='utf-8',newline='')))
s= requests.Session(); s.headers.update({'User-Agent':ex.UA,'Accept-Encoding':'gzip, deflate'})
for r in rows:
 ref=r.get('fee_based_inflows_USD_bn_table_reference','')
 if not ref or not r.get('source_url'): continue
 m=re.search(r'HTML table #(\d+)',ref)
 if not m: continue
 try:
  resp=s.get(r['source_url'],timeout=60);resp.raise_for_status()
  tab=BeautifulSoup(resp.content,'lxml').find_all('table')[int(m.group(1))]
  tx=ex.table_text(tab)
  if 'fee rate' not in tx: continue
  rr=ex.row_metrics(tab,'Total fee-based client assets',exact=True)
  if not rr: continue
  ns=ex.number_cells(rr[1:])
  if len(ns)<6: continue
  r['advisory_fee_rate_bps']=ns[-1][0]
  r['advisory_fee_rate_bps_unit']='basis points, reported quarterly-average fee rate'
  r['advisory_fee_rate_bps_table_reference']=ref
  r['advisory_fee_rate_bps_source_url']=r['source_url']
 except Exception as e:
  r['extraction_error']=(r.get('extraction_error','')+'; fee rate check: '+str(e)).strip('; ')
with p.open('w',encoding='utf-8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),extrasaction='ignore');w.writeheader();w.writerows(rows)
print('Applied older roll-forward fee-rate values from cited table rows')
