"""D00 step 1: MS Y-9C training labels 2009Q1-2024Q2 (label-period gated).
Inputs (read-only):
  data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv  (USD thousands; Date-keyed; all 62 rows are in-period)
  research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv (mixed period: gated on Quarter field)
Outputs: data/ms/ms_y9c_training.csv, data/ms/logs/01_reconcile.txt
"""
import csv, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from gate_util import stream_rows, qkey
ROOT = '/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project'
OUT = os.path.join(ROOT, 'research_regimes_20261126/mgmt_hypotheses/data/ms')
os.makedirs(os.path.join(OUT, 'logs'), exist_ok=True)
log = []

def qlabel(k):
    return f"{k[0]} Q{k[1]}"

# --- training outcome file (thousands) ---
tr = {}
with open(os.path.join(ROOT, 'data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv'), newline='', encoding='utf-8') as f:
    r = csv.reader(f); h = next(r)
    for row in r:
        k = qkey(row[0])
        if k is None or not ((2009, 1) <= k <= (2024, 2)):
            continue
        d = dict(zip(h, row))
        tr[k] = {
            'II': int(d['Total interest income']) / 1e6,
            'IE': int(d['Total interest expense']) / 1e6,
            'NIR': int(d['Total noninterest income']) / 1e6,
            'NIE': int(d['Total noninterest expense']) / 1e6,
            'NII': int(d['Net interest income']) / 1e6,
            'PPNR': int(d['PPNR']) / 1e6,
        }

# --- lines file (USD bn), gated on leading Quarter field ---
ln = {}
path_l = os.path.join(ROOT, 'research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv')
rows = stream_rows(path_l)
hdr = next(rows)[1]
ix = {c: i for i, c in enumerate(hdr)}
need = ['II', 'IE', 'NIR', 'NIE', 'NII', 'PPNR', 'Comp_salaries', 'NIR_trading_A220', 'NIR_IB_advisory_AM_C888', 'Total_assets_pit']
for ln_no, row in rows:
    k = qkey(row[ix['Quarter']])
    ln[k] = {c: float(row[ix[c]]) if row[ix[c]] not in ('', 'NA') else None for c in need}
    ln[k]['_line'] = ln_no
log.append(f"lines file: in-range rows parsed = {len(ln)}; out-of-range leading-field rows skipped (no payload parsed) = {stream_rows.last_skipped}")

keys = sorted(tr)
assert len(keys) == 62, len(keys)
# 62 consecutive quarters
def idx(k): return k[0] * 4 + k[1] - 1
assert [idx(k) for k in keys] == list(range(idx(keys[0]), idx(keys[0]) + 62)), 'not consecutive'
log.append(f"training rows = {len(keys)}, first={qlabel(keys[0])}, last={qlabel(keys[-1])}, consecutive=True")

assert set(keys) <= set(ln), 'lines file missing label quarters'
maxdiff = {}
bad = []
for k in keys:
    for c in ['II', 'IE', 'NIR', 'NIE', 'NII', 'PPNR']:
        dlt = abs(tr[k][c] - ln[k][c])
        maxdiff[c] = max(maxdiff.get(c, 0), dlt)
        if dlt > 0.001 + 1e-9:
            bad.append((qlabel(k), c, tr[k][c], ln[k][c], dlt))
    # identities on the training source
    t = tr[k]
    e1 = abs(t['II'] - t['IE'] - t['NII'])
    e2 = abs(t['II'] - t['IE'] + t['NIR'] - t['NIE'] - t['PPNR'])
    if e1 > 0.001 + 1e-9 or e2 > 0.001 + 1e-9:
        bad.append((qlabel(k), 'identity', e1, e2, None))
log.append("max abs diff training-vs-lines (USD bn): " + ", ".join(f"{c}={v:.6f}" for c, v in maxdiff.items()))
log.append(f"reconciliation failures (>0.001bn or identity breaks): {len(bad)}")
for b in bad:
    log.append("  FAIL " + str(b))

out = os.path.join(OUT, 'ms_y9c_training.csv')
cols = ['quarter', 'date', 'II', 'IE', 'NIR', 'NIE', 'NII', 'PPNR', 'Comp_salaries', 'NIR_trading_A220',
        'NIR_IB_advisory_AM_C888', 'Total_assets_pit', 'label_vintage', 'recon_status_II_IE_NIR_NIE_NII_PPNR']
# quarter-end date from training file
dates = {}
with open(os.path.join(ROOT, 'data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv'), newline='', encoding='utf-8') as f:
    rr = csv.reader(f); next(rr)
    for row in rr:
        k = qkey(row[0])
        if k and (2009, 1) <= k <= (2024, 2):
            dates[k] = row[0]
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(cols)
    for k in keys:
        L = ln[k]
        w.writerow([qlabel(k), dates[k], f"{tr[k]['II']:.6f}", f"{tr[k]['IE']:.6f}", f"{tr[k]['NIR']:.6f}",
                    f"{tr[k]['NIE']:.6f}", f"{tr[k]['NII']:.6f}", f"{tr[k]['PPNR']:.6f}",
                    L['Comp_salaries'], L['NIR_trading_A220'], L['NIR_IB_advisory_AM_C888'], L['Total_assets_pit'],
                    'saved_vintage_evaluation_label (train_y9c_outcomes_2009Q1_2024Q2.csv; lines file cross-checked; not verified against first-public vintage)',
                    'PASS' if all(abs(tr[k][c] - ln[k][c]) <= 0.001 + 1e-9 for c in ['II','IE','NIR','NIE','NII','PPNR']) else 'FAIL'])
log.append(f"wrote {out} rows={len(keys)}")
with open(os.path.join(OUT, 'logs', '01_reconcile.txt'), 'w', encoding='utf-8') as f:
    f.write("\n".join(log) + "\n")
print("\n".join(log))
