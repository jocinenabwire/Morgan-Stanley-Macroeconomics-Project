"""D00 step 2: EVE clock and Y-9C availability for the training window (label-period gated).
Sources (bounded, gated on leading quarter before parsing payload):
  research_regimes_20261126/ms_issue_dates/issue_date_calendar.csv   (target quarters 2014Q2-2024Q2 in-range)
  research_regimes_20261126/peer_release_panel/release_register.csv   (MS rows: 8-K filing dates 2014Q1+; gated on fiscal_quarter)
Lead decision (2026-11-27): prior-quarter Y-9C treated as available at target earnings eve on
  'deadline-based availability, unverified first-public date'. Margin = eve day - Y-9C deadline.
Outputs: ms_clock.csv (quarter-level), ms_clock_lines.csv (line-level), y9c_pseudo_realtime_q.csv, logs/02_clock.txt
"""
import csv, os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__))
from gate_util import stream_rows, qkey
ROOT = '/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project'
OUT = os.path.join(ROOT, 'research_regimes_20261126/mgmt_hypotheses/data/ms')
os.makedirs(os.path.join(OUT, 'logs'), exist_ok=True)
LOG = []
D = lambda s: dt.date.fromisoformat(s.strip()) if s and s.strip() else None
qlab = lambda k: f"{k[0]} Q{k[1]}"

def qend(k):
    y, q = k
    m = q * 3
    nxt = dt.date(y + (m == 12), (m % 12) + 1, 1)
    return nxt - dt.timedelta(days=1)

def prev_q(k):
    return (k[0] - 1, 4) if k[1] == 1 else (k[0], k[1] - 1)

def y9c_deadline(prior):
    days = 45 if prior[1] == 4 else 40          # lead-specified 40/45 nominal calendar-day convention
    return qend(prior) + dt.timedelta(days=days), days

# --- calendar (gated) ---
cal = {}
cr = stream_rows(os.path.join(ROOT, 'research_regimes_20261126/ms_issue_dates/issue_date_calendar.csv'))
ch = next(cr)[1]; cix = {c: i for i, c in enumerate(ch)}
for ln_no, row in cr:
    k = qkey(row[cix['target_quarter']])
    cal[k] = dict(line=ln_no, release=D(row[cix['target_8k_release_public_by_date']]),
                  release_url=row[cix['target_8k_release_evidence_url']],
                  dl_cal=D(row[cix['y9c_filing_deadline_reference_date']]),
                  prior_end_cal=D(row[cix['prior_y9c_quarter_end']]),
                  prior_cal=row[cix['prior_quarter']])
LOG.append(f"calendar in-range rows = {len(cal)} ({qlab(min(cal))}..{qlab(max(cal))}); out-of-range skipped = {stream_rows.last_skipped}")

# --- MS 8-K filing dates from peer release register (mixed banks; gate on fiscal_quarter = column 3) ---
reg = {}
reg_scanned = 0
with open(os.path.join(ROOT, 'research_regimes_20261126/peer_release_panel/release_register.csv'), newline='', encoding='utf-8') as f:
    rr = csv.reader(f); rh = next(rr); rix = {c: i for i, c in enumerate(rh)}
    for ln_no, row in enumerate(rr, start=2):
        reg_scanned += 1
        if row[0] != 'MS':          # bank is the leading field; peers never enter the MS clock
            continue
        k = qkey(row[rix['fiscal_quarter']])
        if k is None or not ((2009, 1) <= k <= (2024, 2)):
            continue
        reg[k] = dict(line=ln_no, release=D(row[rix['filing_date']]), url=row[rix['sec_filing_url']],
                      form=row[rix['form']], status=row[rix['filing_status']])
LOG.append(f"register rows scanned={reg_scanned}; MS rows in label window = {len(reg)} ({qlab(min(reg))}..{qlab(max(reg))})")

# --- compare calendar vs register where both exist ---
mism = []
for k in cal:
    if k in reg and cal[k]['release'] != reg[k]['release']:
        mism.append((qlab(k), cal[k]['release'], reg[k]['release']))
LOG.append(f"calendar-vs-register 8-K date mismatches (2014Q2+): {len(mism)} {mism}")

