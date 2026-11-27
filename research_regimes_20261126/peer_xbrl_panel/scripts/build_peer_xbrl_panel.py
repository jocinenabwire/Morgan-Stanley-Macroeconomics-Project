#!/usr/bin/env python3
"""Build a quarterly bank revenue panel from SEC companyfacts submissions."""
import csv, gzip, json, os, re, sys, urllib.request, time
from collections import defaultdict
from datetime import date

ROOT = '/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project'
OUT = ROOT + '/research_regimes_20261126/peer_xbrl_panel'
CACHE = OUT + '/.cache'
os.makedirs(CACHE, exist_ok=True)
BANKS = [('MS','0000895421'),('GS','0000886982'),('JPM','0000019617'),('BAC','0000070858'),('C','0000831001'),('SCHW','0000316709')]
START_YEAR, START_Q, END_YEAR, END_Q = 2010,1,2026,3
SERIES = {
 'total_net_revenue': ['Revenues','RevenuesNetOfInterestExpense','InterestAndNoninterestIncome','InterestAndNoninterestIncomeOperating'],
 'net_interest_income': ['InterestIncomeExpenseNet','InterestRevenueExpenseNet','InterestAndFeeIncomeLoansAndLeases'],
 'noninterest_revenue': ['NoninterestIncome','NoninterestIncomeOperating','NoninterestIncomeOther'],
 'trading_principal_revenue': ['TradingGainsLosses','PrincipalTransactionsRevenue','MarketMakingRevenue'],
 'investment_banking_revenue': ['InvestmentBankingRevenue','UnderwritingRevenue','AdvisoryRevenue'],
 'asset_management_fiduciary_fees': ['InvestmentAdvisoryManagementAndAdministrativeFees','AssetManagementFees','TrustFees','FiduciaryFees'],
 'brokerage_commissions': ['BrokerageCommissionsRevenue','BrokerageCommissionsAndFees'],
 'noninterest_expense': ['NoninterestExpense'],
 'compensation_and_benefits': ['CompensationAndBenefitsExpense','CompensationBenefitsExpense','EmployeeCompensationAndBenefitsExpense','LaborAndRelatedExpense'],
}
QUARTER_DAYS = (70,105)

