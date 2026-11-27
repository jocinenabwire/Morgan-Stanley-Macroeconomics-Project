"""H-IND shared library (training period only, firewall 2024 Q2).

Loaders are gated (gate.py) so that no record with a period after 2024 Q2 is parsed into memory.
Quarter index: qidx = year*4 + (quarter-1).
"""
import csv, math, hashlib, datetime as dt, os, re
from zoneinfo import ZoneInfo
import numpy as np
from gate import gated_csv, qk

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.normpath(os.path.join(HERE, '..', '..', '..'))   # .../mgmt_hypotheses
DATA = os.path.join(BASE, 'data')
NY = ZoneInfo('America/New_York')
UTC = dt.timezone.utc
BANKS = ['GS', 'JPM', 'BAC', 'C']           # roster; Citi = 'C' in the panel
USABLE_STATUS = {'candidate_unverified', 'candidate_unverified_rounded',
                 'spot_checked_match', 'spot_checked_match_rounded'}


def qidx(label):
    k = qk(label)
    if k is None:
        raise ValueError('bad quarter label: %r' % label)
    return k[0] * 4 + k[1] - 1


def qlab(i):
    return '%d Q%d' % (i // 4, i % 4 + 1)


HI = qidx('2024 Q2')            # firewall: last allowed period
FIRST_U = qidx('2015 Q1')       # first quarter with a YoY peer factor (panel starts 2014 Q1)
FIRST_EVE = qidx('2014 Q1')     # first MS EVE cutoff in the clock
O_LO, O_HI = qidx('2017 Q2'), qidx('2022 Q1')      # primary Q origin grid
T_EVE_LO, T_EVE_HI = qidx('2018 Q1'), qidx('2024 Q2')  # EVE target grid
LAMBDA = 1.0
MIN_ROWS, MAX_ROWS = 16, 24


def qend_utc(i):
    y, q = i // 4, i % 4
    m, d = [(3, 31), (6, 30), (9, 30), (12, 31)][q]
    return dt.datetime(y, m, d, 23, 59, 59, tzinfo=NY).astimezone(UTC)


def day_end_utc(s):
    y, m, d = [int(x) for x in s[:10].split('-')]
    return dt.datetime(y, m, d, 23, 59, 59, tzinfo=NY).astimezone(UTC)


def parse_eve(s):
    if not s or not s.strip():
        return None
    return dt.datetime.strptime(s[:19], '%Y-%m-%d %H:%M:%S').replace(tzinfo=NY).astimezone(UTC)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def load_all():
    I = {'gate_stats': {}, 'hash_inputs': {}}

    # ---------- D00 MS Y-9C training labels (2009 Q1-2024 Q2) ----------
    p = os.path.join(DATA, 'ms', 'ms_y9c_training.csv')
    h, rows, st = gated_csv(p, 0)
    ix = {c: i for i, c in enumerate(h)}
    I['gate_stats']['ms_y9c'] = st
    nir, ppnr, ii, ie, nie, nii = {}, {}, {}, {}, {}, {}
    for r in rows:
        q = qidx(r[0])
        if q > HI:
            raise RuntimeError('firewall: Y-9C row after 2024 Q2')
        nir[q] = float(r[ix['NIR']]); ppnr[q] = float(r[ix['PPNR']])
        ii[q] = float(r[ix['II']]); ie[q] = float(r[ix['IE']]); nie[q] = float(r[ix['NIE']])
        nii[q] = float(r[ix['NII']])
    I.update(nir=nir, ppnr=ppnr, ii=ii, ie=ie, nie=nie, nii=nii)
    I['recon_max_abs'] = max(abs(ppnr[q] - (ii[q] - ie[q] + nir[q] - nie[q])) for q in nir)
    I['hash_inputs']['ms_y9c_training.csv'] = p

    # ---------- D00 F (saved training grid only; never s2_reproduce_F.R) ----------
    p = os.path.join(DATA, 'ms', 'f_train.csv')
    h, rows, st = gated_csv(p, 0)
    ix = {c: i for i, c in enumerate(h)}
    I['gate_stats']['f_train'] = st
    F = {}
    for r in rows:
        o, t, hh = qidx(r[0]), qidx(r[2]), int(r[ix['h']])
        if t > HI:
            raise RuntimeError('firewall: F target after 2024 Q2')
        if o + hh != t:
            raise RuntimeError('F origin/target/h mismatch')
        F[(o, hh)] = dict(target=t, NIR=float(r[ix['NIR']]), PPNR=float(r[ix['PPNR_F']]),
                          II=float(r[ix['II']]), IE=float(r[ix['IE']]),
                          NII=float(r[ix['NII']]), NIE=float(r[ix['NIE']]))
    I['F'] = F
    I['hash_inputs']['f_train.csv'] = p

    # ---------- D00 MS clock ----------
    p = os.path.join(DATA, 'ms', 'ms_clock.csv')
    h, rows, st = gated_csv(p, 0)
    ix = {c: i for i, c in enumerate(h)}
    I['gate_stats']['ms_clock'] = st
    clock = {}
    for r in rows:
        t = qidx(r[ix['target_quarter']])
        clock[t] = dict(eve=parse_eve(r[ix['eve_cutoff_ny']]),
                        deadline=day_end_utc(r[ix['y9c_deadline_date']]),
                        ms_date=r[ix['ms_results_date']], status=r[ix['clock_status']][:30])
    I['clock'] = clock
    I['hash_inputs']['ms_clock.csv'] = p

    # ---------- D01 peer panel ----------
    p = os.path.join(DATA, 'peers', 'peer_capital_markets_training.csv')
    h, rows, st = gated_csv(p, 1)            # key = fiscal_quarter (field 2)
    ix = {c: i for i, c in enumerate(h)}
    I['gate_stats']['peer_panel'] = st
    I['hash_inputs']['peer_capital_markets_training.csv'] = p
    pe = os.path.join(DATA, 'peers', 'exclusion_register.csv')
    _, exrows, stx = gated_csv(pe, 1)
    I['gate_stats']['exclusion_register'] = stx
    I['hash_inputs']['exclusion_register.csv'] = pe
    excluded = set((r[0], qidx(r[1]), r[2]) for r in exrows)
    peers, panel_all = {}, {}
    for r in rows:
        b, q, m = r[0], qidx(r[1]), r[2]
        panel_all[(b, q, m)] = r[ix['status']]
        if (b, q, m) in excluded:
            continue
        if r[ix['status']] not in USABLE_STATUS:
            continue
        amt, acc = r[ix['amount_usd_bn']].strip(), r[ix['accepted_timestamp_utc']].strip()
        if not amt or not acc:
            continue
        peers[(b, q, m)] = dict(amt=float(amt),
                                acc=dt.datetime.strptime(acc, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=UTC),
                                status=r[ix['status']], accession=r[ix['accession']])
    I['peers'] = peers
    I['panel_status'] = panel_all
    I['excluded'] = excluded

    pdb = os.path.join(DATA, 'peers', 'definition_breaks.csv')
    _, brows, stb = gated_csv(pdb, 2)        # key = first_quarter
    I['gate_stats']['definition_breaks'] = stb
    I['breaks'] = [(r[0], r[1], qidx(r[2])) for r in brows]
    I['hash_inputs']['definition_breaks.csv'] = pdb
    return I


# ---------------------------------------------------------------- factor
def factor_at(I, u, cutoff_utc, drop=frozenset()):
    """Equal-weight mean of log(M_b,u / M_b,u-4) over banks with both metrics in u and u-4.
    M = equity + ib (USD bn). cutoff_utc=None means no timing filter (association only)."""
    vals = {}
    for b in BANKS:
        recs = {}
        ok = True
        for (q, m) in [(u, 'equity'), (u, 'ib'), (u - 4, 'equity'), (u - 4, 'ib')]:
            key = (b, q, m)
            if key in drop or key not in I['peers']:
                ok = False
                break
            rec = I['peers'][key]
            if cutoff_utc is not None and rec['acc'] > cutoff_utc:
                ok = False
                break
            recs[(q, m)] = rec
        if not ok:
            continue
        Mu = recs[(u, 'equity')]['amt'] + recs[(u, 'ib')]['amt']
        Mp = recs[(u - 4, 'equity')]['amt'] + recs[(u - 4, 'ib')]['amt']
        if Mu <= 0 or Mp <= 0:
            continue
        vals[b] = dict(g=math.log(Mu / Mp), acc=max(v['acc'] for v in recs.values()))
    if len(vals) < 2:
        return None
    return dict(value=float(np.mean([v['g'] for v in vals.values()])), n=len(vals),
                banks=','.join(sorted(vals)), latest_acc=max(v['acc'] for v in vals.values()), u=u)


def q_factor(I, o, drop=frozenset()):
    """Latest u<=o whose factor (>=2 banks) is public by the Q cutoff of origin o."""
    cut = qend_utc(o)
    for u in range(o, FIRST_U - 1, -1):
        f = factor_at(I, u, cut, drop)
        if f:
            f['lag'] = o - u
            return f
    return None


def eve_factor(I, t, drop=frozenset(), stale=False):
    cut = I['clock'][t]['eve']
    if cut is None:
        return None
    u = t - 1 if stale else t
    f = factor_at(I, u, cut, drop)
    if f:
        f['lag'] = t - u
    return f


# ---------------------------------------------------------------- rows
def sr_index(T, o):
    k = 1
    while T - 4 * k > o:
        k += 1
    return T - 4 * k


def q_row(I, o, h, drop=frozenset()):
    T = o + h
    f = q_factor(I, o, drop)
    return dict(issue=o, tq=T, h=h, B=I['nir'][o], c=I['nir'][o] - I['nir'][o - 1],
                f=(f['value'] if f else None), label=I['nir'].get(T), factor=f)


def eve_row(I, t, drop=frozenset(), stale=False):
    f = eve_factor(I, t, drop, stale)
    return dict(issue=t, tq=t, h=0, B=I['nir'][t - 1], c=I['nir'][t - 1] - I['nir'][t - 2],
                f=(f['value'] if f else None), label=I['nir'].get(t), factor=f)


def pool_q(I, o, h, drop=frozenset()):
    """Most recent complete, matured rows for origin o at lead h. Label T=o'+h must be <= o."""
    rows = []
    for oo in range(o - h, FIRST_U - 1, -1):
        r = q_row(I, oo, h, drop)
        if r['f'] is None or r['label'] is None or r['tq'] > o:
            continue
        rows.append(r)
        if len(rows) == MAX_ROWS:
            break
    return rows


def pool_eve(I, t, drop=frozenset(), stale=False):
    """EVE training rows t'<t whose Y-9C label deadline is on/before the EVE cutoff of t."""
    rows = []
    cut = I['clock'][t]['eve']
    for tt in range(t - 1, FIRST_EVE - 1, -1):
        if I['clock'][tt]['deadline'] > cut:
            continue
        r = eve_row(I, tt, drop, stale)
        if r['f'] is None or r['label'] is None:
            continue
        rows.append(r)
        if len(rows) == MAX_ROWS:
            break
    return rows


# ---------------------------------------------------------------- ridge
def _design(rows):
    tq = np.array([r['tq'] % 4 for r in rows])
    d2, d3, d4 = (tq == 1).astype(float), (tq == 2).astype(float), (tq == 3).astype(float)
    return np.column_stack([np.ones(len(rows)), d2, d3, d4])


def _seasonal_new(tq):
    m = tq % 4
    return np.array([1.0, float(m == 1), float(m == 2), float(m == 3)])


def ridge_predict(rows, new, cols_train, cols_new, lam=LAMBDA):
    """Ridge on residual y-B. Intercept and 3 seasonal dummies unpenalized; continuous columns
    centred/scaled with fit-sample mean and population SD; penalty lam*sum(slope^2)."""
    y = np.array([r['label'] - r['B'] for r in rows])
    Xun = _design(rows)
    if np.linalg.matrix_rank(Xun) < 4:
        return None, dict(reason='seasonal_unidentified')
    xnew = _seasonal_new(new['tq'])
    keep, zcols, znew, info = [], [], [], {}
    for name in cols_train:
        v = cols_train[name]
        mu, sd = float(v.mean()), float(v.std())
        if not np.isfinite(sd) or sd <= 1e-12:
            info[name] = dict(mu=mu, sd=sd, zero_slope=True)
            continue
        keep.append(name)
        zcols.append((v - mu) / sd)
        znew.append((cols_new[name] - mu) / sd)
        info[name] = dict(mu=mu, sd=sd, zero_slope=False)
    k = len(keep)
    A = np.column_stack([Xun] + zcols) if k else Xun
    P = np.diag([0.0] * 4 + [lam] * k)
    beta = np.linalg.solve(A.T @ A + P, A.T @ y)
    yhat = float(xnew @ beta[:4] + sum(beta[4 + j] * znew[j] for j in range(k)))
    for j, name in enumerate(keep):
        info[name]['slope_scaled'] = float(beta[4 + j])
    info['intercept_seasonal'] = [float(x) for x in beta[:4]]
    return yhat, info


def fit_pair(rows, new):
    """Augmented (control + factor) and no-claim (control only) fits on identical rows."""
    n = len(rows)
    out = dict(n_train=n, reason='', fit_status='fit', factor_available=(new['f'] is not None))
    if new['f'] is None:
        out.update(fit_status='fallback', reason='issue_feature_unavailable', aug=new['B'], nc=new['B'])
        return out
    if n < MIN_ROWS:
        out.update(fit_status='fallback', reason='rows_lt_16', aug=new['B'], nc=new['B'])
        return out
    c_tr = np.array([r['c'] for r in rows]); f_tr = np.array([r['f'] for r in rows])
    ya, ia = ridge_predict(rows, new, {'c': c_tr, 'f': f_tr}, {'c': new['c'], 'f': new['f']})
    if ya is None:
        out.update(fit_status='fallback', reason=ia['reason'], aug=new['B'], nc=new['B'])
        return out
    yn, ib = ridge_predict(rows, new, {'c': c_tr}, {'c': new['c']})
    out.update(aug=new['B'] + ya, nc=new['B'] + yn,
               aug_info=ia, nc_info=ib)
    return out


# ---------------------------------------------------------------- explanatory HAC
def ols_hac(y, X, tix, L=4):
    n, k = X.shape
    if np.linalg.matrix_rank(X) < k:
        return None
    XtXi = np.linalg.inv(X.T @ X)
    beta = XtXi @ X.T @ y
    u = y - X @ beta
    a = X * u[:, None]
    S = a.T @ a
    pos = {ti: i for i, ti in enumerate(tix)}
    for lag in range(1, L + 1):
        w = 1.0 - lag / (L + 1.0)
        G = np.zeros((k, k))
        for i, ti in enumerate(tix):
            j = pos.get(ti - lag)          # calendar-quarter gap exactly lag
            if j is None:
                continue
            G += np.outer(a[i], a[j]) + np.outer(a[j], a[i])
        S += w * G
    V = XtXi @ S @ XtXi * n / (n - k)
    se = np.sqrt(np.diag(V))
    from scipy import stats
    tcrit = stats.t.ppf(0.975, n - k)
    ssr = float(u @ u)
    sst = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ssr / sst
    adj = 1 - (1 - r2) * (n - 1) / (n - k)
    tstat = beta / se
    p = 2 * stats.t.sf(np.abs(tstat), n - k)
    return dict(n=n, k=k, beta=beta, se=se, lo=beta - tcrit * se, hi=beta + tcrit * se,
                p=p, r2=r2, adj_r2=adj, df=n - k)


def explanatory_rows(I, drop=frozenset()):
    rows = []
    for t in range(FIRST_U, HI + 1):
        f = factor_at(I, t, None, drop)
        if f is None:
            continue
        rows.append(dict(t=t, tq=t, y=I['nir'][t] - I['nir'][t - 1], c=I['nir'][t - 1] - I['nir'][t - 2],
                         f=f['value'], nb=f['n'], banks=f['banks']))
    return rows


def explanatory_fit(rows):
    if len(rows) < 12:
        return None
    tix = [r['t'] for r in rows]
    y = np.array([r['y'] for r in rows])
    D = _design(rows)
    c = np.array([r['c'] for r in rows]); f = np.array([r['f'] for r in rows])
    Xa = np.column_stack([D, c, f]); Xn = np.column_stack([D, c])
    aug = ols_hac(y, Xa, tix)
    nc = ols_hac(y, Xn, tix)
    return dict(aug=aug, nc=nc, n=len(rows), tix=tix)


def stability(rows):
    pre = [r for r in rows if r['t'] <= qidx('2016 Q4')]
    post = [r for r in rows if r['t'] >= qidx('2017 Q1')]
    out = dict(n_pre=len(pre), n_post=len(post))
    ok_pre = len(pre) >= 12 and (len(pre) - 6) >= 6
    ok_post = len(post) >= 12 and (len(post) - 6) >= 6
    out['pre_ok'] = ok_pre; out['post_ok'] = ok_post
    out['p_pooled'] = 1.0
    out['reason'] = []
    if not ok_pre:
        out['reason'].append('pre_2017_era_n=%d<12' % len(pre))
    if not ok_post:
        out['reason'].append('post_2017_era_n=%d<12' % len(post))
    out['reason'] = '; '.join(out['reason']) if out['reason'] else 'estimable (not computed here)'
    if ok_post:
        fp = explanatory_fit(post)
        out['post_fit'] = fp
    return out


# ---------------------------------------------------------------- scoring helpers
def boot_index(N, L, B=10000, seed=20261127):
    rng = np.random.default_rng(seed)
    M = np.empty((B, N), dtype=int)
    for b in range(B):
        idx = []
        while len(idx) < N:
            s = int(rng.integers(0, N))
            idx.extend([(s + j) % N for j in range(L)])
        M[b] = idx[:N]
    return M
