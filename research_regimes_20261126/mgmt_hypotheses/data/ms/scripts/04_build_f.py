"""D00 step 3: frozen F snapshots (forecast fields only; _A actuals used only for label reconciliation vs ms_y9c_training.csv).
Inputs (read-only):
  research_regimes_20261126/model_2024Q2/d_fee_bridge/s2_F_cells_180.csv   (origins 2017Q2-2022Q1 x leads 1-9)
  research_regimes_20261126/model_2024Q2/d_fee_bridge/s2_F_forecast_2024Q2.csv (2024Q2 origin path; target dates = scheduling metadata)
Outputs: f_train.csv, f_path_2024q2.csv, logs/04_f.txt
"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gate_util import qkey
ROOT = '/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project'
OUT = os.path.join(ROOT, 'research_regimes_20261126/mgmt_hypotheses/data/ms')
LOG = []
CELLS = 'research_regimes_20261126/model_2024Q2/d_fee_bridge/s2_F_cells_180.csv'
PATH = 'research_regimes_20261126/model_2024Q2/d_fee_bridge/s2_F_forecast_2024Q2.csv'
lab = {}
with open(os.path.join(OUT, 'ms_y9c_training.csv'), newline='', encoding='utf-8') as f:
    for r in csv.DictReader(f):
        lab[qkey(r['quarter'])] = r
def qk(s): return qkey(s)
qlab = lambda k: f"{k[0]} Q{k[1]}"

with open(os.path.join(ROOT, CELLS), newline='', encoding='utf-8') as f:
    rd = csv.DictReader(f)
    cells = list(rd)
origins = sorted({qk(r['Origin']) for r in cells})
targets = sorted({qk(r['Target']) for r in cells})
LOG.append(f"cells rows={len(cells)}; origins={len(origins)} {qlab(origins[0])}..{qlab(origins[-1])}; targets={len(targets)} {qlab(targets[0])}..{qlab(targets[-1])}")
assert len(cells) == 180 and len(origins) == 20 and len(targets) == 28
assert origins[0] == (2017, 2) and origins[-1] == (2022, 1)
assert max(targets) == (2024, 2)
keys = set()
for r in cells:
    kk = (qk(r['Origin']), qk(r['Target']), int(r['Lead']))
    assert kk not in keys; keys.add(kk)
    assert int(r['Lead']) == (qk(r['Target'])[0] - qk(r['Origin'])[0]) * 4 + qk(r['Target'])[1] - qk(r['Origin'])[1]
LOG.append("key origin,target,h unique (180); lead consistent with calendar gap: PASS")

rows_out = []
max_nii = max_ppnr = max_lab = 0.0
label_mismatch = []
for r in cells:
    o, t, h = qk(r['Origin']), qk(r['Target']), int(r['Lead'])
    II, IE, NIR, NIE = float(r['II']), float(r['IE']), float(r['NIR']), float(r['NIE'])
    NII = II - IE
    PPNR = II - IE + NIR - NIE
    ppnr_f = float(r['PPNR_F'])
    max_ppnr = max(max_ppnr, abs(ppnr_f - PPNR))
    max_nii = max(max_nii, abs(float(r['n_NII']) - NII))
    # actual reconciliation vs step-1 labels (training window only)
    L = lab[t]
    for fld, col in [('II_A', 'II'), ('IE_A', 'IE'), ('NIR_A', 'NIR'), ('NIE_A', 'NIE'), ('PPNR_A', 'PPNR')]:
        dv = abs(float(r[fld]) - float(L[col]))
        max_lab = max(max_lab, dv)
        if dv > 0.001 + 1e-9:
            label_mismatch.append((qlabel := qlab(t), fld, r[fld], L[col]))
    rows_out.append(dict(
        origin=qlab(o), origin_index=r['Origin_index'], target=qlab(t), target_index=r['Target_index'], h=h,
        target_year=r['Target_year'], II=f"{II:.12g}", IE=f"{IE:.12g}", NII=f"{NII:.12g}", NIR=f"{NIR:.12g}", NIE=f"{NIE:.12g}",
        PPNR_F=f"{ppnr_f:.12g}", PPNR_recomputed=f"{PPNR:.12g}", Share=r['Share'], Inflation_factor=r['Inflation_factor'],
        compact=r['compact'], n_NII=r['n_NII'], other=r['other'],
        label_II_IE_NIR_NIE_PPNR_vs_ms_y9c='PASS' if all(abs(float(r[a]) - float(lab[t][b])) <= 0.001 + 1e-9 for a, b in [('II_A','II'),('IE_A','IE'),('NIR_A','NIR'),('NIE_A','NIE'),('PPNR_A','PPNR')]) else 'FAIL',
        pseudo_real_time_label='F Q-replay pseudo-real-time (reporting-quarter); not real-time proof',
        source_file=CELLS))
LOG.append(f"max |n_NII - (II-IE)| = {max_nii:.3e}; max |PPNR_F - (II-IE+NIR-NIE)| = {max_ppnr:.3e} (tolerance 1e-9 USD bn)")
LOG.append(f"max |F actual - ms_y9c_training label| = {max_lab:.3e} USD bn (tolerance 0.001); label mismatches = {len(label_mismatch)} {label_mismatch[:5]}")
# keep the F actual columns out of forecast output; reconciliation stored in log
with open(os.path.join(OUT, 'f_train.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys())); w.writeheader(); w.writerows(sorted(rows_out, key=lambda x: (x['origin'], x['h'])))
LOG.append("f_train.csv rows=180 (forecast fields only; actual columns not exported)")

# 2024Q2 path (forecast fields only). Target dates are scheduling metadata; no outcomes exist in this file.
with open(os.path.join(ROOT, PATH), newline='', encoding='utf-8') as f:
    prd = list(csv.DictReader(f))
assert len(prd) == 9
path_rows = []
for r in prd:
    II, IE, NIR, NIE = float(r['II']), float(r['IE']), float(r['NIR']), float(r['NIE'])
    path_rows.append(dict(origin='2024 Q2', h=int(r['Lead']), target_scheduling_date=r['Target'], II=f"{II:.12g}", IE=f"{IE:.12g}",
                          NII=f"{II-IE:.12g}", NIR=f"{NIR:.12g}", NIE=f"{NIE:.12g}", PPNR_F=f"{II-IE+NIR-NIE:.12g}",
                          n_NII_file=r['n_NII'], nii_check=f"{abs(float(r['n_NII'])-(II-IE)):.3e}",
                          compact=r['compact'], other=r['other'], Share=r['Share'], Inflation_factor=r['Inflation_factor'],
                          label='2024Q2 frozen forecast path; previously used period for scoring; no outcome columns in source',
                          source_file=PATH))
with open(os.path.join(OUT, 'f_path_2024q2.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(path_rows[0].keys())); w.writeheader(); w.writerows(path_rows)
LOG.append(f"f_path_2024q2.csv rows=9; max |n_NII-(II-IE)| = {max(abs(float(r['n_NII'])-(float(r['II'])-float(r['IE']))) for r in prd):.3e}")
with open(os.path.join(OUT, 'logs', '04_f.txt'), 'w', encoding='utf-8') as f:
    f.write("\n".join(LOG) + "\n")
print("\n".join(LOG))
