"""D00 step 5: SEC/fee-bridge training snapshot (label/input window 2014Q1-2024Q2; record gate on leading quarter).
Inputs (read-only, record-gated):
  research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv   (primary; 2014Q1-2024Q2)
  research_regimes_20261126/ms_issue_dates/fee_banking_bridge_quarterly.csv   (cross-check; 2014Q2-2024Q2)
  data_splits/ ... not used here; C888 lines file cross-check via data/ms/ms_y9c_training.csv
Public-by rule (brief step 5 + definitions_and_breaks.md):
  10-Q value  -> public-by = 10-Q filing_date (end of NY day). Conservative: the first public release can be earlier (8-K), so this is a LATE bound.
  Q4 derived  -> public-by = max(10-K filing date, 10-Q dates of Q1-Q3) = 10-K filing_date (end of NY day). Q4 standalone values are not re-verified here (annual inputs not in snapshot).
  first_public_date column is blank for every row -> status 'UNVERIFIED first-public; public-by = filing date (conservative)'.
Outputs: ms_sec_training.csv (long), ms_sec_crosscheck.csv, logs/03_sec.txt
"""
import csv, os, sys, re
sys.path.insert(0, os.path.dirname(__file__))
from gate_util import gated_records, qkey
ROOT = '/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project'
OUT = os.path.join(ROOT, 'research_regimes_20261126/mgmt_hypotheses/data/ms')
LOG = []
PRIMARY = 'research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv'
SECOND = 'research_regimes_20261126/ms_issue_dates/fee_banking_bridge_quarterly.csv'
METRICS = [  # (key, label, scope note)
    ('is_investment_banking_revenue', 'IS_IB_revenue', 'IS segment investment banking revenue (SEC; not C888)'),
    ('is_advisory_revenue', 'IS_advisory_revenue', 'IS IB advisory (SEC)'),
    ('is_equity_underwriting_revenue', 'IS_equity_underwriting_revenue', 'IS equity underwriting (SEC)'),
    ('is_fixed_income_underwriting_revenue', 'IS_fixed_income_underwriting_revenue', 'IS FI underwriting (SEC)'),
    ('wm_asset_management_revenue', 'WM_asset_management_revenue', 'WM segment asset management revenue (SEC)'),
    ('wm_transactional_revenue', 'WM_transactional_revenue', 'WM transactional revenue when reported (SEC)'),
    ('wm_fee_based_client_assets', 'WM_fee_based_client_assets', 'WM period-end fee-based client assets (USD bn; not IM AUM)'),
    ('im_asset_management_and_related_fees', 'IM_asset_management_related_fees', 'IM asset mgmt and related fees (SEC)'),
    ('im_aum', 'IM_AUM_period_end', 'IM period-end AUM (USD bn)'),
    ('consolidated_investment_banking_revenue', 'consol_IB_revenue_SEC', 'SEC consolidated IB category (not C888)'),
    ('consolidated_asset_management_revenue', 'consol_AM_revenue_SEC', 'SEC consolidated asset management category'),
    ('consolidated_commissions_and_fees_revenue', 'consol_commissions_fees_SEC', 'SEC consolidated commissions and fees'),
    ('fr_y9c_bhckc888', 'FR_Y9C_BHCKC888', 'FR Y-9C C888 (IB + advisory/management services); standalone USD mn'),
    ('c888_less_consolidated_sec_investment_banking', 'C888_less_SEC_consol_IB_residual', 'arithmetic residual; NOT an identified WM advisory numerator'),
]
RATE_KEY = 'wm_reported_fee_based_asset_fee_rate'

def to_bn(val, unit):
    if val in ('', None):
        return None, 'blank'
    v = float(val)
    u = unit.strip().lower()
    if u == 'usd million':
        return v / 1000.0, 'USD bn (converted from USD mn)'
    if u == 'usd billion':
        return v, 'USD bn'
    return v, unit  # e.g. bps: kept in native unit

def load(path):
    recs = list(gated_records(os.path.join(ROOT, path)))
    st = dict(gated_records.stats)
    h = recs[0][1]; ix = {c: i for i, c in enumerate(h)}
    rows = {}
    for rn, r in recs[1:]:
        rows[qkey(r[0])] = (rn, r)
    return h, ix, rows, st

h1, ix1, r1, st1 = load(PRIMARY)
h2, ix2, r2, st2 = load(SECOND)
LOG.append(f"primary {PRIMARY}: in-range records={st1['kept']}, out-of-range records skipped={st1['skipped']} (not tokenized into values)")
LOG.append(f"cross {SECOND}: in-range records={st2['kept']}, out-of-range records skipped={st2['skipped']}")
assert all(q[0] >= 2014 and q <= (2024, 2) for q in r1)

def first_url(s):
    return s.split(' | ')[0].strip()

def public_by(row, ix, metric):
    dt = row[ix['filing_date']].strip()
    dtype = row[ix[f'{metric}_document_type']]
    return dt, dtype

