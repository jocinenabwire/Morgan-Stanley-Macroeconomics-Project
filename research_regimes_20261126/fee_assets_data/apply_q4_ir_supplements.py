#!/usr/bin/env python3
"""Add fourth-quarter metrics only found in Morgan Stanley earnings releases.

The quarterly 10-K primary filing does not expose these quarterly flow/segment rows;
source and row references are recorded per series in the CSV.
"""
import csv
from pathlib import Path
p=Path(__file__).resolve().parent/'fee_based_assets_quarterly.csv'
rows=list(csv.DictReader(p.open(encoding='utf-8',newline='')))
byq={r['quarter']:r for r in rows}
sources={
 '2023 Q4':'https://www.morganstanley.com/about-us-ir/shareholder/4q2024.pdf',
 '2024 Q4':'https://www.morganstanley.com/about-us-ir/shareholder/4q2024.pdf',
 '2025 Q4':'https://www.morganstanley.com/about-us-ir/shareholder/4q2025.pdf',
}
metrics={
 'fee_based_asset_flows_USD_bn': {
  '2023 Q4':('41.6','Financial Summary table e1, Wealth Management row "Fee-based asset flows", 4Q 2023 comparative column'),
  '2024 Q4':('35.2','Financial Summary table e1, Wealth Management row "Fee-based asset flows", 4Q 2024 column'),
  '2025 Q4':('45.6','Financial Summary table e1, Wealth Management row "Fee-based asset flows", 4Q 2025 column'),
 },
 'wealth_management_net_new_assets_USD_bn': {
  '2023 Q4':('47.5','Financial Summary table e1, Wealth Management row "Net new assets", 4Q 2023 comparative column'),
  '2024 Q4':('56.5','Financial Summary table e1, Wealth Management row "Net new assets", 4Q 2024 column'),
  '2025 Q4':('122.3','Financial Summary table e1, Wealth Management row "Net new assets", 4Q 2025 column'),
 },
 'wm_asset_management_revenue_USD_mn': {
  '2023 Q4':('3556','Wealth Management quarterly revenue table e1, row "Asset management", 4Q 2023 comparative column'),
  '2024 Q4':('4417','Wealth Management quarterly revenue table e1, row "Asset management", 4Q 2024 column'),
  '2025 Q4':('5031','Wealth Management quarterly revenue table e1, row "Asset management", 4Q 2025 column'),
 },
 'im_asset_management_revenue_USD_mn': {
  '2023 Q4':('1403','Investment Management quarterly revenue table e2, row "Asset management and related fees", 4Q 2023 comparative column'),
  '2024 Q4':('1555','Investment Management quarterly revenue table e2, row "Asset management and related fees", 4Q 2024 column'),
  '2025 Q4':('1649','Investment Management quarterly revenue table e2, row "Asset management and related fees", 4Q 2025 column'),
 },
}
for metric, values in metrics.items():
 for q,(value,ref) in values.items():
  r=byq[q]
  r[metric]=value
  r[metric+'_source_url']=sources[q]
  r[metric+'_table_reference']=ref
  r[metric+'_unit']='USD billions' if metric.endswith('_USD_bn') else 'USD millions'
  note=r.get('restatement_note','')
  extra=f"Quarter-specific supplemental earnings-release row added; source vintage is the original Q4 release or next-year comparative. {ref}."
  r['restatement_note']=(note+'; '+extra).strip('; ')
with p.open('w',encoding='utf-8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),extrasaction='ignore');w.writeheader();w.writerows(rows)
print(f'Updated Q4 rows in {p}')
