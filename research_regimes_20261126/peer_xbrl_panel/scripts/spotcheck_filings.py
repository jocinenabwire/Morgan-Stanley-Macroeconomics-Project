#!/usr/bin/env python3
"""Recheck selected companyfacts values against their SEC filing XBRL instances."""
import csv, io, json, re, time, urllib.request, zipfile, xml.etree.ElementTree as ET

BASE='/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project/research_regimes_20261126/peer_xbrl_panel'
PANEL=BASE+'/peer_revenue_quarterly.csv'
OUT=BASE+'/spot_checks.csv'
SAMPLES=[('MS','noninterest_revenue','2014Q1'),('MS','noninterest_expense','2019Q2'),('MS','compensation_and_benefits','2024Q4'),('GS','investment_banking_revenue','2024Q4'),('JPM','net_interest_income','2023Q1'),('JPM','brokerage_commissions','2020Q2'),('BAC','noninterest_revenue','2022Q3'),('C','trading_principal_revenue','2024Q1'),('SCHW','net_interest_income','2025Q1'),('SCHW','total_net_revenue','2026Q2')]
rows=list(csv.DictReader(open(PANEL,encoding='utf-8-sig')))
selected=[]
for bank,series,fq in SAMPLES:
 hit=[r for r in rows if r['bank']==bank and r['series']==series and r['fiscal_quarter']==fq and r['is_first_filing']=='1']
 if not hit: raise RuntimeError(f'missing sample {bank} {series} {fq}')
 selected.append(hit[0])

def request_bytes(url):
 req=urllib.request.Request(url,headers={'User-Agent':'research@example.org','Accept-Encoding':'identity'})
 with urllib.request.urlopen(req,timeout=60) as r: return r.read()
def get_zip(cik,acc):
 url=f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace("-","")}/{acc}-xbrl.zip'
 b=request_bytes(url)
 z=zipfile.ZipFile(io.BytesIO(b))
 name=next((n for n in z.namelist() if n.lower().endswith('.xml') and not any(x in n.lower() for x in ('_cal.xml','_def.xml','_lab.xml','_pre.xml'))),None)
 if name:return ET.fromstring(z.read(name)),url+'#'+name
 # Newer inline filings expose SEC's extracted XBRL instance as *_htm.xml beside the filing.
 index=json.loads(request_bytes(f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace("-","")}/index.json'))
 name=next((x['name'] for x in index['directory']['item'] if x['name'].lower().endswith('_htm.xml')),None)
 if not name: raise RuntimeError('no XBRL instance in '+url)
 xmlurl=f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace("-","")}/{name}'
 return ET.fromstring(request_bytes(xmlurl)),xmlurl
def local(tag):return tag.rsplit('}',1)[-1]
def facts_for(root,tag,start,end):
 contexts={}
 for e in root.iter():
  if local(e.tag)!='context':continue
  period=next((x for x in e if local(x.tag)=='period'),None)
  if period is None:continue
  s=next((x.text for x in period if local(x.tag)=='startDate'),None)
  en=next((x.text for x in period if local(x.tag)=='endDate'),None)
  dims=any(local(x.tag) in ('segment','scenario') for x in e)
  contexts[e.attrib.get('id')]=(s,en,dims)
 vals=[]
 for e in root.iter():
  if local(e.tag)!=tag:continue
  ctx=contexts.get(e.attrib.get('contextRef'))
  if not ctx or ctx[:2]!=(start,end) or ctx[2]:continue
  try:vals.append(float((e.text or '').replace(',','').strip()))
  except ValueError:continue
 return vals
def get_windows(fq):
 y=int(fq[:4]);q=int(fq[-1]);end=f'{y}-{q*3:02d}-'+{1:'31',2:'30',3:'30',4:'31'}[q]
 # calendar quarter ends need leap-safe values
 end={1:f'{y}-03-31',2:f'{y}-06-30',3:f'{y}-09-30',4:f'{y}-12-31'}[q]
 start={1:f'{y}-01-01',2:f'{y}-04-01',3:f'{y}-07-01',4:f'{y}-10-01'}[q]
 return start,end

results=[]
for row in selected:
 if row['method']=='direct_quarter':
  root,url=get_zip(row['cik'],row['accession'])
  start,end=get_windows(row['fiscal_quarter'])
  matches=facts_for(root,row['tag'],start,end)
  want=float(row['value'])
  matching=[x for x in matches if abs(x-want)<=max(1,abs(want)*1e-10)]
  status='MATCH' if matching else ('NO_MATCHING_FACT' if not matches else 'VALUE_MISMATCH')
  results.append({'bank':row['bank'],'series':row['series'],'fiscal_quarter':row['fiscal_quarter'],'tag':row['tag'],'check_type':'direct quarter fact','panel_value_usd':want,'filing_fact_value_usd':'|'.join(str(x) for x in matches),'result':status,'accession':row['accession'],'filed':row['filed'],'filing_xbrl_url':url,'note':'Primary SEC filing XBRL instance; unsegmented exact-quarter context'})
 else:
  # Q4: independently verify both FY and 9M source facts that the panel subtracts.
  annual_root,annual_url=get_zip(row['cik'],row['accession'])
  prior_root,prior_url=get_zip(row['cik'],row['input_accession_prior'])
  y=int(row['fiscal_quarter'][:4]);annual_start=f'{y}-01-01';annual_end=f'{y}-12-31';ytd_end=f'{y}-09-30'
  ann=facts_for(annual_root,row['tag'],annual_start,annual_end)
  ytd=facts_for(prior_root,row['tag'],annual_start,ytd_end)
  want=float(row['value'])
  derived=[a-b for a in ann for b in ytd]
  ok=any(abs(v-want)<=max(1,abs(want)*1e-10) for v in derived)
  results.append({'bank':row['bank'],'series':row['series'],'fiscal_quarter':row['fiscal_quarter'],'tag':row['tag'],'check_type':'FY minus 9M source facts','panel_value_usd':want,'filing_fact_value_usd':f'FY={ann}; 9M={ytd}; diff={derived}','result':'MATCH' if ok else 'VALUE_MISMATCH','accession':row['accession'],'filed':row['filed'],'filing_xbrl_url':annual_url+' | '+prior_url,'note':'Q4 derived value matched against FY fact in 10-K less 9M fact in earlier 10-Q'})
 time.sleep(.12)
with open(OUT,'w',newline='',encoding='utf-8') as f:
 fields=['bank','series','fiscal_quarter','tag','check_type','panel_value_usd','filing_fact_value_usd','result','accession','filed','filing_xbrl_url','note'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(results)
print('spot checks',len(results),'matches',sum(r['result']=='MATCH' for r in results),'results',[(r['bank'],r['series'],r['fiscal_quarter'],r['result']) for r in results])