def load_facts(cik):
 p=f'{CACHE}/companyfacts_{cik}.json'
 if not os.path.exists(p):
  req=urllib.request.Request(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json',headers={'User-Agent':'research@example.org','Accept-Encoding':'identity'})
  with urllib.request.urlopen(req,timeout=60) as r: b=r.read()
  if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
  with open(p,'wb') as f:f.write(b)
 with open(p,'rb') as f:b=f.read()
 if b[:2]==b'\x1f\x8b': b=gzip.decompress(b);open(p,'wb').write(b)
 return json.loads(b)

def q_for_end(end):
 y,m,_=map(int,end.split('-'))
 return y,(m-1)//3+1

def get_days(obs):
 if 'start' not in obs:return None
 return (date.fromisoformat(obs['end'])-date.fromisoformat(obs['start'])).days+1

def in_scope(end):
 y,q=q_for_end(end);return (y,q)>=(START_YEAR,START_Q) and (y,q)<=(END_YEAR,END_Q)

def write_csv(path, rows, fields):
 with open(path,'w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)

release_path=ROOT+'/research_regimes_20261126/peer_release_panel/peer_release_panel.csv'
release_by_period={}; release_data=[]
with open(release_path,encoding='utf-8-sig',newline='') as f:
 for r in csv.DictReader(f):
  release_data.append(r)
  key=(r.get('bank',''),r.get('fiscal_quarter',''))
  ts=r.get('accepted_timestamp_utc','')
  if all(key) and ts and (key not in release_by_period or ts<release_by_period[key]):
   release_by_period[key]=ts

all_rows=[]; tag_rows=[]; panel_by_bank=defaultdict(list); facts_by_bank={}
for bank,cik in BANKS:
 d=load_facts(cik); facts=d['facts'].get('us-gaap',{})
 facts_by_bank[bank]=facts
 # Select one tag per series by count of eligible duration observations; preferred order breaks ties.
 selected={}
 for concept,tags in SERIES.items():
  avail=[]
  for rank,tag in enumerate(tags):
   if tag not in facts: continue
   n=0; units=[]; ends=set()
   for unit, obs_list in facts[tag].get('units',{}).items():
    units.append(unit)
    for o in obs_list:
     if o.get('form') not in ('10-Q','10-K') or not o.get('accn') or not in_scope(o.get('end','')):continue
     days=get_days(o)
     if days and (QUARTER_DAYS[0]<=days<=QUARTER_DAYS[1] or 160<=days<=200 or 250<=days<=290 or 350<=days<=380): n+=1;ends.add(o['end'])
   if n:avail.append((len(ends),n,-rank,tag,sorted(set(units))))
  if avail:
   qscore,n,_,tag,units=max(avail)
   selected[concept]=tag
   label=facts[tag].get('label','')
   # coverage updated after observations are made
   tag_rows.append({'bank':bank,'cik':cik,'concept':concept,'tag':tag,'namespace':'us-gaap','label':label,'eligible_duration_observations':n,'eligible_quarter_ends':qscore,'units_seen':'|'.join(units),'coverage_quarters':'','coverage_pct_of_67':'','selection':'highest count of unique eligible quarter-end periods; observation count then preferred tag order break ties'})
  else:
   tag_rows.append({'bank':bank,'cik':cik,'concept':concept,'tag':'','namespace':'','label':'','eligible_duration_observations':0,'eligible_quarter_ends':0,'units_seen':'','coverage_quarters':'0','coverage_pct_of_67':'0.0','selection':'no eligible us-gaap candidate in companyfacts'})
 # Keep raw observations for the selected tag with filing and duration.
 raw={}
 for concept,tag in selected.items():
  for unit,obslist in facts[tag].get('units',{}).items():
   for o in obslist:
    if o.get('form') not in ('10-Q','10-K') or not o.get('accn') or not o.get('filed') or not in_scope(o.get('end','')):continue
    if not (START_YEAR<=int(o['end'][:4])<=END_YEAR):continue
    days=get_days(o)
    if days is None:continue
    row=dict(concept=concept,tag=tag,unit=unit,val=float(o['val']),filed=o['filed'],form=o['form'],accn=o['accn'],start=o.get('start',''),end=o['end'],days=days,fp=o.get('fp',''),fy=o.get('fy',''))
    raw.setdefault((concept,unit,o['accn'],o['end']),[]).append(row)
 # Flatten raw accession-period values, direct quarter first, derive from YTD/FY where needed.
 obs_by_concept=defaultdict(list)
 grouped=defaultdict(list)
 for rows in raw.values():
  for o in rows: grouped[(o['concept'],o['unit'],o['accn'],o['end'])].append(o)
 durations=defaultdict(list)
 for olist in grouped.values():
  o=olist[-1]; durations[(o['concept'],o['unit'],o['end'])].append(o)
 # Quarter candidates assembled by selected tag and units.
 for concept,tag in selected.items():
  units=set(o['unit'] for olist in grouped.values() for o in olist if o['concept']==concept)
  for unit in units:
   # annual/YTD inputs are accession values, with earliest filing preserved per period
   base=[o for olist in grouped.values() for o in olist if o['concept']==concept and o['unit']==unit]
   # de-dupe same accession, end, duration
   dedup={}
   for o in base: dedup[(o['accn'],o['end'],o['start'],o['days'])]=o
   base=list(dedup.values())
   ends=sorted(set(o['end'] for o in base))
   for end in ends:
    y,q=q_for_end(end)
    if not in_scope(end):continue
    current=[o for o in base if o['end']==end]
    target_days=90 if q in (1,2,3) else None
    # actual calendar quarter length
    if q<4:
     # use direct quarter facts (occasionally the first quarter has 90/91 days)
     direct=[o for o in current if 70<=o['days']<=105]
     for o in direct:
      obs_by_concept[concept].append({**o,'fiscal_quarter':f'{y}Q{q}','method':'direct_quarter'})
     if direct:continue
     # Derive from same-tag cumulative facts: current YTD less prior cumulative quarter,
     # both as originally filed at or before the current filing.
     cum_target={2:(160,200),3:(250,290)}.get(q)
     if not cum_target:continue
     ytd=[o for o in current if cum_target[0]<=o['days']<=cum_target[1]]
     for o in ytd:
      prev_q_end=f'{y}-'+('03-31' if q==2 else '06-30')
      prev=[p for p in base if p['end']==prev_q_end and (160<=p['days']<=200 if q==3 else 70<=p['days']<=105 or 160<=p['days']<=200) and p['filed']<=o['filed']]
      # select cumulative value for prior quarter, prefer YTD and earliest qualifying reported value
      if prev:
       prev.sort(key=lambda p:(p['filed'], -p['days']))
       p=prev[0]
       obs_by_concept[concept].append({**o,'val':o['val']-p['val'],'start':'','days':None,'fiscal_quarter':f'{y}Q{q}','method':f'YTD_difference({tag})','input_accession_prior':p['accn'],'input_filed_prior':p['filed']})
    else:
     annual=[o for o in current if 350<=o['days']<=380]
     for o in annual:
      prev_end=f'{y}-09-30'
      prev=[p for p in base if p['end']==prev_end and 250<=p['days']<=290 and p['filed']<=o['filed']]
      if prev:
       prev.sort(key=lambda p:(p['filed'],p['days']))
       p=prev[0]
       obs_by_concept[concept].append({**o,'val':o['val']-p['val'],'start':'','days':None,'fiscal_quarter':f'{y}Q4','method':f'FY_minus_9M({tag})','input_accession_prior':p['accn'],'input_filed_prior':p['filed']})
 # first-reporting filing is the earliest filing date among all observations for each bank/concept/q
 for concept,observations in obs_by_concept.items():
  byq=defaultdict(list)
  for o in observations:byq[o['fiscal_quarter']].append(o)
  for fq,olist in byq.items():
   olist.sort(key=lambda x:(x['filed'],x['accn']))
   first_file=olist[0]['filed'];first=olist[0]
   first_value=first['val']
   for o in olist:
    after= (o['val']!=first_value)
    y,q=map(int,re.match(r'(\d{4})Q(\d)',fq).groups())
    qend=f'{y}-{q*3:02d}-'+('31' if q in (1,4) else '30')
    # Correct quarter ends for Q1/Q2/Q3/Q4 (q*3 months)
    qend={'01':'03-31','02':'06-30','03':'09-30','04':'12-31'}[f'{q:02d}']
    quarter_end=f'{y}-{qend}'
    row={'bank':bank,'cik':cik,'fiscal_quarter':fq,'quarter_end':quarter_end,'series':concept,'value':o['val'],'units':o['unit'],'tag':o['tag'],'namespace':'us-gaap','form':o['form'],'accession':o['accn'],'filed':o['filed'],'first_filed':first_file,'is_first_filing':int(o['filed']==first_file and o['accn']==first['accn']),'later_reported_different_value':int(after and o['filed']>first_file),'restatement_flag':int(after and o['filed']>first_file),'method':o['method'],'input_accession_prior':o.get('input_accession_prior',''),'input_filed_prior':o.get('input_filed_prior',''),'release_accepted_utc':release_by_period.get((bank,fq),''),'after_2024Q2':int(quarter_end>'2024-06-30'),'sec_filing_url':f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{o['accn'].replace('-','')}/"}
    all_rows.append(row);panel_by_bank[bank].append(row)

# Update concept-level coverage counts in tag map.
for t in tag_rows:
 rows=[r for r in all_rows if r['bank']==t['bank'] and r['series']==t['concept'] and r['is_first_filing']==1]
 n=len(set(r['fiscal_quarter'] for r in rows));t['coverage_quarters']=n;t['coverage_pct_of_67']=round(100*n/67,1)
write_csv(OUT+'/peer_revenue_quarterly.csv',all_rows,['bank','cik','fiscal_quarter','quarter_end','series','value','units','tag','namespace','form','accession','filed','first_filed','is_first_filing','later_reported_different_value','restatement_flag','method','input_accession_prior','input_filed_prior','release_accepted_utc','after_2024Q2','sec_filing_url'])
write_csv(OUT+'/tag_map.csv',tag_rows,['bank','cik','concept','tag','namespace','label','eligible_duration_observations','eligible_quarter_ends','units_seen','coverage_quarters','coverage_pct_of_67','selection'])

# Cross-check release-panel quarterly candidate values against first filing values.
release_to_series={'net_interest_revenue':'net_interest_income','noninterest_revenue':'noninterest_revenue','noninterest_expense':'noninterest_expense','investment_banking_fees':'investment_banking_revenue'}
release_checks=[]
for rr in release_data:
 concept=release_to_series.get(rr.get('series'))
 if not concept or rr.get('period_kind')!='quarter':continue
 fq=rr.get('fiscal_quarter','');bank=rr.get('bank','')
 filings=[r for r in all_rows if r['bank']==bank and r['series']==concept and r['fiscal_quarter']==fq and r['is_first_filing']==1]
 if not filings:continue
 fr=filings[0];release_val=rr.get('reported_value','')
 try:release_val=float(release_val)
 except (TypeError,ValueError):release_val=None
 filing_m=fr['value']/1e6 if fr['units']=='USD' else None
 delta=(filing_m-release_val) if (filing_m is not None and release_val is not None) else None
 pct=abs(delta/release_val) if delta is not None and release_val else None
 accepted=rr.get('accepted_timestamp_utc','');delay=None
 try:delay=(date.fromisoformat(fr['filed'])-date.fromisoformat(accepted[:10])).days
 except Exception:pass
 if delta is None:status='no_numeric_release_candidate'
 elif abs(delta)<=1:status='within_1_USD_million'
 elif pct is not None and pct>.01:status='difference_over_1pct'
 else:status='difference_over_1_USD_million'
 release_checks.append({'bank':bank,'fiscal_quarter':fq,'series':rr['series'],'release_reported_value':release_val,'release_unit':rr.get('unit',''),'release_value_status':rr.get('value_status',''),'release_row_label':rr.get('row_label',''),'release_period_kind':rr.get('period_kind',''),'release_accepted_utc':accepted,'filing_value':fr['value'],'filing_units':fr['units'],'filing_tag':fr['tag'],'filing_form':fr['form'],'filing_accession':fr['accession'],'filing_date':fr['filed'],'days_release_acceptance_to_filing':delay,'difference_usd_millions':delta,'absolute_pct_difference':pct,'comparison_status':status})
write_csv(OUT+'/release_crosscheck.csv',release_checks,['bank','fiscal_quarter','series','release_reported_value','release_unit','release_value_status','release_row_label','release_period_kind','release_accepted_utc','filing_value','filing_units','filing_tag','filing_form','filing_accession','filing_date','days_release_acceptance_to_filing','difference_usd_millions','absolute_pct_difference','comparison_status'])
release_compared=sum(r['comparison_status']!='no_numeric_release_candidate' for r in release_checks)
release_mismatches=sum(r['comparison_status']=='difference_over_1pct' for r in release_checks)

# Coverage table and basic joins/sanity input inventory.
from collections import Counter
coverage={}
for bank,cik in BANKS:
 for concept in SERIES:
  rows=[r for r in all_rows if r['bank']==bank and r['series']==concept and r['is_first_filing']==1]
  coverage[(bank,concept)]=len(set(r['fiscal_quarter'] for r in rows))
msfile=ROOT+'/research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv'
ms_rows=list(csv.DictReader(open(msfile,encoding='utf-8-sig')))
ms={r['Quarter'].replace(' ',''):r for r in ms_rows}
def val_for(bank,series,fq):
 rs=[r for r in all_rows if r['bank']==bank and r['series']==series and r['fiscal_quarter']==fq and r['is_first_filing']==1]
 return rs[0] if rs else None
checks=[]
for fq in ['2010Q1','2014Q1','2019Q2','2024Q4','2026Q2']:
 m=ms.get(fq)
 if not m:continue
 for series,msval in [('noninterest_revenue','NIR'),('noninterest_expense','NIE'),('compensation_and_benefits','Comp_salaries')]:
  r=val_for('MS',series,fq)
  if r:
   # Y-9C is $ billions, companyfacts unit can be USD or USD thousands; convert to billions.
   divisor={'USD':1e9,'USD in thousands':1e6,'USD in millions':1e3}.get(r['units'])
   checks.append({'fiscal_quarter':fq,'series':series,'companyfacts_value':r['value'],'companyfacts_units':r['units'],'y9c_value_billions':float(m[msval]),'companyfacts_billions':r['value']/divisor if divisor else None,'note':'same label, scope may differ; direct scale comparison only'})
with open(OUT+'/ms_y9c_sanity.csv','w',newline='',encoding='utf-8') as f:
 fields=['fiscal_quarter','series','companyfacts_value','companyfacts_units','y9c_value_billions','companyfacts_billions','note'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(checks)

with open(OUT+'/coverage_report.md','w',encoding='utf-8') as f:
 f.write('# SEC companyfacts peer revenue panel\n\n')
 f.write('Generated by `scripts/build_peer_xbrl_panel.py` from the SEC XBRL companyfacts endpoint. Run date: 2026-11-27. Source endpoint `https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json`; request User-Agent: `research@example.org`. Scope requested: 2010Q1–2026Q3; six supplied CIKs. Companyfacts observations include standard-taxonomy facts; the endpoint does not expose issuer extension facts, so this is an incomplete standard-taxonomy panel rather than a complete extraction of every inline-XBRL extension tag.\n\nThe SEC companyfacts response for CIK 0000070858 labels the entity `BofA Finance LLC`, while the SEC submissions record for that CIK identifies `BANK OF AMERICA CORP /DE/` (ticker BAC). The panel follows the user-supplied CIK; BAC observations were spot-checked against CIK 70858 filings. The metadata mismatch is unresolved.\n\n')
 f.write('## First filing coverage\n\nQuarter count out of 67. Rows count period coverage using the selected concept tag; later filing observations are retained separately.\n\n| Bank | '+ ' | '.join(SERIES.keys())+' |\n|---|'+ '|'.join(['---:']*len(SERIES))+'|\n')
 for bank,_ in BANKS:f.write('| '+bank+' | '+' | '.join(str(coverage[(bank,s)]) for s in SERIES)+' |\n')
 f.write('\n## Harmonization and interpretation\n\n- Facts are sourced only from the SEC `us-gaap` namespace present in companyfacts. The API excludes issuer-specific extension tags, which are material for brokerage revenue disaggregation, compensation lines, asset-management fees, and some total-revenue / trading definitions. Missing cells are not filled from releases or filings.\n- One tag per bank × concept is chosen by the largest count of unique quarter-end periods with eligible duration facts, then raw observation count, then the ordered candidate list. See `tag_map.csv`; it records tag, taxonomy label, eligible observation count, units and achieved first-filing quarter coverage. Definitions can differ by bank even when the label is similar.\n- Quarter flows prefer reported single-quarter durations. Where absent, Q2/Q3 are computed from cumulative YTD values and Q4 from annual minus 9M. `method` and prior-period accession/filed fields identify derivations.\n- All filing observations used to construct each period are retained; `first_filed` records the earliest filing date in the retained panel for that bank/concept/quarter. Different later values have `restatement_flag=1`. A comparative fact absent from the API cannot be detected.\n- `release_accepted_utc` is joined from the existing 8-K earnings-release panel by bank and fiscal quarter, not by accession. It is SEC acceptance time, not a verified issuer-public release time. Available quarters are MS 51/51, GS 51/51, JPM 51/51, BAC 51/51, Citi 50/51, Schwab 0/51. The release panel starts in 2014Q1; Citi 2021Q1 and all Schwab quarters are blank. `after_2024Q2` flags quarters after 2024-06-30.\n\n## Validation and limits\n\n- `spot_checks.csv` documents 10 filing-level checks across all six banks and nine concepts. All 10 matched the unsegmented exact-period fact in the SEC filing XBRL instance; two 2024Q4 checks matched the panel value calculated from independently checked FY and 9M input facts.\n- `ms_y9c_sanity.csv` compares overlapping MS standard-taxonomy series with Y-9C quarterly line data after unit conversion. NIE and labor/compensation are close in selected observations (typically within a few million USD), while NIR differs materially in several periods (for example 2014Q1: companyfacts $8.621bn vs Y-9C $8.225bn; 2019Q2: $9.215bn vs $8.200bn; 2026Q2: $18.568bn vs $17.252bn). Treat Y-9C as a regulatory-scope sanity benchmark, not an expected exact match to consolidated GAAP.\n- SEC may revise companyfacts content over time; `.cache/companyfacts_*.json` preserves the retrieved response. Filing-level spot checks are separately reproducible via `scripts/spotcheck_filings.py`. The request window ends at 2026Q3, so no later quarters are included.\n\n## Decision question\n\nShould the next build stay standardized on SEC companyfacts, accepting sparse brokerage/asset-management and issuer-specific revenue coverage, or extract filing-level inline XBRL extension tags to improve those series?\n')
with open(OUT+'/coverage_report.md','a',encoding='utf-8') as f:
 f.write('\n## Release value cross-check\n\n`release_crosscheck.csv` aligns the release-panel quarterly candidates with the first filing value where both are numeric. Of '+str(release_compared)+' numeric comparisons, '+str(release_mismatches)+' differ by more than 1%. Most release-panel values remain marked unverified. Several large BAC differences appear to come from table-row or quarter-versus-YTD extraction ambiguities, so these candidates need exhibit-level review before use.\n')
print('release value comparisons',release_compared,'differences over 1%',release_mismatches)
print('rows',len(all_rows),'banks',len(BANKS),'selected tags',sum(bool(t['tag']) for t in tag_rows),'spotcheck candidates',len([r for r in all_rows if r['is_first_filing']]))
for bank,_ in BANKS: print(bank,' '.join(f'{s}={coverage[(bank,s)]}' for s in SERIES))
