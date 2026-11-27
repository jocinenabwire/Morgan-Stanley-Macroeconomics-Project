#!/usr/bin/env python3
"""Fill missing Investment Management ending AUM from primary filing roll-forwards."""
import csv, importlib.util, time
from pathlib import Path
BASE=Path(__file__).resolve().parent
CSV=BASE/'fee_bridge_inputs_quarterly.csv'
spec=importlib.util.spec_from_file_location('extract_fee_bridge',BASE/'extract_fee_bridge.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

def main():
    rows=list(csv.DictReader(CSV.open())); ix=module.filing_index(); filled=0
    for r in rows:
        if r.get('im_aum_value'): continue
        item=ix.get(r['quarter'])
        if not item: continue
        print('Checking AUM',r['quarter'],flush=True)
        url,vals,refs=module.parse_filing(item)
        if vals.get('im_aum') is not None:
            k='im_aum'; r[k+'_value']=vals[k]; r[k+'_unit']='USD billion'; r[k+'_source_url']=url
            r[k+'_table_reference']=refs[k]; r[k+'_first_public_date']=''
            r[k+'_document_type']=f"SEC Form {item['form']}; first public release date not audited"
            r[k+'_restated_value']=''; r[k+'_restated_source_url']=''; r[k+'_restated_filing_date']=''; r[k+'_restatement_status']='UNKNOWN'; filled+=1
        time.sleep(.1)
    with CSV.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('Added',filled,'AUM values')
if __name__=='__main__': main()
