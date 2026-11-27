"""H-IND training-period run. Writes outputs to ../ (runs/H-IND). Never reads 2024 Q3+ data."""
import csv, math, json, os, sys
import numpy as np
from hind_lib import *   # noqa

OUT = os.path.normpath(os.path.join(HERE, '..'))
NAN = float('nan')


def wr(name, header, rows):
    with open(os.path.join(OUT, name), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow(r)


def fmt(x, nd=6):
    if x is None:
        return 'NA'
    if isinstance(x, float) and not math.isfinite(x):
        return 'NA'
    if isinstance(x, float):
        return ('%.' + str(nd) + 'f') % x
    return str(x)


# ------------------------------------------------------------------ cells
def build_cells(I, drop=frozenset(), stale=False):
    cells = []
    nir, ppnr = I['nir'], I['ppnr']
    for h in range(1, 10):
        for o in range(O_LO, O_HI + 1):
            T = o + h
            new = q_row(I, o, h, drop)
            pool = pool_q(I, o, h, drop)
            fit = fit_pair(pool, new)
            sr = sr_index(T, o)
            Fr = I['F'][(o, h)]
            fac = new['factor']
            cells.append(dict(
                clock='Q', h=h, origin=o, target=T, issue=qlab(o), tq=T,
                actual=nir[T], actual_ppnr=ppnr[T],
                rl=nir[o], sr=nir[sr], nc=fit['nc'], cand=fit['aug'],
                f_nir=Fr['NIR'], f_ppnr=Fr['PPNR'], f_ii=Fr['II'], f_ie=Fr['IE'], f_nii=Fr['NII'], f_nie=Fr['NIE'],
                rl_ppnr=ppnr[o], sr_ppnr=ppnr[sr], base_ppnr=Fr['PPNR'],
                feat=int(new['f'] is not None), n_train=fit['n_train'], fit_status=fit['fit_status'],
                reason=fit['reason'], factor=(fac['value'] if fac else NAN),
                n_banks=(fac['n'] if fac else 0), banks=(fac['banks'] if fac else ''),
                lag=(fac['lag'] if fac else NAN), gap_days=NAN, eve_cut=qend_utc(o).isoformat(), rl_ref_nir=NAN, rl_ref_ppnr=NAN,
            ))
    if True:
        for t in range(T_EVE_LO, T_EVE_HI + 1):
            new = eve_row(I, t, drop, stale)
            pool = pool_eve(I, t, drop, stale)
            fit = fit_pair(pool, new)
            fac = new['factor']
            cut = I['clock'][t]['eve']
            gap = (cut - fac['latest_acc']).total_seconds() / 86400.0 if fac else NAN
            Fref = I['F'].get((t - 1, 1))
            cells.append(dict(
                clock='EVE', h=0, origin=t - 1, target=t, issue=qlab(t), tq=t,
                actual=nir[t], actual_ppnr=ppnr[t],
                rl=nir[t - 1], sr=nir[t - 4], nc=fit['nc'], cand=fit['aug'],
                f_nir=NAN, f_ppnr=NAN, f_ii=NAN, f_ie=NAN, f_nii=NAN, f_nie=NAN,
                rl_ppnr=ppnr[t - 1], sr_ppnr=ppnr[t - 4], base_ppnr=ppnr[t - 1],
                feat=int(new['f'] is not None), n_train=fit['n_train'], fit_status=fit['fit_status'],
                reason=fit['reason'], factor=(fac['value'] if fac else NAN),
                n_banks=(fac['n'] if fac else 0), banks=(fac['banks'] if fac else ''),
                lag=(fac['lag'] if fac else NAN), gap_days=gap, eve_cut=cut.isoformat(),
                rl_ref_nir=(Fref['NIR'] if Fref else NAN), rl_ref_ppnr=(Fref['PPNR'] if Fref else NAN),
            ))
    for c in cells:
        c['revision'] = int(c['fit_status'] == 'fit')
        c['dlt'] = c['cand'] - c['nc']
        c['cand_ppnr'] = c['base_ppnr'] + c['dlt']          # additive NIR revision on the aggregate base
        c['cand_path_nir'] = c['f_nir'] + c['dlt'] if c['clock'] == 'Q' else NAN
    return cells


# ------------------------------------------------------------------ slot statistics
SLOTS = {
    # name: (cell filter, spine target indices, block length)
    'EVE': (lambda c: c['clock'] == 'EVE', list(range(T_EVE_LO, T_EVE_HI + 1)), 4),
    'H1': (lambda c: c['clock'] == 'Q' and c['h'] == 1, list(range(O_LO + 1, O_HI + 2)), 4),
    'H4': (lambda c: c['clock'] == 'Q' and c['h'] == 4, list(range(O_LO + 4, O_HI + 5)), 4),
    'PATH': (lambda c: c['clock'] == 'Q', list(range(O_LO + 1, O_HI + 10)), 9),
}

CONTRASTS = {
    'EVE': [('NIR', 'vs_RL', 'cand', 'rl', 'actual'),
            ('NIR', 'vs_SR', 'cand', 'sr', 'actual'),
            ('NIR', 'vs_noclaim', 'cand', 'nc', 'actual'),
            ('PPNR', 'vs_aggregate_base(RL components)', 'cand_ppnr', 'base_ppnr', 'actual_ppnr'),
            ('PPNR', 'vs_RL', 'cand_ppnr', 'rl_ppnr', 'actual_ppnr'),
            ('PPNR', 'vs_SR', 'cand_ppnr', 'sr_ppnr', 'actual_ppnr')],
    'H1': [('NIR', 'vs_RL', 'cand', 'rl', 'actual'),
           ('NIR', 'vs_SR', 'cand', 'sr', 'actual'),
           ('NIR', 'vs_noclaim', 'cand', 'nc', 'actual'),
           ('NIR', 'vs_F', 'cand', 'f_nir', 'actual'),
           ('PPNR', 'vs_aggregate_base(F)', 'cand_ppnr', 'base_ppnr', 'actual_ppnr'),
           ('PPNR', 'vs_RL', 'cand_ppnr', 'rl_ppnr', 'actual_ppnr'),
           ('PPNR', 'vs_SR', 'cand_ppnr', 'sr_ppnr', 'actual_ppnr')],
}
CONTRASTS['H4'] = CONTRASTS['H1']
CONTRASTS['PATH'] = [('PPNR', 'vs_aggregate_base(F)', 'cand_ppnr', 'base_ppnr', 'actual_ppnr'),
                     ('PPNR', 'vs_RL', 'cand_ppnr', 'rl_ppnr', 'actual_ppnr'),
                     ('PPNR', 'vs_SR', 'cand_ppnr', 'sr_ppnr', 'actual_ppnr')]


def slot_eval(name, cells, drop_info=None):
    filt, spine, L = SLOTS[name]
    sel = [c for c in cells if filt(c)]
    pos = {t: i for i, t in enumerate(spine)}
    N = len(spine)
    M = boot_index(N, L)
    years = np.array([qlab(t)[:4] for t in spine])
    rows, rawp_list = [], []
    seen = {}
    for (metric, cname, ck, bk, ak) in CONTRASTS[name]:
        cand = np.array([c[ck] for c in sel], float)
        bench = np.array([c[bk] for c in sel], float)
        act = np.array([c[ak] for c in sel], float)
        tp = np.array([pos[c['target']] for c in sel])
        ec, eb = cand - act, bench - act
        occ = np.zeros(N); ce = np.zeros(N); be = np.zeros(N); ce2 = np.zeros(N); be2 = np.zeros(N)
        cnt = np.zeros(N)
        sc = np.zeros(N); sb = np.zeros(N)
        for j, p in enumerate(tp):
            cnt[p] += 1
            ce[p] += abs(ec[j]); be[p] += abs(eb[j]); ce2[p] += ec[j] ** 2; be2[p] += eb[j] ** 2
            sc[p] += ec[j]; sb[p] += eb[j]
        occ = (cnt > 0).astype(float)
        with np.errstate(invalid='ignore', divide='ignore'):
            ce = np.where(cnt > 0, ce / np.maximum(cnt, 1), 0); be = np.where(cnt > 0, be / np.maximum(cnt, 1), 0)
            ce2 = np.where(cnt > 0, ce2 / np.maximum(cnt, 1), 0); be2 = np.where(cnt > 0, be2 / np.maximum(cnt, 1), 0)
        Ksum = occ.sum()
        mae_c = float((occ * ce).sum() / Ksum); mae_b = float((occ * be).sum() / Ksum)
        rmse_c = math.sqrt(float((occ * ce2).sum() / Ksum)); rmse_b = math.sqrt(float((occ * be2).sum() / Ksum))
        bias_c = float((occ * np.where(cnt > 0, sc / np.maximum(cnt, 1), 0)).sum() / Ksum)
        bias_b = float((occ * np.where(cnt > 0, sb / np.maximum(cnt, 1), 0)).sum() / Ksum)
        sse_b2 = float((occ * be2).sum()); sse_c2 = float((occ * ce2).sum())
        r2 = (1 - sse_c2 / sse_b2) if sse_b2 > 0 else NAN
        # MAPE on cells with nonzero actual
        nz = act != 0
        mape_c = float(np.mean(np.abs(ec[nz]) / np.abs(act[nz])) * 100) if nz.any() else NAN
        mape_b = float(np.mean(np.abs(eb[nz]) / np.abs(act[nz])) * 100) if nz.any() else NAN
        big = np.abs(act) >= 0.5
        mape_c_big = float(np.mean(np.abs(ec[big]) / np.abs(act[big])) * 100) if big.any() else NAN
        # feature-eligible subset
        feat = np.array([c['revision'] for c in sel], bool)
        elig_gain = NAN
        if feat.any():
            elig_gain = float(np.mean(np.abs(eb[feat])) - np.mean(np.abs(ec[feat])))
        # degeneracy / duplicates
        key = (tuple(np.round(cand, 12)), tuple(np.round(bench, 12)))
        dup = key in seen
        seen.setdefault(key, cname)
        degenerate = bool(np.all(cand == bench))
        # bootstrap
        D_hat = (mae_c - mae_b)
        Dstar_all = ((occ * (ce - be))[M]).sum(1) / (occ[M]).sum(1).clip(1e-12)
        valid = (occ[M]).sum(1) > 0
        Dstar = Dstar_all[valid]
        den_b = (occ * be2)[M].sum(1)
        r2_valid = den_b > 0
        r2star = 1 - ((occ * ce2)[M].sum(1))[r2_valid] / den_b[r2_valid]
        nvalid = int(valid.sum())
        p_raw = NAN; status = ''
        if degenerate or dup:
            status = 'design_flaw_duplicate' if dup else 'degenerate_zero_difference'
            p_raw = NAN
        else:
            status = 'ok'
            if nvalid / float(M.shape[0]) < 0.95:
                status = 'invalid_draws_lt_95pct'
                p_raw = NAN
            else:
                cnt_le = int(np.sum((Dstar - D_hat) <= D_hat))
                p_raw = (1 + cnt_le) / (1 + nvalid)
        # leave-one-year-out (point)
        loto = []
        for y in sorted(set(years)):
            m = occ.copy(); m[years == y] = 0
            if m.sum() == 0:
                continue
            Dy = float((m * (ce - be)).sum() / m.sum())
            loto.append((y, -Dy))           # gain = bench - cand
        loto_min = min(g for _, g in loto) if loto else NAN
        loto_all_pos = all(g > 0 for _, g in loto) if loto else False
        gain_pct = 100 * (1 - mae_c / mae_b) if mae_b > 0 else NAN
        rows.append(dict(
            slot=name, metric=metric, contrast=cname, cand=ck, bench=bk,
            n_cells=len(sel), n_targets=int(occ.sum()), n_years=len(set(years[occ > 0])),
            scheduled_positions=N,
            paired_coverage=round(float(np.mean(np.isfinite(cand) & np.isfinite(bench) & np.isfinite(act))), 4),
            revision_share=round(float(feat.mean()), 4) if len(sel) else NAN,
            MAE_cand=mae_c, MAE_bench=mae_b, MAE_gain_pct=gain_pct,
            RMSE_cand=rmse_c, RMSE_bench=rmse_b, bias_cand=bias_c, bias_bench=bias_b,
            MAPE_cand=mape_c, MAPE_bench=mape_b, MAPE_cand_absact_ge_0p5=mape_c_big,
            R2_oos=r2,
            R2_lo=float(np.percentile(r2star, 2.5)) if len(r2star) else NAN,
            R2_hi=float(np.percentile(r2star, 97.5)) if len(r2star) else NAN,
            D_lo=float(np.percentile(Dstar, 2.5)) if len(Dstar) else NAN,
            D_hi=float(np.percentile(Dstar, 97.5)) if len(Dstar) else NAN,
            valid_draws=nvalid, block_len=L, effective_blocks=round(N / L, 2),
            loto_min_gain=loto_min, loto_all_positive=loto_all_pos,
            loto_detail=';'.join('%s:%+.4f' % (y, g) for y, g in loto),
            feature_eligible_gain_vs_bench=elig_gain,
            duplicate_contrast=dup, degenerate=degenerate, status=status,
            p_raw=p_raw))
    return rows


def slot_max_p(rows):
    ps = [r['p_raw'] for r in rows if not (isinstance(r['p_raw'], float) and math.isnan(r['p_raw']))]
    flaw = any(r['status'] in ('design_flaw_duplicate', 'degenerate_zero_difference') for r in rows)
    return (max(ps) if ps else 1.0), flaw


def path_views(cells):
    out = []
    sel = [c for c in cells if c['clock'] == 'Q']
    for o in range(O_LO, O_HI + 1):
        cs = sorted([c for c in sel if c['origin'] == o], key=lambda c: c['h'])
        cum = dict(cand=0.0, f=0.0, rl=0.0, sr=0.0, act=0.0)
        for c in cs:
            cum['cand'] += c['cand_ppnr']; cum['f'] += c['base_ppnr']; cum['rl'] += c['rl_ppnr']
            cum['sr'] += c['sr_ppnr']; cum['act'] += c['actual_ppnr']
        out.append([qlab(o), len(cs), fmt(cum['cand']), fmt(cum['f']), fmt(cum['rl']), fmt(cum['sr']),
                    fmt(cum['act']), fmt(cum['cand'] - cum['act']), fmt(cum['f'] - cum['act'])])
    return out


def main():
    I = load_all()
    print('gate stats', json.dumps(I['gate_stats'], default=str))
    usable = len(I['peers'])
    print('usable peer rows', usable, 'recon max', I['recon_max_abs'])

    # ---------- input hashes
    hrows = []
    for k, p in sorted(I['hash_inputs'].items()):
        hrows.append([k, os.path.relpath(p, BASE), sha256(p)])
    wr('input_hashes.csv', ['file', 'path_relative_to_mgmt_hypotheses', 'sha256'], hrows)

    # ---------- explanatory
    ex_rows = explanatory_rows(I)
    fit_ex = explanatory_fit(ex_rows)
    stab = stability(ex_rows)
    print('explanatory n', fit_ex['n'])
    aug, nc = fit_ex['aug'], fit_ex['nc']
    names = ['intercept', 'dQ2', 'dQ3', 'dQ4', 'dNIR_prior', 'factor_claim']
    ex_out = []
    for i, nm in enumerate(names):
        ex_out.append(['augmented', nm, aug['beta'][i], aug['lo'][i], aug['hi'][i], aug['p'][i]])
    for i, nm in enumerate(names[:-1]):
        ex_out.append(['no_claim', nm, nc['beta'][i], nc['lo'][i], nc['hi'][i], nc['p'][i]])
    wr('explanatory_coefficients.csv', ['model', 'term', 'coef_usd_bn_per_unit', 'ci95_lo_HAC', 'ci95_hi_HAC', 'p_two_sided_t'],
       [[a, b, fmt(c), fmt(d), fmt(e), fmt(f)] for a, b, c, d, e, f in ex_out])
    claim_p = float(aug['p'][-1])
    ex_summary = dict(n=fit_ex['n'], n_nc=nc['n'], df_aug=aug['df'], adj_r2_aug=aug['adj_r2'], adj_r2_nc=nc['adj_r2'],
                      delta_adj_r2=aug['adj_r2'] - nc['adj_r2'], claim_coef=float(aug['beta'][-1]),
                      claim_ci=[float(aug['lo'][-1]), float(aug['hi'][-1])], claim_p=claim_p,
                      stability=stab['reason'], stability_p=1.0, n_pre=stab['n_pre'], n_post=stab['n_post'],
                      first_row=qlab(ex_rows[0]['t']), last_row=qlab(ex_rows[-1]['t']))
    print('explanatory summary', json.dumps(ex_summary, default=str))
    wr('explanatory_rows.csv', ['target_quarter', 'dNIR_usd_bn', 'dNIR_prior_usd_bn', 'factor_log_yoy', 'banks_used', 'n_banks'],
       [[qlab(r['t']), fmt(r['y']), fmt(r['c']), fmt(r['f']), r['banks'], r['nb']] for r in ex_rows])

    # ---------- factor series (Q and EVE, primary)
    fs = []
    for t in range(FIRST_U, HI + 1):
        fe = factor_at(I, t, None)
        fq = eve_factor(I, t)
        fs.append([qlab(t), fmt(fe['value']) if fe else 'NA', fe['n'] if fe else 0, fe['banks'] if fe else '',
                   fmt(fq['value']) if fq else 'NA', fq['n'] if fq else 0, fq['banks'] if fq else ''])
    wr('factor_series.csv', ['quarter', 'factor_association_no_timing', 'n_banks_assoc', 'banks_assoc',
                             'factor_EVE_same_quarter', 'n_banks_EVE', 'banks_EVE'], fs)

    # ---------- cells
    cells = build_cells(I)
    stale_cells = build_cells(I, stale=True)
    print('cells', len(cells), 'Q feat share', np.mean([c['feat'] for c in cells if c['clock'] == 'Q']),
          'EVE feat share', np.mean([c['feat'] for c in cells if c['clock'] == 'EVE']))

    # ---------- slot evaluation (primary)
    all_rows = []
    slot_p = {}
    for name in ['EVE', 'H1', 'H4', 'PATH']:
        rows = slot_eval(name, cells)
        all_rows.extend(rows)
        slot_p[name] = slot_max_p(rows)
        print(name, 'slot max p', slot_p[name])

    # ---------- defenitions/outputs
    score_header = ['slot', 'metric', 'contrast', 'cand', 'bench', 'n_cells', 'n_targets', 'n_years', 'scheduled_positions',
                    'paired_coverage', 'revision_share', 'MAE_cand', 'MAE_bench', 'MAE_gain_pct', 'RMSE_cand', 'RMSE_bench',
                    'bias_cand', 'bias_bench', 'MAPE_cand', 'MAPE_bench', 'MAPE_cand_absact_ge_0p5', 'R2_oos', 'R2_lo', 'R2_hi',
                    'D_lo', 'D_hi', 'valid_draws', 'block_len', 'effective_blocks', 'loto_min_gain', 'loto_all_positive',
                    'loto_detail', 'feature_eligible_gain_vs_bench', 'duplicate_contrast', 'degenerate', 'status', 'p_raw']
    def cell_out(v):
        if isinstance(v, str):
            return v
        if isinstance(v, bool):
            return str(v)
        if isinstance(v, (int, np.integer)):
            return str(v)
        return fmt(float(v))
    wr('scores.csv', score_header, [[cell_out(r[k]) for k in score_header] for r in all_rows])

    # ---------- raw p registry (6 primary for IND)
    raw_rows = [['explanatory_claim', 'H-IND claim block (factor)', fmt(claim_p), 'n=%d' % fit_ex['n'], 'signed_coef=%s' % fmt(float(aug['beta'][-1]), 4)],
                ['explanatory_stability', 'H-IND pooled era interaction', '1.000000', 'unavailable', stab['reason']]]
    for name in ['EVE', 'H1', 'H4', 'PATH']:
        p, flaw = slot_p[name]
        rk = [r for r in all_rows if r['slot'] == name]
        raw_rows.append([name, 'max over applicable contrasts', fmt(p), 'design_flaw_any=%s' % flaw,
                         '; '.join('%s/%s=%s' % (r['metric'], r['contrast'], fmt(r['p_raw'])) for r in rk)])
    wr('raw_p.csv', ['registry_slot', 'definition', 'raw_p', 'note', 'contrast_detail'], raw_rows)

    # ---------- forecasts (all cells)
    fh = ['clock', 'issue', 'origin', 'target', 'h', 'actual_NIR', 'actual_PPNR', 'base_NIR_B', 'no_claim', 'candidate_aug',
          'RL_NIR', 'SR_NIR', 'F_NIR', 'F_PPNR', 'cand_PPNR', 'RL_PPNR', 'SR_PPNR', 'delta_aug_minus_nc', 'feature_available',
          'factor', 'n_banks', 'banks', 'factor_lag', 'release_gap_days_to_EVE', 'issue_cutoff_utc', 'F_origin_h_match', 'n_train', 'fit_status',
          'reason', 'F_h1_reference_on_EVE_dates_NIR(Q-only,descriptive)', 'F_h1_reference_on_EVE_dates_PPNR(Q-only,descriptive)']
    fr = []
    for c in cells:
        fr.append([c['clock'], c['issue'], qlab(c['origin']), qlab(c['target']), c['h'], fmt(c['actual']), fmt(c['actual_ppnr']),
                   fmt(c['rl']),
                   fmt(c['nc']), fmt(c['cand']), fmt(c['rl']), fmt(c['sr']), fmt(c['f_nir']), fmt(c['f_ppnr']),
                   fmt(c['cand_ppnr']), fmt(c['rl_ppnr']), fmt(c['sr_ppnr']), fmt(c['dlt']), c['feat'],
                   fmt(c['factor']), c['n_banks'], c['banks'], fmt(c['lag'], 0) if not math.isnan(c['lag']) else 'NA',
                   fmt(c['gap_days'], 3), c['eve_cut'], (1 if c['clock'] == 'Q' else 'NA'), c['n_train'], c['fit_status'], c['reason'],
                   fmt(c['rl_ref_nir']), fmt(c['rl_ref_ppnr'])])
    wr('forecasts.csv', fh, fr)

    # ---------- fits log (aug/nc)
    fl = []
    for c in cells:
        fl.append([c['clock'], c['issue'], qlab(c['tq']), c['h'], c['n_train'], c['fit_status'], c['reason'],
                   c['feat'], fmt(c['dlt'])])
    wr('fit.csv', ['clock', 'issue', 'target', 'h', 'n_train', 'fit_status', 'reason', 'feature_available', 'delta_aug_minus_nc'], fl)

    # ---------- grid counts
    gc = []
    for name in ['EVE', 'H1', 'H4', 'PATH']:
        filt = SLOTS[name][0]
        sel = [c for c in cells if filt(c)]
        reasons = {}
        for c in sel:
            reasons[c['reason'] or 'fit'] = reasons.get(c['reason'] or 'fit', 0) + 1
        gc.append([name, len(sel), sum(c['feat'] for c in sel), sum(1 for c in sel if c['fit_status'] == 'fit'),
                   json.dumps(reasons)])
    wr('grid_counts.csv', ['slot', 'scheduled_cells', 'feature_available', 'fitted', 'fallback_reasons'], gc)

    # ---------- EVE release-gap diagnostic (descriptive)
    eve = [c for c in cells if c['clock'] == 'EVE' and not math.isnan(c['gap_days'])]
    bins = [('<=7d', 0, 7), ('7-14d', 7, 14), ('14-30d', 14, 30), ('>30d', 30, 1e9)]
    gd = []
    for lab, lo, hi_ in bins:
        s = [c for c in eve if lo < c['gap_days'] <= hi_] if lo > 0 else [c for c in eve if c['gap_days'] <= hi_]
        if not s:
            gd.append([lab, 0, 'NA', 'NA']); continue
        g = np.mean([abs(c['rl'] - c['actual']) for c in s]) - np.mean([abs(c['cand'] - c['actual']) for c in s])
        gd.append([lab, len(s), fmt(float(np.mean([c['gap_days'] for c in s])), 2), fmt(float(g))])
    wr('eve_release_gap_diagnostic.csv', ['gap_bucket', 'n_EVE_cells', 'mean_gap_days', 'MAE_gain_RL_minus_cand_usd_bn(descriptive)'], gd)

    # ---------- stale-factor EVE sensitivity (zero selection weight)
    sc = [c for c in stale_cells if c['clock'] == 'EVE']
    st_rows = []
    for lab, ck, bk in [('stale_u=t-1_vs_RL', 'cand', 'rl'), ('stale_u=t-1_vs_noclaim', 'cand', 'nc')]:
        a = np.array([abs(c[ck] - c['actual']) for c in sc]); b = np.array([abs(c[bk] - c['actual']) for c in sc])
        st_rows.append([lab, len(sc), fmt(float(a.mean())), fmt(float(b.mean())), fmt(float(100 * (1 - a.mean() / b.mean())))])
    wr('eve_stale_factor_sensitivity.csv', ['contrast', 'n', 'MAE_cand', 'MAE_bench', 'gain_pct(descriptive,zero_weight)'], st_rows)

    # ---------- F h1 reference on EVE dates (Q-only, descriptive)
    fref = [[c['issue'], qlab(c['target']), fmt(c['actual']), fmt(c['rl_ref_nir']), fmt(c['actual'] - c['rl_ref_nir']) if not math.isnan(c['rl_ref_nir']) else 'NA']
            for c in cells if c['clock'] == 'EVE' and not math.isnan(c['rl_ref_nir'])]
    wr('F_h1_reference_on_EVE_dates_descriptive.csv', ['EVE_issue', 'target', 'actual_NIR', 'F_h1_NIR(Q, descriptive, zero weight)', 'error'], fref)

    # ---------- path views
    wr('path_cumulative.csv', ['origin', 'n_leads', 'cum_cand_PPNR', 'cum_F_PPNR', 'cum_RL_PPNR', 'cum_SR_PPNR', 'cum_actual_PPNR',
                               'cum_error_cand', 'cum_error_F'], path_views(cells))

    # ---------- definition-break sensitivity (descriptive)
    drop = set()
    for (b, m, q) in I['breaks']:
        if m in ('equity', 'ib'):
            drop.add((b, q, m))
    cells_d = build_cells(I, drop=frozenset(drop))
    ex_d = explanatory_rows(I, drop=frozenset(drop))
    fit_d = explanatory_fit(ex_d)
    sens = []
    for name in ['EVE', 'H1', 'H4', 'PATH']:
        rows = slot_eval(name, cells_d)
        for r in rows:
            if r['metric'] == 'NIR' and r['contrast'] in ('vs_RL', 'vs_noclaim', 'vs_F') or (r['metric'] == 'PPNR' and r['contrast'] == 'vs_RL'):
                sens.append(['with_break_rows_removed', name, r['metric'], r['contrast'], r['n_cells'], fmt(r['MAE_cand']), fmt(r['MAE_bench']), fmt(r['MAE_gain_pct'])])
    for name in ['EVE', 'H1', 'H4', 'PATH']:
        rows = slot_eval(name, cells)
        for r in rows:
            if r['metric'] == 'NIR' and r['contrast'] in ('vs_RL', 'vs_noclaim', 'vs_F') or (r['metric'] == 'PPNR' and r['contrast'] == 'vs_RL'):
                sens.append(['as_delivered', name, r['metric'], r['contrast'], r['n_cells'], fmt(r['MAE_cand']), fmt(r['MAE_bench']), fmt(r['MAE_gain_pct'])])
    wr('definition_break_sensitivity_descriptive.csv', ['variant', 'slot', 'metric', 'contrast', 'n_cells', 'MAE_cand', 'MAE_bench', 'MAE_gain_pct'], sens)
    if fit_d:
        print('break-removed explanatory claim coef', fmt(float(fit_d['aug']['beta'][-1])), 'p', fmt(float(fit_d['aug']['p'][-1])), 'n', fit_d['n'])

    # ---------- coverage per quarter
    cov = []
    for q in range(qidx('2014 Q1'), HI + 1):
        bk_ = [b for b in BANKS if all((b, q, m) in I['peers'] for m in ('equity', 'ib'))]
        cov.append([qlab(q), len(bk_), ','.join(bk_), I['panel_status'].get((BANKS[0], q, 'equity'), '')])
    wr('peer_coverage_recomputed.csv', ['quarter', 'n_banks_usable_both_metrics', 'banks', 'GS_equity_status_example'], cov)


    # ---------- path per-lead and guardrails
    pl_rows = []
    for h_ in range(1, 10):
        cs = [c for c in cells if c['clock'] == 'Q' and c['h'] == h_]
        ae = lambda k: np.mean([abs(c[k] - c['actual_ppnr']) for c in cs])
        pl_rows.append([h_, len(cs), fmt(float(ae('cand_ppnr'))), fmt(float(ae('base_ppnr'))), fmt(float(ae('rl_ppnr'))), fmt(float(ae('sr_ppnr')))])
    wr('path_by_lead_PPNR_MAE.csv', ['h', 'n_origins', 'MAE_cand_PPNR', 'MAE_F_PPNR', 'MAE_RL_PPNR', 'MAE_SR_PPNR'], pl_rows)
    qc = [c for c in cells if c['clock'] == 'Q']
    mnir_f = np.mean([abs(c['f_nir'] - c['actual']) for c in qc])
    mnir_c = np.mean([abs(c['cand_path_nir'] - c['actual']) for c in qc])
    wr('path_guardrails.csv', ['component', 'MAE_candidate', 'MAE_same_regulatory_base_F', 'change_pct', 'limit_pct', 'pass'],
       [['NIR (F NIR + aug-minus-nc revision)', fmt(float(mnir_c)), fmt(float(mnir_f)), fmt(float(100 * (mnir_c / mnir_f - 1))), '10', str(bool(mnir_c / mnir_f - 1 <= 0.10))],
        ['NII (unchanged F)', fmt(0.0), fmt(0.0), '0.0', '10', 'True'],
        ['NIE (unchanged F)', fmt(0.0), fmt(0.0), '0.0', '10', 'True']])
    if stab.get('post_fit'):
        pf = stab['post_fit']['aug']
        wr('explanatory_post2017_era_descriptive.csv', ['term', 'coef', 'ci95_lo', 'ci95_hi', 'p_t(descriptive only)'],
           [[nm, fmt(float(pf['beta'][i])), fmt(float(pf['lo'][i])), fmt(float(pf['hi'][i])), fmt(float(pf['p'][i]))] for i, nm in enumerate(names)])
        print('post-2017 era n', stab['n_post'], 'claim coef', fmt(float(pf['beta'][-1])), 'p', fmt(float(pf['p'][-1])))

    with open(os.path.join(OUT, 'run_summary.json'), 'w') as f:
        json.dump(dict(usable_peer_rows=usable, recon_max_abs=I['recon_max_abs'], gate_stats=I['gate_stats'],
                       explanatory=ex_summary, slot_p={k: v[0] for k, v in slot_p.items()},
                       slot_design_flaw={k: v[1] for k, v in slot_p.items()}), f, indent=2, default=str)
    print('done')


if __name__ == '__main__':
    main()