qrows = []
for k in [(y, q) for y in range(2009, 2025) for q in range(1, 5) if (2009, 1) <= (y, q) <= (2024, 2)]:
    p = prev_q(k)
    dl, days = y9c_deadline(p)
    rel_src, rel = None, None
    if k in cal and cal[k]['release']:
        rel, rel_src = cal[k]['release'], 'issue_date_calendar.csv target_8k_release_public_by_date (line %d)' % cal[k]['line']
    elif k in reg:
        rel, rel_src = reg[k]['release'], 'release_register.csv MS 8-K filing_date (line %d)' % reg[k]['line']
    if rel is None:
        status = 'UNRESOLVED: no documented MS results date in repo (calendar starts 2014Q2; register starts 2014Q1)'
        eve = None; margin = None; flag = 'NA'
    else:
        eve = dt.datetime.combine(rel - dt.timedelta(days=1), dt.time(23, 59, 59))  # America/New_York local clock
        margin = (rel - dt.timedelta(days=1) - dl).days
        flag = 'FLAG_MARGIN_LT_30' if margin < 30 else 'ok'
        status = 'ASSUMED: deadline-based availability, unverified first-public date (lead decision 2026-11-27)'
    dl_cal_mismatch = (k in cal and cal[k]['dl_cal'] is not None and cal[k]['dl_cal'] != dl)
    qrows.append(dict(
        target_quarter=qlab(k), target_quarter_end=qend(k).isoformat(), prior_quarter=qlab(p),
        prior_y9c_quarter_end=qend(p).isoformat(), y9c_deadline_rule=f"quarter_end+{days} calendar days",
        y9c_deadline_date=dl.isoformat(), deadline_matches_calendar=('NA' if k not in cal else ('yes' if not dl_cal_mismatch else 'NO')),
        ms_results_date=(rel.isoformat() if rel else ''), ms_results_date_source=(rel_src or ''),
        eve_cutoff_ny=(eve.strftime('%Y-%m-%d %H:%M:%S') + ' America/New_York' if eve else ''),
        margin_days_deadline_to_eve=('' if margin is None else margin), margin_flag=flag,
        prior_y9c_public_by_assumed=dl.isoformat() + ' 23:59:59 America/New_York (assumed = nominal deadline)',
        prior_y9c_first_public_date_status='UNVERIFIED (not in calendar; no archive proof)',
        strict_eve_verified='NO', clock_status=status))
LOG.append(f"target quarters with clock rows = {len(qrows)}")
LOG.append(f"quarters with margin < 30 days: {[r['target_quarter'] for r in qrows if r['margin_flag']=='FLAG_MARGIN_LT_30']}")
mar = [r['margin_days_deadline_to_eve'] for r in qrows if r['margin_days_deadline_to_eve'] != '']
if mar:
    LOG.append(f"margin days min={min(mar)} max={max(mar)} (computed quarters n={len(mar)})")

cols = list(qrows[0].keys())
with open(os.path.join(OUT, 'ms_clock.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(qrows)

# line-level clock (same clock for every line under the lead's assumption)
lines = ['II', 'IE', 'NIR', 'NIE', 'NII', 'PPNR', 'Comp_salaries', 'NIR_trading_A220', 'NIR_IB_advisory_AM_C888', 'Total_assets_pit']
with open(os.path.join(OUT, 'ms_clock_lines.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['target_quarter', 'series', 'source_report_quarter', 'public_by_assumed', 'public_by_basis', 'vintage_status', 'eve_cutoff_ny', 'margin_days', 'status'])
    for r in qrows:
        for s in lines:
            w.writerow([r['target_quarter'], s, r['prior_quarter'], r['y9c_deadline_date'] + ' 23:59:59 NY',
                        'deadline-based (nominal filing deadline)', 'saved-vintage label; first-public unverified',
                        r['eve_cutoff_ny'], r['margin_days_deadline_to_eve'], r['margin_flag']])

# Q-replay pseudo-real-time table (report quarter -> nominal deadline)
with open(os.path.join(OUT, 'y9c_pseudo_realtime_q.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['report_quarter', 'quarter_end', 'nominal_deadline', 'Q_pseudo_real_time_rule', 'proof_status'])
    for y in range(2009, 2025):
        for q in range(1, 5):
            k = (y, q)
            if not ((2009, 1) <= k <= (2024, 2)):
                continue
            dl, days = y9c_deadline(k)
            w.writerow([qlab(k), qend(k).isoformat(), dl.isoformat(),
                        'F pseudo-real-time: Y-9C for report quarter usable at Q origin by report date through o (not a public-by proof)',
                        'NOT VERIFIED'])
with open(os.path.join(OUT, 'logs', '02_clock.txt'), 'w', encoding='utf-8') as f:
    f.write("\n".join(LOG) + "\n")
print("\n".join(LOG))
for r in qrows:
    print(r['target_quarter'], r['prior_quarter'], r['y9c_deadline_date'], r['ms_results_date'], r['margin_days_deadline_to_eve'], r['margin_flag'], r['deadline_matches_calendar'])
