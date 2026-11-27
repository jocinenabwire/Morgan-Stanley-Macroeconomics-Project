"""H-TRD training run (Haiku 5.5 high). Target A = NIR_trading_A220 (Y-9C, USD bn per quarter).
Feature block: Delta log Cboe shares_avg_session and Delta log VIX mean (quarterly, market tape).
Writes training outputs only. Every input passes load_inputs.py's leading-key gate (<= 2024 Q2).
The test period (2024 Q3+) is not read, not scored, not frozen here. No multiplicity decision is taken here."""
import os, json, math, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from load_inputs import (load_y9c, load_clock, load_market, load_no_volume, load_F, sha256, qlabel, qkey)

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # .../runs/H-TRD
SEED = 20261127
NB = 10000
LAGS = 4
LAM = 1.0
MIN_ROWS, MAX_ROWS = 16, 24
HOLIDAY_TOL = 4           # max weekday dates with no Cboe volume row for a quarter to count as complete
GATE_GAIN, GATE_NIR, VALID_MIN = 5.0, 10.0, 0.95

def N(y, q): return y * 4 + (q - 1)
def K(n): return (n // 4, n % 4 + 1)
def lab(n): return qlabel(K(n))
def qoy(n): return n % 4 + 1

Y, rejY, hY = load_y9c()
CL, rejC, hC = load_clock()
MK, rejM, hM = load_market()
NV, rejN, hN = load_no_volume()
F, rejF, hF = load_F()
REJECTED = dict(y9c=rejY, clock=rejC, market=rejM, no_volume=rejN, f_train=rejF)

A = {N(*k): Y[k]["A220"] for k in Y}
IIn = {N(*k): Y[k]["II"] for k in Y}
IEn = {N(*k): Y[k]["IE"] for k in Y}
NIRn = {N(*k): Y[k]["NIR"] for k in Y}
NIEn = {N(*k): Y[k]["NIE"] for k in Y}
NIIn = {N(*k): Y[k]["NII"] for k in Y}
PPn = {N(*k): Y[k]["PPNR"] for k in Y}
START, END = N(2009, 1), N(2024, 2)
assert min(A) == START and max(A) == END and len(A) == 62

S = {N(*k): MK[k]["shares"] for k in MK}
V = {N(*k): MK[k]["vix"] for k in MK}
OBS = {N(*k): MK[k]["obs_days"] for k in MK}

FN = {}
for (o, h), d in F.items():
    FN[(N(*o), h)] = dict(d, tn=N(*d["target"]), on=N(*o))
assert len(FN) == 180 and max(v["tn"] for v in FN.values()) == END

# identity checks (Y-9C and F)
maxdev_y = max(abs(IIn[n] - IEn[n] + NIRn[n] - NIEn[n] - PPn[n]) for n in A)
maxdev_F = max(abs(d["II"] - d["IE"] + d["NIR"] - d["NIE"] - d["PPNR_F"]) for d in FN.values())
assert maxdev_y < 1e-6 and maxdev_F < 1e-6, (maxdev_y, maxdev_F)

# ---------- market tape: weekday calendar, no-volume gaps and completeness ----------
def weekdays_in(y, q):
    d = dt.date(y, 3 * (q - 1) + 1, 1)
    end = dt.date(y + 1, 1, 1) if q == 4 else dt.date(y, 3 * q + 1, 1)
    out = 0
    while d < end:
        if d.weekday() < 5:
            out += 1
        d += dt.timedelta(1)
    return out

WKD, GAP, TAPE_CHECK = {}, {}, []
for n in sorted(set(list(S) + [N(2009, 1)])):
    if n < N(2008, 1) or n > END:
        continue
    y, q = K(n)
    wk = weekdays_in(y, q)
    wnv = [x for x in NV.get((y, q), []) if dt.date.fromisoformat(x).weekday() < 5]
    WKD[n], GAP[n] = wk, len(wnv)
    if n >= START:
        TAPE_CHECK.append(dict(quarter=lab(n), weekdays=wk, weekday_no_volume=len(wnv), obs_days=OBS[n],
                               reconciles=(wk - len(wnv) == OBS[n])))
tape_ok_q = {}
for n in range(N(2008, 1), END + 1):
    ok = (n in S and S[n] is not None and V.get(n) is not None and n in GAP
          and GAP[n] <= HOLIDAY_TOL and WKD[n] - GAP[n] == OBS.get(n, -1) and OBS.get(n, 0) > 0)
    tape_ok_q[n] = bool(ok)
COMPLETE = tape_ok_q
def tape_pair(n):
    """change at n is usable only if quarters n and n-1 are both complete (comparable consecutive prior quarter)."""
    return COMPLETE.get(n, False) and COMPLETE.get(n - 1, False)

dS, dV = {}, {}
for n in range(START, END + 1):
    if tape_pair(n):
        dS[n] = math.log(S[n]) - math.log(S[n - 1])
        dV[n] = math.log(V[n]) - math.log(V[n - 1])

def dA(n):
    return A[n] - A[n - 1] if (n in A and (n - 1) in A) else None

# ---------- clocks ----------
EVE_T = {}
for k, v in CL.items():
    n = N(*k)
    if v["ms_results_date"]:
        cut_date = dt.date.fromisoformat(v["eve_cutoff_ny"][:10])
        q_end = dt.date.fromisoformat(v["quarter_end"])
        EVE_T[n] = dict(cutoff=v["eve_cutoff_ny"], cut_after_qend=bool(q_end < cut_date))
assert len(EVE_T) == 42 and min(EVE_T) == N(2014, 1) and max(EVE_T) == END

# ---------- feature constructors (information set = data dated on/before the issue cutoff) ----------
def feat_Q(o):
    """Q clock: latest market quarter m<=o whose tape change is usable (quarter-end o is the cutoff)."""
    m = o
    while m >= START:
        if m in dS:
            return m
        m -= 1
    return None

def feat_EVE(T):
    """EVE clock: only the target-quarter tape (no step-back). Unavailable -> fallback B."""
    if T in dS and T in EVE_T and EVE_T[T]["cut_after_qend"]:
        return T
    return None

def sr_index(o, t):
    m = o
    while qoy(m) != qoy(t):
        m -= 1
    return m if m in A else None

# ---------- ridge fit (scaled slopes penalised, unpenalised intercept and season dummies) ----------
def fit_ridge(rows, with_claim):
    n = len(rows)
    if n < MIN_ROWS:
        return dict(status="fallback", reason="insufficient_rows(%d<%d)" % (n, MIN_ROWS), n=n)
    y = np.array([r["y"] for r in rows])
    qy = np.array([r["qy"] for r in rows])
    U = np.column_stack([np.ones(n), (qy == 2), (qy == 3), (qy == 4)]).astype(float)
    if np.linalg.matrix_rank(U) < 4:
        return dict(status="fallback", reason="seasonal_unidentified", n=n)
    cont = {"dA": np.array([r["dA"] for r in rows], dtype=float)}
    if with_claim:
        cont["dS"] = np.array([r["dS"] for r in rows], dtype=float)
        cont["dV"] = np.array([r["dV"] for r in rows], dtype=float)
    flags, active, stats_ = [], [], {}
    for nm, v in cont.items():
        sd = v.std(ddof=0)
        if not np.isfinite(sd) or sd == 0:
            flags.append("%s_zero_variance_slope_set_0" % nm)
        else:
            active.append(nm)
            stats_[nm] = (v.mean(), sd)
    Z = np.column_stack([(cont[nm] - stats_[nm][0]) / stats_[nm][1] for nm in active]) if active else np.zeros((n, 0))
    X = np.column_stack([U, Z])
    Lam = np.diag([0.0] * 4 + [LAM] * len(active))
    beta = np.linalg.solve(X.T @ X + Lam, X.T @ y)
    fitted = X @ beta
    sse = ((y - fitted) ** 2).sum(); sst = ((y - y.mean()) ** 2).sum()
    r2 = 1 - sse / sst if sst > 0 else float("nan")
    p = X.shape[1]
    adj = 1 - (1 - r2) * (n - 1) / (n - p) if (sst > 0 and n - p > 0) else float("nan")
    raw = {nm: beta[4 + j] / stats_[nm][1] for j, nm in enumerate(active)}
    return dict(status="fit", reason=";".join(flags), n=n, beta=beta, active=active, stats=stats_, r2=r2, adj=adj,
                raw=raw, first_target=min(r["t"] for r in rows), last_target=max(r["t"] for r in rows))

def predict(fit, vals, qy):
    if fit["status"] != "fit":
        return None
    b = fit["beta"]
    val = b[0] + b[1] * (qy == 2) + b[2] * (qy == 3) + b[3] * (qy == 4)
    for j, nm in enumerate(fit["active"]):
        v = vals[nm]
        if v is None:
            return None
        mu, sd = fit["stats"][nm]
        val += b[4 + j] * (v - mu) / sd
    return val

def train_rows_Q(o, h):
    """Issue rows for lead h at origin op (target tp = op+h <= o, label matured by origin o)."""
    rows = []
    for op in range(N(2009, 2), o - h + 1):
        tp = op + h
        if tp > o or tp not in A or op not in A:
            continue
        fq = feat_Q(op)
        dao = dA(op)
        if fq is None or dao is None:
            continue
        rows.append(dict(o=op, t=tp, y=A[tp] - A[op], dA=dao, dS=dS[fq], dV=dV[fq], qy=qoy(tp), fq=fq))
    return sorted(rows, key=lambda r: r["o"])[-MAX_ROWS:]

def train_rows_EVE(T):
    """Issue rows at the EVE clock of each prior target tp (origin tp-1, label tp-1 -> tp), tp in [2014Q1, T-1]."""
    rows = []
    for tp in range(N(2014, 1), T):
        if tp not in A or (tp - 1) not in A or (tp - 2) not in A:
            continue
        fe = feat_EVE(tp)
        if fe is None:
            continue
        rows.append(dict(o=tp - 1, t=tp, y=A[tp] - A[tp - 1], dA=A[tp - 1] - A[tp - 2], dS=dS[fe], dV=dV[fe], qy=qoy(tp), fq=fe))
    return sorted(rows, key=lambda r: r["t"])[-MAX_ROWS:]

# ---------- explanatory OLS with Bartlett HAC (lag 4 calendar quarters), n/(n-k) corrected ----------
def ols_hac(y, X, qidx, L=LAGS):
    n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    e = y - X @ b
    sse = e @ e; sst = ((y - y.mean()) ** 2).sum()
    r2 = 1 - sse / sst
    adj = 1 - (1 - r2) * (n - 1) / (n - k)
    u = X * e[:, None]
    S_ = u.T @ u
    pos = {int(q): i for i, q in enumerate(qidx)}
    for j in range(1, L + 1):
        w = 1 - j / (L + 1)
        G = np.zeros((k, k))
        for i, q in enumerate(qidx):
            s = pos.get(int(q) - j)
            if s is not None:
                G += np.outer(u[i], u[s])
        S_ += w * (G + G.T)
    V_ = XtXi @ S_ @ XtXi * n / (n - k)
    se = np.sqrt(np.diag(V_))
    tc = stats.t.ppf(0.975, n - k)
    return dict(b=b, se=se, lo=b - tc * se, hi=b + tc * se, r2=r2, adj=adj, n=n, k=k, V=V_, e=e, tc=tc)

def wald_p(res, idx):
    bR = res["b"][idx]; VR = res["V"][np.ix_(idx, idx)]
    W = float(bR @ np.linalg.solve(VR, bR))
    return W, float(stats.chi2.sf(W, len(idx)))

def explanatory():
    recs = []
    for n in range(N(2009, 3), END + 1):   # t from 2009 Q3 (needs lagged change and both tapes)
        assert n in dS and dA(n - 1) is not None
        recs.append(dict(n=n, qy=qoy(n), y=dA(n), lag=dA(n - 1), dS=dS[n], dV=dV[n],
                         post=int(n >= N(2017, 1))))
    df = pd.DataFrame(recs)
    assert len(df) == 60, len(df)
    qy = df.qy.values
    D = np.column_stack([np.ones(len(df)), (qy == 2), (qy == 3), (qy == 4), df.lag.values]).astype(float)
    Xa = np.column_stack([D, df.dS.values, df.dV.values])
    yv = df.y.values; qidx = df.n.values
    res_nc = ols_hac(yv, D, qidx)
    res_a = ols_hac(yv, Xa, qidx)
    names_nc = ["const", "Q2", "Q3", "Q4", "dA_lag1"]
    names_a = names_nc + ["dlogShares", "dlogVIX"]
    W, pW = wald_p(res_a, [5, 6])
    out = []
    out.append(dict(model="full_sample_no_claim", sample="2009Q3-2024Q2", n=res_nc["n"], k=res_nc["k"], adj_r2=res_nc["adj"], r2=res_nc["r2"], note=""))
    out.append(dict(model="full_sample_augmented", sample="2009Q3-2024Q2", n=res_a["n"], k=res_a["k"], adj_r2=res_a["adj"], r2=res_a["r2"],
                    note="claim block Wald chi2(2)=%.3f p=%.4f; delta adj R2 = %.4f" % (W, pW, res_a["adj"] - res_nc["adj"])))
    coef_rows = []
    for i, nm in enumerate(names_a):
        coef_rows.append(dict(model="full_sample_augmented", sample="2009Q3-2024Q2", term=nm, coef=res_a["b"][i], se_hac=res_a["se"][i],
                              ci_lo=res_a["lo"][i], ci_hi=res_a["hi"][i], n=res_a["n"]))
    era = {"2009Q3-2016Q4": df.n <= N(2016, 4), "2017Q1-2024Q2": df.n >= N(2017, 1)}
    era_rows = []
    for en, msk in era.items():
        m = msk.values
        if m.sum() < 12 or (m.sum() - 7) < 6:
            raise SystemExit("era support failed for " + en)
        rn = ols_hac(yv[m], D[m], qidx[m]); ra = ols_hac(yv[m], Xa[m], qidx[m])
        Wc, pc = wald_p(ra, [5, 6])
        era_rows.append(dict(model="era_augmented", sample=en, n=ra["n"], k=ra["k"], df_resid=ra["n"] - ra["k"], adj_r2=ra["adj"], r2=ra["r2"],
                             adj_r2_no_claim=rn["adj"], delta_adj_r2=ra["adj"] - rn["adj"],
                             dlogShares_coef=ra["b"][5], dlogShares_ci_lo=ra["lo"][5], dlogShares_ci_hi=ra["hi"][5],
                             dlogVIX_coef=ra["b"][6], dlogVIX_ci_lo=ra["lo"][6], dlogVIX_ci_hi=ra["hi"][6],
                             claim_block_wald_p=pc, note="within-era full spec, HAC lag 4"))
    post = df.post.values.astype(float)
    Xp = np.column_stack([Xa, Xa * post[:, None]])   # 14 columns; claim x post = indices 12 and 13
    rp = ols_hac(yv, Xp, qidx)
    Wi, pi = wald_p(rp, [12, 13])
    stab = dict(model="pooled_interaction", sample="2009Q3-2024Q2", n=rp["n"], k=rp["k"], df_resid=rp["n"] - rp["k"],
                dlogShares_era_A=rp["b"][5], dlogShares_era_A_ci=(rp["lo"][5], rp["hi"][5]),
                dlogVIX_era_A=rp["b"][6], dlogVIX_era_A_ci=(rp["lo"][6], rp["hi"][6]),
                dlogShares_diff_post=rp["b"][12], dlogShares_diff_ci=(rp["lo"][12], rp["hi"][12]),
                dlogVIX_diff_post=rp["b"][13], dlogVIX_diff_ci=(rp["lo"][13], rp["hi"][13]),
                stab_wald_chi2=Wi, stab_p=pi)
    desc = []
    for en, lo_, hi_ in [("2009Q1-2016Q4", N(2009, 1), N(2016, 4)), ("2017Q1-2024Q2", N(2017, 1), N(2024, 2))]:
        ns = list(range(lo_, hi_ + 1))
        desc.append(dict(regime=en, n_quarters=len(ns), A220_median=float(np.median([A[n] for n in ns])),
                         A220_mean=float(np.mean([A[n] for n in ns])), A220_sd=float(np.std([A[n] for n in ns], ddof=1)),
                         dlogShares_mean=float(np.mean([dS[n] for n in ns if n in dS])),
                         dlogVIX_mean=float(np.mean([dV[n] for n in ns if n in dV])), denominator_note="USD bn; quarters with Y-9C A220 and usable tape"))
    b_s, lo_s, hi_s = res_a["b"][5], res_a["lo"][5], res_a["hi"][5]
    b_v, lo_v, hi_v = res_a["b"][6], res_a["lo"][6], res_a["hi"][6]
    sign_note = dict(shares_slope=b_s, shares_ci=(lo_s, hi_s), shares_expected="+", shares_sign_matches=bool(b_s > 0),
                     shares_ci_excludes_zero=bool(lo_s > 0 or hi_s < 0),
                     vix_slope=b_v, vix_ci=(lo_v, hi_v), vix_expected="two-sided", vix_ci_excludes_zero=bool(lo_v > 0 or hi_v < 0))
    return out, coef_rows, era_rows, stab, desc, sign_note, pW, pi, res_a, res_nc, df

# ================= cells =================
def build_cells():
    cells = []
    for o in range(N(2017, 2), N(2022, 1) + 1):          # primary matched Q grid (F origins)
        for h in range(1, 10):
            cells.append(dict(grid="Q_primary", clock="Q", o=o, h=h))
    for o in range(N(2022, 2), N(2024, 1) + 1):          # secondary h1 (zero promotion weight)
        cells.append(dict(grid="Q_secondary", clock="Q", o=o, h=1))
    for o in range(N(2022, 2), N(2023, 2) + 1):          # secondary h4
        cells.append(dict(grid="Q_secondary", clock="Q", o=o, h=4))
    for T in range(N(2018, 1), N(2024, 2) + 1):          # EVE targets 2018Q1-2024Q2, origin T-1
        assert T in EVE_T, "EVE clock missing for %s" % lab(T)
        cells.append(dict(grid="EVE", clock="EVE", o=T - 1, h=1, T=T))
    for c in cells:
        c["t"] = c["o"] + c["h"] if c["clock"] == "Q" else c["T"]
        assert c["t"] <= END, "target beyond 2024 Q2 cutoff"
    return cells

def score_cell(c):
    o, h, t = c["o"], c["h"], c["t"]
    B = A[o]
    msr = sr_index(o, t)
    SR = A[msr] if msr is not None else None
    if c["clock"] == "Q":
        fq = feat_Q(o)
        rows = train_rows_Q(o, h)
        issue_time = lab(o) + " quarter-end 23:59:59 America/New_York"
        feat_qlabel = lab(fq) if fq is not None else ""
        feat_lag = (o - fq) if fq is not None else np.nan
    else:
        fq = feat_EVE(t)
        rows = train_rows_EVE(t)
        issue_time = EVE_T[t]["cutoff"]
        feat_qlabel = lab(fq) if fq is not None else ""
        feat_lag = 0 if fq is not None else np.nan
    dao = dA(o)
    feat_avail = (fq is not None) and (dao is not None)
    fa = fit_ridge(rows, True)
    fn = fit_ridge(rows, False)
    claim_active = fa["status"] == "fit" and ("dS" in fa["active"]) and ("dV" in fa["active"])
    if fa["status"] != "fit":
        aug = nc = B; status = "fallback"; reason = fa["reason"]
    elif not feat_avail:
        aug = nc = B; status = "fallback"; reason = "issue_feature_unavailable"
    else:
        vals = dict(dA=dao, dS=dS[fq], dV=dV[fq])
        aug = B + predict(fa, vals, qoy(t))
        nc = B + predict(fn, vals, qoy(t))
        status = "fit"
        reason = (("" if claim_active else "claim_slope_not_active_in_fit_window;") + fa["reason"]).strip(";")
    feature_eligible = bool(status == "fit" and claim_active and feat_avail)
    rec = dict(grid=c["grid"], clock=c["clock"], origin=lab(o), target=lab(t), h=h, target_year=K(t)[0],
               issue_time=issue_time, evidence_label=("assumption_based_eve_and_association_market_clock" if c["clock"] == "EVE"
                                                    else "association_market_clock_Q_pseudo_real_time"),
               feature_quarter=feat_qlabel, feature_lag_quarters=feat_lag,
               n_train=fa["n"], train_first_target=(lab(rows[0]["t"]) if rows else ""),
               train_last_target=(lab(rows[-1]["t"]) if rows else ""),
               fit_status=status, fallback_or_zero_reason=reason, feature_available=bool(feat_avail),
               feature_eligible=feature_eligible,
               actual_A=A[t], RL_A=B, SR_A=(A[msr] if msr is not None else np.nan),
               SR_quarter=(lab(msr) if msr is not None else ""),
               noclaim_A=nc, candidate_A=aug, dA_origin=(dao if dao is not None else np.nan),
               dS_issue=(dS[fq] if fq is not None else np.nan), dV_issue=(dV[fq] if fq is not None else np.nan))
    if fa["status"] == "fit":
        rec.update(aug_r2_in=fa["r2"], aug_adj_r2_in=fa["adj"], nc_r2_in=fn["r2"], nc_adj_r2_in=fn["adj"],
                   aug_slope_dA_raw=fa["raw"].get("dA", np.nan), aug_slope_dS_raw=fa["raw"].get("dS", np.nan),
                   aug_slope_dV_raw=fa["raw"].get("dV", np.nan), nc_slope_dA_raw=fn["raw"].get("dA", np.nan))
    d_claim = aug - nc
    rec["claim_revision_delta"] = d_claim
    rec.update(actual_PPNR=PPn[t], actual_NIR=NIRn[t], actual_NII=NIIn[t], actual_NIE=NIEn[t],
               RL_PPNR=PPn[o], RL_NIR=NIRn[o], SR_PPNR=(PPn[msr] if msr is not None else np.nan),
               SR_NIR=(NIRn[msr] if msr is not None else np.nan))
    if c["clock"] == "Q":
        if (o, h) in FN:
            fd = FN[(o, h)]
            base_src = "F_frozen_training_cell"
            rec.update(F_match=True, F_II=fd["II"], F_IE=fd["IE"], F_NIR=fd["NIR"], F_NIE=fd["NIE"],
                       F_NII=fd["II"] - fd["IE"], F_PPNR=fd["PPNR_F"],
                       base_NIR=fd["NIR"], base_PPNR=fd["PPNR_F"])
        else:
            base_src = "none"
            rec.update(F_match=False, F_II=np.nan, F_IE=np.nan, F_NIR=np.nan, F_NIE=np.nan, F_NII=np.nan, F_PPNR=np.nan,
                       base_NIR=np.nan, base_PPNR=np.nan)
        rec["F_h1_ref_PPNR"] = np.nan; rec["F_h1_ref_NIR"] = np.nan
    else:
        base_src = "RL_components_prev_release_Y9C"
        rec.update(F_match="not_applicable_EVE", F_II=np.nan, F_IE=np.nan, F_NIR=np.nan, F_NIE=np.nan, F_NII=np.nan, F_PPNR=np.nan,
                   base_NIR=NIRn[o], base_PPNR=PPn[o])
        fr = FN.get((o, 1))
        rec["F_h1_ref_PPNR"] = fr["PPNR_F"] if fr else np.nan
        rec["F_h1_ref_NIR"] = fr["NIR"] if fr else np.nan
    rec["aggregate_base_src"] = base_src
    if base_src != "none":
        rec["candidate_NIR"] = rec["base_NIR"] + d_claim
        rec["candidate_PPNR"] = rec["base_PPNR"] + d_claim
        rec["NIE_cand"] = rec["F_NIE"] if c["clock"] == "Q" else NIEn[o]
        rec["NIR_identity_check"] = (rec["candidate_PPNR"] - rec["base_PPNR"]) - d_claim   # must be 0
    else:
        rec.update(candidate_NIR=np.nan, candidate_PPNR=np.nan, NIE_cand=np.nan, NIR_identity_check=np.nan)
    return rec

def cum_path(df):
    p = df[df.grid == "Q_primary"].copy()
    rows = []
    for o, g in p.groupby("origin"):
        g = g.sort_values("h")
        if len(g) == 9:
            rows.append(dict(origin=o, cum_PPNR_cand=g.candidate_PPNR.sum(), cum_PPNR_F=g.F_PPNR.sum(), cum_PPNR_actual=g.actual_PPNR.sum(),
                             cum_err_cand=(g.candidate_PPNR - g.actual_PPNR).sum(), cum_err_F=(g.F_PPNR - g.actual_PPNR).sum(),
                             cum_err_RL=(g.RL_PPNR - g.actual_PPNR).sum()))
    return pd.DataFrame(rows)

# ================= scoring =================
SLOTS = {
    "EVE": dict(filt=lambda d: d.grid == "EVE", block=4, spine=list(range(N(2018, 1), N(2024, 2) + 1)), scheduled=26,
                native=["RL", "SR", "NC"], agg=["PBASE", "PSR"], guard=True),
    "h1": dict(filt=lambda d: (d.grid == "Q_primary") & (d.h == 1), block=4, spine=list(range(N(2017, 3), N(2022, 2) + 1)), scheduled=20,
               native=["RL", "SR", "NC"], agg=["PF", "PRL", "PSR"], guard=True),
    "h4": dict(filt=lambda d: (d.grid == "Q_primary") & (d.h == 4), block=4, spine=list(range(N(2018, 2), N(2023, 1) + 1)), scheduled=20,
               native=["RL", "SR", "NC"], agg=["PF", "PRL", "PSR"], guard=True),
    "path": dict(filt=lambda d: (d.grid == "Q_primary"), block=9, spine=list(range(N(2017, 3), N(2024, 2) + 1)), scheduled=180,
                 native=[], agg=["PF", "PRL", "PSR"], guard=True),
    "h1_secondary": dict(filt=lambda d: (d.grid == "Q_secondary") & (d.h == 1), block=4, spine=list(range(N(2022, 3), N(2024, 2) + 1)), scheduled=8,
                         native=["RL", "SR", "NC"], agg=[], guard=False),
    "h4_secondary": dict(filt=lambda d: (d.grid == "Q_secondary") & (d.h == 4), block=4, spine=list(range(N(2023, 2), N(2024, 2) + 1)), scheduled=5,
                         native=["RL", "SR", "NC"], agg=[], guard=False),
}

CONTRAST_COLS = {
    "C_NC": ("candidate_A", "noclaim_A", "actual_A"),
    "C_RL": ("candidate_A", "RL_A", "actual_A"),
    "C_SR": ("candidate_A", "SR_A", "actual_A"),
    "PF": ("candidate_PPNR", "F_PPNR", "actual_PPNR"),
    "PRL": ("candidate_PPNR", "RL_PPNR", "actual_PPNR"),
    "PSR": ("candidate_PPNR", "SR_PPNR", "actual_PPNR"),
    "PBASE": ("candidate_PPNR", "base_PPNR", "actual_PPNR"),
    "NIR_G": ("candidate_NIR", "base_NIR", "actual_NIR"),
}
CONTRAST_NAME = {"RL": "C_RL", "SR": "C_SR", "NC": "C_NC", "PF": "PF", "PRL": "PRL", "PSR": "PSR", "PBASE": "PBASE"}
CONTRAST_LABEL = {"C_RL": "A220 vs RL", "C_SR": "A220 vs SR", "C_NC": "A220 vs no-claim (augmented-minus-no-claim)",
                  "PF": "PPNR vs F (aggregate base, Q)", "PRL": "PPNR vs aggregate RL", "PSR": "PPNR vs aggregate SR",
                  "PBASE": "PPNR vs aggregate base (EVE prior-release Y-9C components)"}

def slot_frame(df, slot_name, eligible_only):
    s = SLOTS[slot_name]
    d = df[s["filt"](df)].copy()
    if eligible_only:
        d = d[d.feature_eligible]
    contrasts = [CONTRAST_NAME[x] for x in s["native"] + s["agg"]]
    need = []
    for cn in contrasts:
        need += list(CONTRAST_COLS[cn])
    need = list(dict.fromkeys(need))
    d = d.dropna(subset=need)
    d["w"] = 1.0 / d.groupby("target").target.transform("count")
    d["tn"] = [N(int(t.split()[0]), int(t.split()[1][1])) for t in d.target]
    return d, contrasts

def metrics_for(d, cn):
    cc, bc, ac = CONTRAST_COLS[cn]
    e_c = d[cc] - d[ac]; e_b = d[bc] - d[ac]
    w = d.w
    W = w.sum()
    mae_c = float((w * e_c.abs()).sum() / W); mae_b = float((w * e_b.abs()).sum() / W)
    rmse_c = float(np.sqrt((w * e_c ** 2).sum() / W)); rmse_b = float(np.sqrt((w * e_b ** 2).sum() / W))
    me_c = float((w * e_c).sum() / W)
    sse_c = float((w * e_c ** 2).sum()); sse_b = float((w * e_b ** 2).sum())
    r2 = 1 - sse_c / sse_b if sse_b > 0 else float("nan")
    nz = d[ac].abs() > 0
    mape = float(((d.loc[nz, cc] - d.loc[nz, ac]).abs() / d.loc[nz, ac].abs() * w[nz]).sum() / w[nz].sum()) * 100 if nz.any() else float("nan")
    ge = d[ac].abs() >= 0.5
    mape_ge = float(((d.loc[ge, cc] - d.loc[ge, ac]).abs() / d.loc[ge, ac].abs() * w[ge]).sum() / w[ge].sum()) * 100 if ge.any() else float("nan")
    return dict(contrast=CONTRAST_LABEL[cn], n_cells=len(d), n_targets=d.target.nunique(), n_years=d.target_year.nunique(),
                MAE_cand=mae_c, MAE_bench=mae_b, D_MAE=mae_c - mae_b, gain_pct=(mae_b - mae_c) / mae_b * 100 if mae_b > 0 else float("nan"),
                RMSE_cand=rmse_c, RMSE_bench=rmse_b, ME_cand=me_c, OOS_R2=r2, MAPE_pct=mape, n_MAPE=int(nz.sum()),
                MAPE_pct_abs_ge_0p5=mape_ge, n_MAPE_ge0p5=int(ge.sum()))

def boot_seq(L, b, rng, B=NB):
    nb = math.ceil(L / b)
    starts = rng.integers(0, L, size=(B, nb))
    idx = (starts[:, :, None] + np.arange(b)[None, None, :]) % L
    return idx.reshape(B, nb * b)[:, :L]

def counts_from(seq, L):
    B = seq.shape[0]
    cnt = np.zeros((B, L), dtype=np.int64)
    np.add.at(cnt, (np.repeat(np.arange(B), seq.shape[1]), seq.ravel()), 1)
    return cnt.astype(float)

def paired_inference(d, cn, spine, seq, cnt):
    cc, bc, ac = CONTRAST_COLS[cn]
    L = len(spine); pos = {t: i for i, t in enumerate(spine)}
    W = np.zeros(L); Ac = np.zeros(L); Ab = np.zeros(L); Sc = np.zeros(L); Sb = np.zeros(L); yr = np.zeros(L, dtype=int)
    for _, r in d.iterrows():
        i = pos[r.tn]
        ec = r[cc] - r[ac]; eb = r[bc] - r[ac]
        W[i] += r.w; Ac[i] += r.w * abs(ec); Ab[i] += r.w * abs(eb); Sc[i] += r.w * ec * ec; Sb[i] += r.w * eb * eb
        yr[i] = K(r.tn)[0]
    Wt = W.sum()
    D = Ac.sum() / Wt - Ab.sum() / Wt
    denom = cnt @ W
    valid = denom > 0
    mc = (cnt @ Ac)[valid] / denom[valid]; mb = (cnt @ Ab)[valid] / denom[valid]
    Dstar = mc - mb
    nvalid = int(valid.sum())
    p = (1 + np.sum((Dstar - D) <= D)) / (1 + nvalid)
    sb = cnt @ Sb; sc = cnt @ Sc
    okr = sb > 0
    r2s = 1 - sc[okr] / sb[okr]
    lo, hi = np.percentile(Dstar, [2.5, 97.5])
    rlo, rhi = (np.percentile(r2s, [2.5, 97.5]) if len(r2s) else (np.nan, np.nan))
    loyo = {}
    for y in sorted(set(yr[W > 0])):
        m = (yr != y)
        Wm = W[m].sum()
        loyo[int(y)] = float(Ac[m].sum() / Wm - Ab[m].sum() / Wm) if Wm > 0 else float("nan")
    return dict(p=float(p), D=float(D), D_ci=(float(lo), float(hi)), R2_ci=(float(rlo), float(rhi)), n_valid=nvalid,
                valid_share=nvalid / NB, loyo=loyo, loyo_all_negative=all(v < 0 for v in loyo.values()))

def run_all():
    cells = build_cells()
    recs = [score_cell(c) for c in cells]
    return pd.DataFrame(recs)

def main():
    os.makedirs(OUT, exist_ok=True)
    rep = {"rejected_after_cutoff_records": REJECTED, "input_sha256": dict(y9c=hY, clock=hC, market=hM, no_volume=hN, f_train=hF)}
    # tape check
    tape = pd.DataFrame(TAPE_CHECK)
    tape["tape_complete_rule"] = [bool(COMPLETE.get(N(int(q.split()[0]), int(q.split()[1][1])), False)) for q in tape.quarter]
    tape.to_csv(os.path.join(OUT, "tape_completeness_check.csv"), index=False)
    rep["tape"] = dict(quarters=len(tape), all_reconcile=bool(tape.reconciles.all()), all_complete=bool(tape.tape_complete_rule.all()),
                       max_weekday_gap=int(tape.weekday_no_volume.max()), min_obs_days=int(tape.obs_days.min()))
    # ---- explanatory ----
    out, coef_rows, era_rows, stab, desc, sign_note, pW, pi, res_a, res_nc, edf = explanatory()
    expl = pd.DataFrame(out + era_rows)
    expl.to_csv(os.path.join(OUT, "explanatory.csv"), index=False)
    pd.DataFrame(coef_rows).to_csv(os.path.join(OUT, "explanatory_coefficients.csv"), index=False)
    pd.DataFrame(desc).to_csv(os.path.join(OUT, "explanatory_descriptives.csv"), index=False)
    stab_row = {k: (str(v) if isinstance(v, tuple) else v) for k, v in stab.items()}
    pd.DataFrame([stab_row]).to_csv(os.path.join(OUT, "explanatory_stability_pooled.csv"), index=False)
    edf.assign(y=lambda x: x.y).to_csv(os.path.join(OUT, "explanatory_rows.csv"), index=False)
    rep["expl"] = dict(claim_p=pW, stab_p=pi, sign=sign_note, stab=stab)
    # ---- cells ----
    df = run_all()
    df.to_csv(os.path.join(OUT, "forecasts.csv"), index=False)
    fitcols = ["grid", "clock", "origin", "target", "h", "n_train", "train_first_target", "train_last_target", "fit_status",
               "fallback_or_zero_reason", "feature_available", "feature_eligible", "aug_slope_dA_raw", "aug_slope_dS_raw",
               "aug_slope_dV_raw", "nc_slope_dA_raw", "aug_r2_in", "aug_adj_r2_in", "nc_r2_in", "nc_adj_r2_in"]
    df[[c for c in fitcols if c in df.columns]].to_csv(os.path.join(OUT, "fit.csv"), index=False)
    cum = cum_path(df)
    cum.to_csv(os.path.join(OUT, "path_cumulative.csv"), index=False)
    cnt = df.groupby(["grid", "h"]).agg(cells=("origin", "size"), fit=("fit_status", lambda s: int((s == "fit").sum())),
                                        feature_eligible=("feature_eligible", "sum"),
                                        feature_available=("feature_available", "sum")).reset_index()
    cnt.to_csv(os.path.join(OUT, "grid_counts.csv"), index=False)
    fb = df[df.fit_status != "fit"][["grid", "origin", "target", "h", "fallback_or_zero_reason"]]
    fb.to_csv(os.path.join(OUT, "fallback_cells.csv"), index=False)
    # ---- slots ----
    score_rows, slot_summary = [], {}
    nc_elig = {}
    for sname, spec in SLOTS.items():
        L = len(spec["spine"]); b = spec["block"]
        rng = np.random.default_rng(SEED)
        seq = boot_seq(L, b, rng)
        cntm = counts_from(seq, L)
        for variant in ["full_grid_with_fallback", "feature_eligible"]:
            d, contrasts = slot_frame(df, sname, eligible_only=(variant == "feature_eligible"))
            if len(d) == 0:
                continue
            sched = spec["scheduled"]
            cov = dict(n_paired=len(d), scheduled=sched, coverage=len(d) / sched, n_targets=d.target.nunique(),
                       n_years=d.target_year.nunique(), feature_avail_share=float(d.feature_available.mean()),
                       n_feature_eligible=int(d.feature_eligible.sum()))
            if sname == "path":
                full9 = d.groupby("origin").h.nunique()
                cov["complete_nine_lead_origins"] = int((full9 == 9).sum())
            guard_cols = ["NIR_G"] if spec["guard"] else []
            for cn in contrasts + guard_cols:
                if cn == "NIR_G":
                    cc, bc, ac = CONTRAST_COLS["NIR_G"]
                    e_c = (d[cc] - d[ac]).abs(); e_b = (d[bc] - d[ac]).abs()
                    gr = float((d.w * e_c).sum() / (d.w * e_b).sum() - 1) * 100
                    score_rows.append(dict(slot=sname, variant=variant, contrast_code="NIR_GUARD",
                                           contrast="NIR MAE vs regulatory base (guardrail; +% = deterioration)",
                                           n_cells=len(d), n_targets=d.target.nunique(), MAE_cand=float((d.w * e_c).sum() / d.w.sum()),
                                           MAE_bench=float((d.w * e_b).sum() / d.w.sum()), gain_pct=-gr, deterioration_pct=gr))
                    continue
                m = metrics_for(d, cn)
                pinf = paired_inference(d, cn, spec["spine"], seq, cntm)
                row = dict(slot=sname, variant=variant, contrast_code=cn, **m)
                row.update(p_onesided=pinf["p"], D_ci_lo=pinf["D_ci"][0], D_ci_hi=pinf["D_ci"][1],
                           R2_ci_lo=pinf["R2_ci"][0], R2_ci_hi=pinf["R2_ci"][1], n_valid_draws=pinf["n_valid"],
                           valid_share=pinf["valid_share"], effective_blocks=math.ceil(L / b),
                           loyo_D={k: round(v, 5) for k, v in pinf["loyo"].items()},
                           loyo_all_negative=pinf["loyo_all_negative"])
                score_rows.append(row)
            slot_summary[(sname, variant)] = cov
        dn, _ = slot_frame(df, sname, eligible_only=True)
        if len(dn) and "C_NC" in CONTRAST_COLS:
            mm = metrics_for(dn, "C_NC")
            nc_elig[sname] = dict(n=mm["n_cells"], D_MAE_candidate_minus_nc=mm["D_MAE"], gain_pct=mm["gain_pct"])
    scores = pd.DataFrame(score_rows)
    scores.to_csv(os.path.join(OUT, "scores.csv"), index=False)
    rep["cov"] = {f"{k[0]}|{k[1]}": v for k, v in slot_summary.items()}
    rep["nc_eligible"] = nc_elig
    # ---- gates and raw p ----
    gate_rows, rp = [], {}
    for sname in ["EVE", "h1", "h4", "path"]:
        full = scores[(scores.slot == sname) & (scores.variant == "full_grid_with_fallback") & (scores.contrast_code != "NIR_GUARD")]
        guard = scores[(scores.slot == sname) & (scores.variant == "full_grid_with_fallback") & (scores.contrast_code == "NIR_GUARD")]
        g1 = slot_summary[(sname, "full_grid_with_fallback")]
        gate1_assump = bool((g1["coverage"] >= 0.75) and (g1["n_targets"] >= 16) and (g1["n_years"] >= 5) and (g1["feature_avail_share"] >= 0.75))
        if sname == "path":
            gate1_assump = gate1_assump and bool(g1.get("complete_nine_lead_origins", 0) >= 15)
        # strict PROGRAM clock (PROGRAM sec.2): market public-by is 'unknown' on every row of market_quarter_training.csv,
        # so every H-TRD slot is an association-only panel. EVE also lacks strict Y-9C public-by (strict_eve_verified = NO).
        gate1_strict = False
        notes_clock = ("market public-by unknown: association-only panel" +
                       ("; Y-9C public-by assumption-based (deadline), strict_eve_verified = NO" if sname == "EVE" else ""))
        g2_ok = True; notes = [notes_clock]
        for _, r in full.iterrows():
            ok = (r.gain_pct >= GATE_GAIN) and (r.OOS_R2 > 0) and r.loyo_all_negative and (r.valid_share >= VALID_MIN)
            if not ok:
                g2_ok = False
            notes.append("%s: gain %.2f%%, R2 %.3f, loyo_neg=%s, valid %.3f, p=%.4f" % (r.contrast_code, r.gain_pct, r.OOS_R2, r.loyo_all_negative, r.valid_share, r.p_onesided))
        if len(guard):
            gd = float(guard.deterioration_pct.iloc[0])
            g2_ok = g2_ok and (gd <= GATE_NIR)
            notes.append("NIR guardrail deterioration %.2f%% (limit 10%%)" % gd)
        nc_row = [x for x in full.itertuples() if x.contrast_code == "C_NC"]
        nc_ok = True
        if nc_row and sname in nc_elig:
            nc_ok = nc_elig[sname]["D_MAE_candidate_minus_nc"] < 0
        notes.append("candidate vs no-claim on feature-eligible rows: D_MAE=%.4f" % (nc_elig.get(sname, {}).get("D_MAE_candidate_minus_nc", float("nan"))))
        slot_p = float(full.p_onesided.max()) if len(full) else 1.0
        if len(full) and (full.valid_share < VALID_MIN).any():
            slot_p = 1.0
            notes.append("bootstrap valid share below 95%: p set to 1")
        # degenerate-by-construction feature check (lead decision: design flaw, p = NA, not a test)
        sl = df[SLOTS[sname]["filt"](df)]
        degenerate = bool((sl.dS_issue.dropna().abs().max() == 0) or (sl.dV_issue.dropna().abs().max() == 0)) if len(sl) else True
        if degenerate:
            slot_p = np.nan
            notes.append("DESIGN FLAW: a claim feature is identically zero on every cell of this slot; p = NA, not a test")
        rp[sname] = dict(raw_p=slot_p, gate1_assumption=gate1_assump, gate1_strict=gate1_strict, gate2=bool(g2_ok and nc_ok),
                         notes=" | ".join(notes))
        gate_rows.append(dict(slot=sname, gate1_coverage_support_assumption_clock=gate1_assump, gate1_strict_PROGRAM_clock=gate1_strict,
                              gate2_comparators_guardrail_and_NC=bool(g2_ok and nc_ok), raw_p=slot_p, detail=" | ".join(notes)))
    gates = pd.DataFrame(gate_rows)
    gates.to_csv(os.path.join(OUT, "gates_local.csv"), index=False)
    raw = [
        dict(family="H-TRD", item="explanatory_claim", raw_p=pW, applicable=True, note="HAC Wald chi2(2) two-sided, claim block (dlog shares, dlog VIX)"),
        dict(family="H-TRD", item="explanatory_stability", raw_p=pi, applicable=True, note="pooled interaction post2016 x claim block, HAC chi2(2), two-sided"),
    ]
    note_map = {"EVE": "assumption_based_eve (deadline-assumed Y-9C) and association market clock; max over native RL/SR/NC + PPNR vs aggregate base and SR",
                "h1": "association/Q pseudo-real-time; max over native RL/SR/NC + PPNR vs F, aggregate RL, aggregate SR",
                "h4": "association/Q pseudo-real-time; max over native RL/SR/NC + PPNR vs F, aggregate RL, aggregate SR",
                "path": "association/Q pseudo-real-time; max over PPNR vs F, aggregate RL, aggregate SR on the complete 9-lead grid; NIR guardrail separate"}
    for sname in ["EVE", "h1", "h4", "path"]:
        raw.append(dict(family="H-TRD", item="utility_" + sname, raw_p=rp[sname]["raw_p"], applicable=not (isinstance(rp[sname]["raw_p"], float) and np.isnan(rp[sname]["raw_p"])),
                        note=note_map[sname]))
    rawdf = pd.DataFrame(raw)
    rawdf.to_csv(os.path.join(OUT, "raw_p.csv"), index=False)
    rep["raw"] = raw
    rep["gates"] = gate_rows
    json.dump(rep, open(os.path.join(OUT, "run_summary.json"), "w"), indent=1, default=lambda o: float(o) if hasattr(o, "__float__") else str(o))
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(rawdf.to_string())
    print(gates.drop(columns=["detail"]).to_string())
    print(json.dumps(rep["expl"]["sign"], indent=1, default=str))
    print(json.dumps(rep["tape"], indent=1, default=str))
    print(cnt.to_string())
    print(scores[["slot", "variant", "contrast_code", "n_cells", "n_targets", "MAE_cand", "MAE_bench", "gain_pct", "OOS_R2", "p_onesided", "valid_share"]].to_string())
    print(json.dumps(nc_elig, indent=1))

if __name__ == "__main__":
    main()
