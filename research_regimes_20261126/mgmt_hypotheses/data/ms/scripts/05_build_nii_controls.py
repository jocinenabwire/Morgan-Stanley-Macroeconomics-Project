"""D00 step 4: V10 and ensemble NII comparator rows on the 20x9 training grid (origins 2017Q2-2022Q1, targets <=2024Q2).
Gate: origin and target keys (columns 3 and 5) are tokenized first; only in-range keys are converted.
Source: research_regimes_20261126/var_interest/results/rolling_forecasts.csv (33,120 rows; 184 model/condition/bridge combos).
Selected: model in {V10, ensemble}, condition='published', bridge='frozen' (the only combos carrying these comparators).
Outputs: nii_controls_train.csv (forecast-only), logs/05_nii.txt
"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gate_util import qkey
ROOT = '/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project'
OUT = os.path.join(ROOT, 'research_regimes_20261126/mgmt_hypotheses/data/ms')
SRC = 'research_regimes_20261126/var_interest/results/rolling_forecasts.csv'
LOG = []
qlab = lambda k: f"{k[0]} Q{k[1]}"
def idx(k): return k[0] * 4 + k[1] - 1

lab = {}
with open(os.path.join(OUT, 'ms_y9c_training.csv'), newline='', encoding='utf-8') as f:
    for r in csv.DictReader(f):
        lab[qkey(r['quarter'])] = r

sel_rows = []
kept_key = 0
with open(os.path.join(ROOT, SRC), newline='', encoding='utf-8') as f:
    rd = csv.reader(f); h = next(rd); ix = {c: i for i, c in enumerate(h)}
    for ln_no, row in enumerate(rd, start=2):
        o = qkey(row[ix['origin']]); t = qkey(row[ix['target']])          # key gate first
        if o is None or t is None or not ((2017, 2) <= o <= (2022, 1)) or not ((2009, 1) <= t <= (2024, 2)):
            continue
        kept_key += 1
        if row[ix['model']] in ('V10', 'ensemble') and row[ix['condition']] == 'published' and row[ix['bridge']] == 'frozen':
            sel_rows.append((ln_no, row, o, t))
LOG.append(f"source rows in key window (origin 2017Q2-2022Q1, target<=2024Q2) = {kept_key}; selected V10/ensemble rows = {len(sel_rows)}")

out = []
mism = []
for ln_no, row, o, t in sel_rows:
    h_ = int(row[ix['h']])
    pred = float(row[ix['forecast_NII']])
    own = float(row[ix[row[ix['model']]]])   # V10 or ensemble column of same row
    if abs(pred - own) > 1e-9:
        mism.append(('own_column', row[ix['model']], qlab(o), qlab(t), h_, pred, own))
    gap = (t[0] - o[0]) * 4 + t[1] - o[1]
    if gap != h_:
        mism.append(('lead_vs_calendar', row[ix['model']], qlab(o), qlab(t), h_, gap, None))
    L = lab[t]
    if abs(float(row[ix['actual_NII']]) - float(L['NII'])) > 0.001 + 1e-9:
        mism.append(('actual_NII_vs_label', row[ix['model']], qlab(o), qlab(t), h_, row[ix['actual_NII']], L['NII']))
    if abs(float(row[ix['actual_II']]) - float(L['II'])) > 0.001 + 1e-9 or abs(float(row[ix['actual_IE']]) - float(L['IE'])) > 0.001 + 1e-9:
        mism.append(('actual_II_IE_vs_label', row[ix['model']], qlab(o), qlab(t), h_, None, None))
    out.append(dict(model=row[ix['model']], origin=qlab(o), target=qlab(t), lead=h_, prediction=f"{pred:.10g}",
                    assumptions=f"condition={row[ix['condition']]}; bridge={row[ix['bridge']]}; root={row[ix['root']]}; source_line={ln_no}; "
                                f"NII prediction = frozen-bridge NII (condition 'published'); outcome columns excluded from export",
                    units='USD bn (quarterly NII)', source_file=SRC))
# completeness on 20x9 grid
for m in ['V10', 'ensemble']:
    got = {(r['origin'], r['target']) for r in out if r['model'] == m}
    LOG.append(f"{m}: rows={sum(1 for r in out if r['model']==m)} unique origin-target={len(got)} (expect 180)")
LOG.append(f"alignment mismatches = {len(mism)}")
for m in mism[:20]:
    LOG.append("  MISMATCH " + str(m))
with open(os.path.join(OUT, 'nii_controls_train.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
with open(os.path.join(OUT, 'logs', '05_nii.txt'), 'w', encoding='utf-8') as f:
    f.write("\n".join(LOG) + "\n")
print("\n".join(LOG))