out_rows = []
cross = []
mism = []
for key, label, scope in METRICS:
    for q in sorted(r1):
        rn, row = r1[q]
        val = row[ix1[f'{key}_value']] if f'{key}_value' in ix1 else ''
        unit = row[ix1[f'{key}_unit']] if f'{key}_unit' in ix1 else ''
        amt, unit_note = to_bn(val, unit)
        dtype = row[ix1[f'{key}_document_type']] if f'{key}_document_type' in ix1 else ''
        fdate = row[ix1['filing_date']].strip()
        if amt is None:
            status = 'MISSING (blank; not zero)'
            pb = ''
        else:
            pb = fdate
            status = ('LATE_BOUND_PUBLIC_BY=10-K_filing_date (Q4 derived)' if dtype.startswith('Derived Q4')
                      else 'LATE_BOUND_PUBLIC_BY=10-Q_or_10-K_filing_date (first public may be earlier release)')
        out_rows.append(dict(
            metric=label, quarter=f"{q[0]} Q{q[1]}", report_period=row[ix1['report_period']],
            amount_usd_bn=('' if amt is None else f"{amt:.6f}") if unit_note in ('USD bn', 'USD bn (converted from USD mn)', 'blank') else '',
            native_value=val, native_unit=unit, native_unit_note=unit_note if unit_note.startswith('bps') or unit_note.startswith('USD') else unit_note,
            scope=scope, document_type=dtype, accession=row[ix1['filing_accession']], filing_date=fdate,
            public_by_bound=pb, public_by_status=status, first_public_date_column=row[ix1.get(f'{key}_first_public_date', 0)] if f'{key}_first_public_date' in ix1 else '',
            restatement_status=row[ix1.get(f'{key}_restatement_status', 0)] if f'{key}_restatement_status' in ix1 else '',
            restated_value=row[ix1[f'{key}_restated_value']] if f'{key}_restated_value' in ix1 else '',
            table_reference=row[ix1[f'{key}_table_reference']][:300] if f'{key}_table_reference' in ix1 else '',
            source_url_first=first_url(row[ix1[f'{key}_source_url']]) if f'{key}_source_url' in ix1 else '',
            source_file=PRIMARY, definition_break_note=('2020 Q4 E*TRADE and 2021 Q1 Eaton Vance perimeter events; WM/IM not restated pre-close' if q in [(2020,4),(2021,1)] and key.startswith('wm') else ''),
        ))
        # cross-check against second file where present
        if q in r2 and f'{key}_value' in ix2:
            rv = r2[q][1][ix2[f'{key}_value']]
            ru = r2[q][1][ix2[f'{key}_unit']]
            amt2, _ = to_bn(rv, ru)
            if (amt is None) != (amt2 is None) or (amt is not None and abs(amt - amt2) > 1e-9):
                mism.append((label, f"{q[0]} Q{q[1]}", val, rv))
            cross.append((label, f"{q[0]} Q{q[1]}", val, rv, 'match' if (amt is None and amt2 is None) or (amt is not None and amt2 is not None and abs(amt-amt2) <= 1e-9) else 'MISMATCH'))
LOG.append(f"cross-file value checks: {len(cross)} pairs; mismatches={len(mism)} {mism[:10]}")

# Consistency: IS IB = advisory + equity UW + FI UW (subject to rounding), where all present
chk = []
for q in sorted(r1):
    row = r1[q][1]
    vals = {}
    for k in ['is_investment_banking_revenue', 'is_advisory_revenue', 'is_equity_underwriting_revenue', 'is_fixed_income_underwriting_revenue']:
        v = row[ix1[f'{k}_value']]
        vals[k] = float(v) if v not in ('',) else None
    if None not in vals.values():
        resid = vals['is_investment_banking_revenue'] - (vals['is_advisory_revenue'] + vals['is_equity_underwriting_revenue'] + vals['is_fixed_income_underwriting_revenue'])
        chk.append((f"{q[0]} Q{q[1]}", resid))
LOG.append(f"IS IB identity residual (USD mn; IB - advisory - equity UW - FI UW) range: min={min(c[1] for c in chk):.1f} max={max(c[1] for c in chk):.1f} n={len(chk)}")
big = [c for c in chk if abs(c[1]) > 1]
LOG.append(f"quarters with |residual|>1 USD mn: {big}")

with open(os.path.join(OUT, 'ms_sec_training.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys())); w.writeheader(); w.writerows(out_rows)
with open(os.path.join(OUT, 'ms_sec_crosscheck.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['metric', 'quarter', 'primary_native_value', 'secondary_native_value', 'status'])
    w.writerows(cross)
with open(os.path.join(OUT, 'logs', '03_sec.txt'), 'w', encoding='utf-8') as f:
    f.write("\n".join(LOG) + "\n")
print("\n".join(LOG))
print('rows written', len(out_rows))
