"""D00 step 6: can an accounting mapping carry an IS IB or WM fee revision into C888 / another Y-9C NIR line?
Inputs (record-gated, 2014Q1-2024Q2): fee_bridge_inputs_quarterly.csv (fr_y9c_bhckc888, SEC consolidated lines, IS IB, WM AM),
  data/ms/ms_y9c_training.csv (Y-9C NIR_IB_advisory_AM_C888 from the lines extract, USD bn).
Outputs: bridge_residuals.csv, bridge_check.md, logs/06_bridge.txt
"""
import csv, os, sys, statistics as st
sys.path.insert(0, os.path.dirname(__file__))
from gate_util import gated_records, qkey
ROOT = '/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project'
OUT = os.path.join(ROOT, 'research_regimes_20261126/mgmt_hypotheses/data/ms')
qlab = lambda k: f"{k[0]} Q{k[1]}"
recs = list(gated_records(os.path.join(ROOT, 'research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv')))
h = recs[0][1]; ix = {c: i for i, c in enumerate(h)}
def num(s):
    return float(s) if s not in ('', None) else None
sec = {}
for _, r in recs[1:]:
    k = qkey(r[0])
    sec[k] = {m: num(r[ix[f'{m}_value']]) for m in ['fr_y9c_bhckc888', 'consolidated_investment_banking_revenue',
                                                  'consolidated_asset_management_revenue', 'is_investment_banking_revenue',
                                                  'is_advisory_revenue', 'wm_asset_management_revenue']}
lab = {}
with open(os.path.join(OUT, 'ms_y9c_training.csv'), newline='', encoding='utf-8') as f:
    for r in csv.DictReader(f):
        lab[qkey(r['quarter'])] = r
rows = []
for k in sorted(sec):
    s = sec[k]
    c888_bn = s['fr_y9c_bhckc888'] / 1000 if s['fr_y9c_bhckc888'] is not None else None
    y9c_c888 = float(lab[k]['NIR_IB_advisory_AM_C888']) if k in lab and lab[k]['NIR_IB_advisory_AM_C888'] else None
    d_src = (c888_bn - y9c_c888) if (c888_bn is not None and y9c_c888 is not None) else None
    resid = (c888_bn - s['consolidated_investment_banking_revenue'] / 1000) if (c888_bn is not None and s['consolidated_investment_banking_revenue'] is not None) else None
    ratio = (resid / (s['consolidated_asset_management_revenue'] / 1000)) if (resid is not None and s['consolidated_asset_management_revenue']) else None
    is_share = (s['is_investment_banking_revenue'] / s['fr_y9c_bhckc888']) if (s['is_investment_banking_revenue'] and s['fr_y9c_bhckc888']) else None
    rows.append(dict(quarter=qlab(k), c888_fee_file_bn=c888_bn, c888_lines_extract_bn=y9c_c888, src_diff_bn=d_src,
                     consol_IB_SEC_bn=s['consolidated_investment_banking_revenue'] / 1000 if s['consolidated_investment_banking_revenue'] is not None else None,
                     residual_C888_minus_consolIB_bn=resid, consolAM_SEC_bn=(s['consolidated_asset_management_revenue'] / 1000) if s['consolidated_asset_management_revenue'] is not None else None,
                     residual_to_consolAM_ratio=ratio, IS_IB_share_of_C888=is_share,
                     perimeter_event={'2020 Q4': 'E*TRADE closed 2 Oct 2020', '2021 Q1': 'Eaton Vance closed 1 Mar 2021'}.get(qlab(k), '')))
with open(os.path.join(OUT, 'bridge_residuals.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader()
    for r in rows:
        w.writerow({kk: ('' if v is None else (f"{v:.4f}" if isinstance(v, float) else v)) for kk, v in r.items()})
srcd = [r['src_diff_bn'] for r in rows if r['src_diff_bn'] is not None]
rat = [(r['quarter'], r['residual_to_consolAM_ratio']) for r in rows if r['residual_to_consolAM_ratio'] is not None]
ok_ratio = [v for _, v in rat]
share = [r['IS_IB_share_of_C888'] for r in rows if r['IS_IB_share_of_C888'] is not None]
pre = [v for q, v in rat if q < '2020 Q4' and q >= '2014']
post = [v for q, v in rat if q >= '2021 Q1']
LOG = []
LOG.append(f"quarters in window: {len(rows)}; C888 fee-file vs lines extract: n={len(srcd)} max|diff|={max(abs(x) for x in srcd):.4f} bn (diff = source transcription check)")
LOG.append(f"residual C888 - consolidated SEC IB / consolidated SEC AM: n={len(ok_ratio)}, median={st.median(ok_ratio):.3f}, min={min(ok_ratio):.3f}, max={max(ok_ratio):.3f}")
LOG.append(f"  pre-2020Q4 median={st.median(pre):.3f} (n={len(pre)}); 2021Q1+ median={st.median(post):.3f} (n={len(post)})")
LOG.append(f"IS IB share of C888: min={min(share):.3f} max={max(share):.3f} (n={len(share)})")
LOG.append("  => the residual/AM ratio is an arithmetic relation, not an identified mapping: it mixes deal fees, IM fees and advisory; perimeter breaks shift the level.")
with open(os.path.join(OUT, 'logs', '06_bridge.txt'), 'w', encoding='utf-8') as f:
    f.write("\n".join(LOG) + "\n")
print("\n".join(LOG))
