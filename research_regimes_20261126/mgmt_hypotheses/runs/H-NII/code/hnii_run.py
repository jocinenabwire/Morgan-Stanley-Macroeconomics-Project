"""H-NII training run (Claude Haiku 5.5, high). Target: Y-9C NII (USD bn).
Explanatory: margin-change OLS with lag-4 Bartlett HAC (calendar-quarter aligned), claim block,
pooled post-2016 stability. Predictive: per-issue ridge on (actual - B) in annualised bp of opening
assets, at EVE (assumption-based Y-9C clock), h1, h4 and the nine-lead path, bridged to PPNR.
Training-only: every input is gated to <= 2024 Q2 by load_inputs.py. The 2024 Q3+ period is not read,
not scored and not frozen here. Writes training outputs only."""
import os, math, json
import numpy as np, pandas as pd
from scipy import stats
from load_inputs import (load_y9c, load_balance, load_rates, load_clock, load_F, load_controls,
                         sha256, qlabel, SKIP_LOG, D00, D02)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)                      # .../runs/H-NII
SEED = 20261127; NB = 10000; LAGS = 4; LAM = 1.0; MIN_ROWS = 16; MAX_ROWS = 24; KM = 40000.0
VALID_MIN = 0.95; GATE_GAIN = 5.0; GATE_NII = 10.0

Y, hY = load_y9c(); BAL, hB = load_balance(); RT, hR = load_rates(); CL, hC = load_clock()
FC, hF = load_F(); CT, hCt = load_controls()

def N(q): return q[0] * 4 + q[1] - 1
def K(n): return (n // 4, n % 4 + 1)
def lab(n): return qlabel(K(n))
def qoy(n): return n % 4 + 1

NII = {N(k): Y[k]["NII"] for k in Y}
II = {N(k): Y[k]["II"] for k in Y}; IE = {N(k): Y[k]["IE"] for k in Y}
NIR = {N(k): Y[k]["NIR"] for k in Y}; NIE = {N(k): Y[k]["NIE"] for k in Y}
PP = {N(k): Y[k]["PPNR"] for k in Y}
A = {N(k): BAL[k]["A"] for k in BAL}; D = {N(k): BAL[k]["D"] for k in BAL}; LN = {N(k): BAL[k]["L"] for k in BAL}
R = {N(k): RT[k]["r"] for k in RT}
S = {n: D[n] / A[n] for n in A}
lA = {n: math.log(A[n]) for n in A}; lL = {n: math.log(LN[n]) for n in LN}
START, END = N((2009, 1)), N((2024, 2))
EVE_T = {N(k): v for k, v in CL.items()}
FN = {}
for (o, h), d in FC.items():
    FN[(N(o), h)] = dict(d, tn=N(d["target"]))

# ---------- identity and window checks (training window only) ----------
assert max(NII) == END and min(NII) == START and len(NII) == 62
assert max(abs(II[n] - IE[n] - NII[n]) for n in NII) < 1e-9
assert max(abs(II[n] - IE[n] + NIR[n] - NIE[n] - PP[n]) for n in NII) < 1e-9
assert all(abs(A[n] - Y[K(n)]["Total_assets_pit"]) == 0 for n in NII)
assert max(R) == END and min(R) == N((2008, 1))
for (n, h), d in FN.items():
    assert d["tn"] == n + h and d["tn"] <= END
    assert abs(d["II"] - d["IE"] - d["NII"]) < 1e-9 and abs(d["II"] - d["IE"] + d["NIR"] - d["NIE"] - d["PPNR_F"]) < 1e-9
assert max(v["tn"] for v in FN.values()) == END

# ---------- claim block and issue construction ----------
def claim(u, s):
    need = [R.get(u), R.get(u - 1), S.get(s), S.get(s - 1), lL.get(s), lL.get(s - 1), lA.get(s), lA.get(s - 1)]
    if any(v is None for v in need):
        return None
    return (R[u] - R[u - 1], R[u] * S[s] - R[u - 1] * S[s - 1], lL[s] - lL[s - 1], lA[s] - lA[s - 1])

def issue(clock, s, u, t):
    """s = balance/origin quarter (opening stock); u = last fully available rate quarter; t = target.
    The response is only populated when the target label exists (training use)."""
    B = NII.get(s); As = A.get(s); Lprev = NII.get(s - 1)
    ctrl_ok = B is not None and As is not None and Lprev is not None
    f = claim(u, s)
    rec = dict(clock=clock, s=s, u=u, t=t, B=B, A_s=As,
               c=(KM * (B - Lprev) / As) if ctrl_ok else None, f=f,
               feat_ok=bool(ctrl_ok and f is not None))
    Yt = NII.get(t)
    rec["y"] = (KM * (Yt - B) / As) if (ctrl_ok and Yt is not None) else None
    rec["complete"] = bool(rec["feat_ok"] and rec["y"] is not None)
    return rec

def rows_Q(o, h):
    """Q-clock training issues for fit origin o: origin i, target i+h <= o (report-quarter maturity)."""
    cands = [issue("Q", i, i - 1, i + h) for i in range(N((2009, 2)), o - h + 1)]
    cands = [r for r in cands if r["complete"]]
    return cands[-MAX_ROWS:], len(cands)

def rows_EVE(T):
    """EVE training issues for target T: targets t in [2014 Q1, T-1] (prior-quarter Y-9C matured,
    assumption-based), s = t-1, u = t (full target-quarter rate history available at EVE)."""
    cands = [issue("EVE", t - 1, t, t) for t in range(N((2014, 1)), T)]
    cands = [r for r in cands if r["complete"]]
    return cands[-MAX_ROWS:], len(cands)

# ---------- ridge: unpenalised intercept + 3 target-quarter dummies; scaled continuous slopes penalised ----------
def fit_ridge(rows, claim_on):
    n = len(rows)
    if n < MIN_ROWS:
        return dict(status="fallback", reason="insufficient_rows(%d<16)" % n, n=n)
    qy = np.array([K(r["t"])[1] for r in rows])
    U = np.column_stack([np.ones(n), qy == 2, qy == 3, qy == 4]).astype(float)
    if np.linalg.matrix_rank(U) < 4:
        return dict(status="fallback", reason="seasonal_unidentified", n=n)
    y = np.array([r["y"] for r in rows])
    vals = {"c": np.array([r["c"] for r in rows], dtype=float)}
    names = ["c"]
    if claim_on:
        for j, nm in enumerate(["f1", "f2", "f3", "f4"]):
            vals[nm] = np.array([r["f"][j] for r in rows], dtype=float)
        names += ["f1", "f2", "f3", "f4"]
    flags, active, mu, sd = [], [], {}, {}
    for nm in names:
        s_ = vals[nm].std(ddof=0)
        if not np.isfinite(s_) or s_ == 0:
            flags.append("%s_zero_variance_slope_set_0" % nm)
        else:
            active.append(nm); mu[nm] = vals[nm].mean(); sd[nm] = s_
    Z = np.column_stack([(vals[nm] - mu[nm]) / sd[nm] for nm in active]) if active else np.zeros((n, 0))
    X = np.column_stack([U, Z])
    Lam = np.diag([0.0] * 4 + [LAM] * len(active))
    beta = np.linalg.solve(X.T @ X + Lam, X.T @ y)
    fitted = X @ beta
    sse = float(((y - fitted) ** 2).sum()); sst = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - sse / sst if sst > 0 else float("nan")
    p = X.shape[1]
    adj = 1 - (1 - r2) * (n - 1) / (n - p) if (sst > 0 and n - p > 0) else float("nan")
    raw = {nm: beta[4 + j] / sd[nm] for j, nm in enumerate(active)}
    return dict(status="fit", reason=";".join(flags), n=n, beta=beta, active=active, mu=mu, sd=sd, r2=r2, adj=adj,
                raw=raw, p=p, first_s=min(r["s"] for r in rows), last_s=max(r["s"] for r in rows),
                first_t=min(r["t"] for r in rows), last_t=max(r["t"] for r in rows))

def predict(fit, t, iss):
    b = fit["beta"]; q = K(t)[1]
    val = b[0] + b[1] * (q == 2) + b[2] * (q == 3) + b[3] * (q == 4)
    vals = {"c": iss["c"], "f1": iss["f"][0], "f2": iss["f"][1], "f3": iss["f"][2], "f4": iss["f"][3]}
    for j, nm in enumerate(fit["active"]):
        val += b[4 + j] * (vals[nm] - fit["mu"][nm]) / fit["sd"][nm]
    return float(val)

# ---------- cell construction ----------
def sr_index(bound, t):
    m = bound
    while qoy(m) != qoy(t):
        m -= 1
    return m

def score_cell(grid, clock, s, u, t, h, rows, n_cand):
    iss = issue(clock, s, u, t)
    B = iss["B"]; As = iss["A_s"]
    fa = fit_ridge(rows, True); fn = fit_ridge(rows, False)
    feat_ok = iss["feat_ok"]
    claim_active = fa["status"] == "fit" and any(nm.startswith("f") for nm in fa["active"])
    feature_eligible = bool(fa["status"] == "fit" and feat_ok and claim_active)
    if fa["status"] != "fit":
        aug = nc = B; status = "fallback"; reason = fa["reason"]
    elif not feat_ok:
        aug = nc = B; status = "fallback"; reason = "issue_feature_unavailable"
    else:
        aug = B + predict(fa, t, iss) * As / KM
        nc = B + predict(fn, t, iss) * As / KM
        status = "fit"
        reason = ("no_active_claim_slope(zero_variance)" if not claim_active else "") + (
            ";" + fa["reason"] if fa["reason"] else "")
    msr = sr_index(s, t)
    rec = dict(grid=grid, clock=clock, origin=lab(s) if clock == "Q" else lab(t - 1), target=lab(t), h=h,
               target_year=K(t)[0], issue_time=(CL[K(t)]["eve_cutoff_ny"] if clock == "EVE"
                                                 else lab(s) + " quarter-end 23:59:59 America/New_York"),
               s_quarter=lab(s), u_rate_quarter=lab(u), n_candidate_rows=n_cand,
               n_train=fa.get("n", 0), train_first_s=(lab(min(r["s"] for r in rows)) if rows else ""),
               train_last_t=(lab(max(r["t"] for r in rows)) if rows else ""),
               fit_status=status, fallback_or_zero_reason=reason, feature_available=bool(feat_ok),
               feature_eligible=feature_eligible, actual_NII=NII.get(t, np.nan), base_B_RL=B,
               noclaim_NII=nc, candidate_NII=aug, A_s=As,
               SR_NII=NII.get(msr, np.nan), SR_quarter=lab(msr),
               claim_f1=(iss["f"][0] if iss["f"] else np.nan), claim_f2=(iss["f"][1] if iss["f"] else np.nan),
               claim_f3=(iss["f"][2] if iss["f"] else np.nan), claim_f4=(iss["f"][3] if iss["f"] else np.nan),
               ctrl_c=(iss["c"] if iss["c"] is not None else np.nan),
               aug_intercept_season_check=("ok" if fa["status"] == "fit" else fa["reason"]))
    if fa["status"] == "fit":
        rec.update(aug_r2_in=fa["r2"], aug_adj_r2_in=fa["adj"], nc_r2_in=fn["r2"], nc_adj_r2_in=fn["adj"],
                   aug_slope_c_raw=fa["raw"].get("c", np.nan), aug_slope_f1_raw=fa["raw"].get("f1", np.nan),
                   aug_slope_f2_raw=fa["raw"].get("f2", np.nan), aug_slope_f3_raw=fa["raw"].get("f3", np.nan),
                   aug_slope_f4_raw=fa["raw"].get("f4", np.nan), n_active_aug=len(fa["active"]))
    # ---- benchmarks and aggregate PPNR translation (single-family: revision = augmented - no-claim) ----
    rec["SR_PPNR"] = PP.get(msr, np.nan); rec["RL_PPNR"] = PP.get(s, np.nan)
    rec["actual_PPNR"] = PP.get(t, np.nan); rec["actual_NIR"] = NIR.get(t, np.nan); rec["actual_NIE"] = NIE.get(t, np.nan)
    rec["d_revision"] = aug - nc
    if grid.startswith("Q"):
        f = FN.get((s, h))
        if f is None:
            rec.update(F_II=np.nan, F_IE=np.nan, F_NII=np.nan, F_NIR=np.nan, F_NIE=np.nan, F_PPNR=np.nan,
                       aggregate_base_src="none(no F cell)")
        else:
            rec.update(F_II=f["II"], F_IE=f["IE"], F_NII=f["II"] - f["IE"], F_NIR=f["NIR"], F_NIE=f["NIE"],
                       F_PPNR=f["PPNR_F"], aggregate_base_src="F_Q_pseudo_real_time")
        base_NII, base_NIR, base_NIE, base_PP = rec["F_NII"], rec["F_NIR"], rec["F_NIE"], rec["F_PPNR"]
    else:
        base_NII = II[s] - IE[s]; base_NIR = NIR[s]; base_NIE = NIE[s]; base_PP = PP[s]
        rec.update(F_II=np.nan, F_IE=np.nan, F_NII=np.nan, F_NIR=np.nan, F_NIE=np.nan, F_PPNR=np.nan,
                   aggregate_base_src="RL_components_prev_release_assumption_based")
    d = aug - nc
    rec.update(base_NII=base_NII, base_NIR=base_NIR, base_NIE=base_NIE, base_PPNR=base_PP,
               NII_agg=base_NII + d, NIR_agg=base_NIR, NIE_agg=base_NIE,
               PPNR_cand=base_PP + d, PPNR_base=base_PP)
    return rec

def build_cells():
    cells = []
    for o in range(N((2017, 2)), N((2022, 1)) + 1):
        for h in range(1, 10):
            cells.append(("Q_primary", "Q", o, o - 1, o + h, h, "Q"))
    for o in range(N((2022, 2)), N((2024, 1)) + 1):
        cells.append(("Q_secondary_h1", "Q", o, o - 1, o + 1, 1, "Q"))
    for o in range(N((2022, 2)), N((2023, 2)) + 1):
        cells.append(("Q_secondary_h4", "Q", o, o - 1, o + 4, 4, "Q"))
    for T in range(N((2018, 1)), N((2024, 2)) + 1):
        assert T in EVE_T, "EVE clock missing for %s" % lab(T)
        cells.append(("EVE", "EVE", T - 1, T, T, 1, "E"))
    out = []
    for grid, clock, s, u, t, h, kind in cells:
        assert t <= END, "target beyond 2024 Q2"
        rows, ncand = rows_Q(s, h) if kind == "Q" else rows_EVE(t)
        rec = score_cell(grid, clock, s, u, t, h, rows, ncand)
        if kind == "Q" and grid.startswith("Q"):
            key = (s, h)
            rec["F_matched"] = key in FN
        out.append(rec)
    df = pd.DataFrame(out)
    # ---- controls: V10 and ensemble, aligned by origin, target and lead ----
    for mdl, col in [("V10", "V10_NII"), ("ensemble", "ENS_NII")]:
        vals, miss = [], 0
        for _, r in df.iterrows():
            if r["clock"] != "Q":
                vals.append(np.nan); continue
            key = (mdl, K(N_of(r["origin"])), int(r["h"]))
            c = CT.get(key)
            if c is None or c["target"] != K(N_of(r["target"])):
                vals.append(np.nan); miss += 1
            else:
                vals.append(c["pred"])
        df[col] = vals
        df.attrs[col + "_missing_Q"] = miss
    return df

def N_of(label):
    y, q = label.split(" "); return N((int(y), int(q[1])))


def N_tn(label):
    return N_of(label)

# ---------- explanatory: margin change, lag-4 Bartlett HAC, calendar-quarter aligned ----------
def ols_hac(y, X, qidx, L=LAGS):
    n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    e = y - X @ b
    sse = float(e @ e); sst = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - sse / sst
    adj = 1 - (1 - r2) * (n - 1) / (n - k)
    u = X * e[:, None]
    Sm = u.T @ u
    pos = {int(q): i for i, q in enumerate(qidx)}
    for j in range(1, L + 1):
        w = 1 - j / (L + 1)
        G = np.zeros((k, k))
        for i, q in enumerate(qidx):
            s_ = pos.get(int(q) - j)          # only rows exactly j calendar quarters apart
            if s_ is not None:
                G += np.outer(u[i], u[s_])
        Sm += w * (G + G.T)
    V = XtXi @ Sm @ XtXi * n / (n - k)        # finite-sample n/(n-k) correction
    se = np.sqrt(np.diag(V))
    tc = stats.t.ppf(0.975, n - k)
    return dict(b=b, se=se, lo=b - tc * se, hi=b + tc * se, r2=r2, adj=adj, n=n, k=k, df=n - k, V=V)

def wald(res, idx):
    bR = res["b"][idx]; VR = res["V"][np.ix_(idx, idx)]
    W = float(bR @ np.linalg.solve(VR, bR))
    return W, float(stats.chi2.sf(W, len(idx)))

CLAIM_NAMES = ["dR_t", "fund_term_x2", "dlogL_lag1", "dlogA_lag1"]
CTRL_NAMES = ["const", "Q2", "Q3", "Q4", "dm_lag1"]

def explanatory():
    recs = []
    for t in range(N((2009, 4)), END + 1):
        m_t = KM * NII[t] / A[t - 1]; m_1 = KM * NII[t - 1] / A[t - 2]; m_2 = KM * NII[t - 2] / A[t - 3]
        recs.append(dict(n=t, qy=qoy(t), y=m_t - m_1, lag=m_1 - m_2, m_t=m_t, m_1=m_1,
                         x1=R[t] - R[t - 1], x2=R[t] * S[t - 1] - R[t - 1] * S[t - 2],
                         x3=lL[t - 1] - lL[t - 2], x4=lA[t - 1] - lA[t - 2],
                         NII=NII[t], NII_prev=NII[t - 1], A_open=A[t - 1], A_open_prev=A[t - 2],
                         r_t=R[t], S_prev=S[t - 1], post=int(t >= N((2017, 1)))))
    df = pd.DataFrame(recs)
    qy = df.qy.values; nidx = df.n.values
    D0 = np.column_stack([np.ones(len(df)), qy == 2, qy == 3, qy == 4, df.lag.values]).astype(float)
    Xa = np.column_stack([D0, df.x1, df.x2, df.x3, df.x4]).astype(float)
    yv = df.y.values
    res_nc = ols_hac(yv, D0, nidx); res_a = ols_hac(yv, Xa, nidx)
    W_claim, p_claim = wald(res_a, [5, 6, 7, 8])
    post = df.post.values.astype(float)
    Xp = np.column_stack([Xa, Xa * post[:, None]])
    res_p = ols_hac(yv, Xp, nidx)
    W_stab, p_stab = wald(res_p, [14, 15, 16, 17])
    rows = []
    def add(model, sample, res_n, res_a_, W, p, n_rows):
        rows.append(dict(model=model, sample=sample, n=res_a_["n"], k_aug=res_a_["k"], df_resid_aug=res_a_["df"],
                         adj_r2_no_claim=res_n["adj"], adj_r2_aug=res_a_["adj"], delta_adj_r2=res_a_["adj"] - res_n["adj"],
                         r2_aug=res_a_["r2"], claim_wald_chi2_df4=W, claim_wald_p_raw=p,
                         support_ok=bool(res_a_["n"] >= 12 and res_a_["df"] >= 6)))
    add("full_2009Q4_2024Q2", "2009Q4-2024Q2", res_nc, res_a, W_claim, p_claim, len(df))
    rows_full = dict(model="pooled_stability", sample="2009Q4-2024Q2", n=res_p["n"], k_aug=res_p["k"],
                     df_resid_aug=res_p["df"], adj_r2_no_claim=np.nan, adj_r2_aug=res_p["adj"],
                     delta_adj_r2=np.nan, r2_aug=res_p["r2"], claim_wald_chi2_df4=W_stab, claim_wald_p_raw=p_stab,
                     support_ok=bool(res_p["df"] >= 6))
    era = {"2009Q4-2016Q4": df.n <= N((2016, 4)), "2017Q1-2024Q2": df.n >= N((2017, 1))}
    era_out = {}
    for en, msk in era.items():
        m = msk.values
        rn = ols_hac(yv[m], D0[m], nidx[m]); ra = ols_hac(yv[m], Xa[m], nidx[m])
        Wc, pc = wald(ra, [5, 6, 7, 8])
        ok = bool(ra["n"] >= 12 and ra["df"] >= 6 and rn["n"] - rn["k"] >= 6)
        era_out[en] = dict(res_a=ra, res_n=rn, W=Wc, p=pc, ok=ok)
        add("era_" + en, en, rn, ra, Wc, pc, int(m.sum()))
    rows.append(rows_full)
    expl = pd.DataFrame(rows)
    # ---- coefficients with HAC intervals and USD-bn conversion at the era opening-asset mean ----
    coef = []
    for nm, i in zip(CTRL_NAMES + CLAIM_NAMES, range(9)):
        unit = "annualised bp per quarter" if nm in CTRL_NAMES[:4] else (
            "annualised bp per quarter per (lag Delta-m, bp)" if nm == "dm_lag1" else (
                "annualised bp per pp (r_t-r_t-1)" if nm == "dR_t" else (
                    "annualised bp per pp (r*S, dimensionless S)" if nm == "fund_term_x2" else
                    "annualised bp per log unit")))
        coef.append(dict(model="full_2009Q4_2024Q2_augmented", term=nm, coef=res_a["b"][i], se_hac=res_a["se"][i],
                         ci95_lo=res_a["lo"][i], ci95_hi=res_a["hi"][i], unit=unit,
                         usd_bn_per_unit_at_mean_open_assets=(res_a["b"][i] * df.A_open.mean() / KM if i >= 5 else np.nan),
                         n=res_a["n"]))
    for en in era_out:
        ra = era_out[en]["res_a"]
        for i in range(5, 9):
            coef.append(dict(model="era_" + en, term=CLAIM_NAMES[i - 5], coef=ra["b"][i], se_hac=ra["se"][i],
                             ci95_lo=ra["lo"][i], ci95_hi=ra["hi"][i], unit="see full-sample term",
                             usd_bn_per_unit_at_mean_open_assets=np.nan, n=ra["n"]))
    coefdf = pd.DataFrame(coef)
    # stability: claim terms x post coefficients in pooled model
    stab_terms = []
    for j, nm in enumerate(CLAIM_NAMES):
        stab_terms.append(dict(term=nm, era_A_coef=res_p["b"][5 + j], era_A_ci_lo=res_p["lo"][5 + j], era_A_ci_hi=res_p["hi"][5 + j],
                               post_diff=res_p["b"][14 + j], post_diff_ci_lo=res_p["lo"][14 + j], post_diff_ci_hi=res_p["hi"][14 + j],
                               era_B_coef=res_p["b"][5 + j] + res_p["b"][14 + j]))
    # ---- dollar identity: exact symmetric decomposition, by era ----
    dd = []
    for i, r in df.iterrows():
        mt, m1 = r["m_t"], r["m_1"]
        Ao, Ao1 = r["A_open"], r["A_open_prev"]
        asset_part = (Ao + Ao1) / 2 * (mt - m1) / KM
        margin_part = (mt + m1) / 2 * (Ao - Ao1) / KM
        dNII = r["NII"] - r["NII_prev"]
        assert abs(asset_part + margin_part - dNII) < 1e-9, (r["n"], asset_part + margin_part - dNII)
        dd.append(dict(quarter=lab(int(r["n"])), era=("2009Q4-2016Q4" if r["n"] <= N((2016, 4)) else "2017Q1-2024Q2"),
                       dNII=dNII, asset_scale_part=asset_part, margin_part=margin_part, mean_open_assets=(Ao + Ao1) / 2,
                       mean_margin_bp=(mt + m1) / 2, margin_bp=mt, d_margin_bp=mt - m1, margin_positive=bool(mt > 0)))
    ddf = pd.DataFrame(dd)
    ident = ddf.groupby("era").agg(quarters=("quarter", "size"), sum_dNII=("dNII", "sum"), sum_asset_scale_part=("asset_scale_part", "sum"),
                                   sum_margin_part=("margin_part", "sum"), mean_open_assets=("mean_open_assets", "mean"),
                                   share_positive_margin=("margin_positive", "mean")).reset_index()
    ident["identity_check_abs_err"] = (ident.sum_asset_scale_part + ident.sum_margin_part - ident.sum_dNII).abs()
    # +1% scale sensitivity at fixed positive margin (conditional arithmetic, not estimated)
    sc = []
    for en, msk in era.items():
        sub = df[msk.values]
        pos = sub[sub.m_t > 0]
        sc.append(dict(era=en, quarters_positive_margin=len(pos), quarters_total=len(sub),
                       sum_pos_margin_NII_bn=float(pos.NII.sum()),
                       plus1pct_scale_dNII_bn_sum=float(0.01 * pos.NII.sum()),
                       note="conditional arithmetic: +1% opening assets at fixed positive margin gives +1% NII; quarters with margin<=0 excluded"))
    scdf = pd.DataFrame(sc)
    # ---- correlation and condition number of standardised rates and exposure terms ----
    cols = ["dR_t", "r_t", "S_prev", "fund_term_x2", "dlogL_lag1", "dlogA_lag1"]
    M = pd.DataFrame(dict(dR_t=df.x1, r_t=df.r_t, S_prev=df.S_prev, fund_term_x2=df.x2, dlogL_lag1=df.x3, dlogA_lag1=df.x4))
    corr = M.corr()
    Zc = (M[["dR_t", "fund_term_x2", "dlogL_lag1", "dlogA_lag1"]] - M[["dR_t", "fund_term_x2", "dlogL_lag1", "dlogA_lag1"]].mean()) / M[["dR_t", "fund_term_x2", "dlogL_lag1", "dlogA_lag1"]].std(ddof=0)
    cond_claim = float(np.linalg.cond(Zc.values))
    Zfull = Xa[:, 1:]; Zfull = (Zfull - Zfull.mean(axis=0)) / Zfull.std(axis=0, ddof=0)
    cond_full = float(np.linalg.cond(np.column_stack([np.ones(len(Zfull)), Zfull])))
    corr_rows = [dict(item="corr_" + a + "_vs_" + b, value=float(corr.loc[a, b])) for a in corr.columns for b in corr.columns if a < b]
    corr_rows += [dict(item="condition_number_standardised_claim_block(4 terms)", value=cond_claim),
                  dict(item="condition_number_standardised_full_design(const,dummies,lag,claim)", value=cond_full)]
    diag = pd.DataFrame(corr_rows)
    # ---- sign check against registered expectations ----
    cb = dict(zip(CLAIM_NAMES, [res_a["b"][5 + j] for j in range(4)]))
    cbp = dict(zip(CLAIM_NAMES, [res_a["lo"][5 + j] for j in range(4)]))
    cbh = dict(zip(CLAIM_NAMES, [res_a["hi"][5 + j] for j in range(4)]))
    sign_rows = [
        dict(term="fund_term_x2", expected="negative (designated)", coef=cb["fund_term_x2"], ci95=(cbp["fund_term_x2"], cbh["fund_term_x2"]),
             sign_matches=bool(cb["fund_term_x2"] < 0), ci_excludes_zero=bool(cbh["fund_term_x2"] < 0 or cbp["fund_term_x2"] > 0)),
        dict(term="dlogL_lag1", expected="positive (designated)", coef=cb["dlogL_lag1"], ci95=(cbp["dlogL_lag1"], cbh["dlogL_lag1"]),
             sign_matches=bool(cb["dlogL_lag1"] > 0), ci_excludes_zero=bool(cbp["dlogL_lag1"] > 0 or cbh["dlogL_lag1"] < 0)),
        dict(term="dR_t", expected="two-sided", coef=cb["dR_t"], ci95=(cbp["dR_t"], cbh["dR_t"]), sign_matches=None, ci_excludes_zero=None),
        dict(term="dlogA_lag1", expected="two-sided", coef=cb["dlogA_lag1"], ci95=(cbp["dlogA_lag1"], cbh["dlogA_lag1"]), sign_matches=None, ci_excludes_zero=None),
    ]
    return dict(expl=expl, coef=coefdf, stab=pd.DataFrame(stab_terms), ident=ident, ddf=ddf, scale=scdf, diag=diag,
                sign=sign_rows, p_claim=p_claim, p_stab=p_stab, era=era_out, res_a=res_a, res_p=res_p, df=df)

# ---------- scoring: contrasts, slots, paired block bootstrap ----------
CONTRAST = {
    "C_RL": ("candidate_NII", "base_B_RL", "actual_NII", "native NII vs RL (repeat-last, same clock)"),
    "C_SR": ("candidate_NII", "SR_NII", "actual_NII", "native NII vs SR (latest same calendar quarter)"),
    "C_NC": ("candidate_NII", "noclaim_NII", "actual_NII", "native NII vs no-claim fit"),
    "C_F": ("candidate_NII", "F_NII", "actual_NII", "native NII vs F (II-IE), Q pseudo-real-time"),
    "C_V10": ("candidate_NII", "V10_NII", "actual_NII", "native NII vs V10 comparator (aligned Q grid)"),
    "C_ENS": ("candidate_NII", "ENS_NII", "actual_NII", "native NII vs ensemble comparator (aligned Q grid)"),
    "PF": ("PPNR_cand", "F_PPNR", "actual_PPNR", "PPNR (bridged) vs F aggregate base, Q"),
    "PRL": ("PPNR_cand", "RL_PPNR", "actual_PPNR", "PPNR (bridged) vs aggregate RL"),
    "PSR": ("PPNR_cand", "SR_PPNR", "actual_PPNR", "PPNR (bridged) vs aggregate SR"),
    "PBASE": ("PPNR_cand", "PPNR_base", "actual_PPNR", "PPNR (bridged) vs aggregate base (EVE: prior-release RL components)"),
}
SLOTS = {
    "EVE": dict(grid="EVE", h=None, block=4, spine=list(range(N((2018, 1)), N((2024, 2)) + 1)), sched=26,
                req=["C_RL", "C_SR", "C_NC", "PRL", "PSR", "PBASE"], guard=True),
    "h1": dict(grid="Q_primary", h=1, block=4, spine=list(range(N((2017, 3)), N((2022, 2)) + 1)), sched=20,
               req=["C_RL", "C_SR", "C_NC", "C_F", "C_V10", "C_ENS", "PF", "PRL", "PSR"], guard=True),
    "h4": dict(grid="Q_primary", h=4, block=4, spine=list(range(N((2018, 2)), N((2023, 1)) + 1)), sched=20,
               req=["C_RL", "C_SR", "C_NC", "C_F", "C_V10", "C_ENS", "PF", "PRL", "PSR"], guard=True),
    "path": dict(grid="Q_primary", h=None, block=9, spine=list(range(N((2017, 3)), N((2024, 2)) + 1)), sched=180,
                 req=["PF", "PRL", "PSR"], guard=True),
    "h1_secondary": dict(grid="Q_secondary_h1", h=1, block=4, spine=list(range(N((2022, 3)), N((2024, 2)) + 1)), sched=8,
                         req=["C_RL", "C_SR", "C_NC"], guard=False),
    "h4_secondary": dict(grid="Q_secondary_h4", h=4, block=4, spine=list(range(N((2023, 2)), N((2024, 2)) + 1)), sched=5,
                         req=["C_RL", "C_SR", "C_NC"], guard=False),
}
GUARDS = {"NII_guard": ("NII_agg", "base_NII", "actual_NII"), "NIR_guard": ("NIR_agg", "base_NIR", "actual_NIR"),
          "NIE_guard": ("NIE_agg", "base_NIE", "actual_NIE")}
PRIMARY_SLOTS = ["EVE", "h1", "h4", "path"]

def cols_of(cn):
    return CONTRAST[cn][:3]

def slot_frame_all(df, sname):
    s = SLOTS[sname]
    d = df[df.grid == s["grid"]]
    if s["h"] is not None:
        d = d[d.h == s["h"]]
    return d

def slot_na(df, sname):
    """Degenerate-by-construction contrasts (lead decision): a contrast whose candidate equals its
    benchmark on every cell, or whose benchmark is identical to an earlier required benchmark on
    every cell, is a design duplicate. Its p is NA; the slot max uses the remaining contrasts."""
    d = slot_frame_all(df, sname)
    na, kept = {}, []
    req = SLOTS[sname]["req"]
    need = list(dict.fromkeys(sum([list(cols_of(c)) for c in req], [])))
    dd = d.dropna(subset=need)
    for cn in req:
        cc, bc, ac = cols_of(cn)
        if len(dd) == 0:
            na[cn] = "no_cells"; continue
        if float((dd[cc] - dd[bc]).abs().max()) < 1e-12:
            na[cn] = "degenerate_candidate_identical_to_benchmark"; continue
        dup = None
        for prev in kept:
            if np.allclose(dd[bc].values, dd[cols_of(prev)[1]].values, rtol=0, atol=1e-12):
                dup = prev; break
        if dup is not None:
            na[cn] = "design_duplicate_of_%s(benchmark identical on every cell)" % dup; continue
        kept.append(cn)
    return na

def slot_frame(df, sname, na, eligible_only):
    d = slot_frame_all(df, sname)
    if eligible_only:
        d = d[d.feature_eligible]
    use = [c for c in SLOTS[sname]["req"] if c not in na]
    need = list(dict.fromkeys(sum([list(cols_of(c)) for c in use], [])))
    if SLOTS[sname]["guard"]:
        need += [c for g in GUARDS.values() for c in g]
    d = d.dropna(subset=list(dict.fromkeys(need))).copy()
    d["w"] = 1.0 / d.groupby("target").target.transform("count")
    return d, use

def metrics_for(d, cn):
    cc, bc, ac, lab_ = CONTRAST[cn]
    e_c = d[cc] - d[ac]; e_b = d[bc] - d[ac]; w = d.w; W = w.sum()
    mae_c = float((w * e_c.abs()).sum() / W); mae_b = float((w * e_b.abs()).sum() / W)
    rmse_c = float(np.sqrt((w * e_c ** 2).sum() / W)); rmse_b = float(np.sqrt((w * e_b ** 2).sum() / W))
    sse_c = float((w * e_c ** 2).sum()); sse_b = float((w * e_b ** 2).sum())
    r2 = 1 - sse_c / sse_b if sse_b > 0 else float("nan")
    nz = d[ac].abs() > 0
    mape = float(((e_c[nz].abs() / d.loc[nz, ac].abs()) * w[nz]).sum() / w[nz].sum()) * 100 if nz.any() else float("nan")
    ge = d[ac].abs() >= 0.5
    mape_ge = float(((e_c[ge].abs() / d.loc[ge, ac].abs()) * w[ge]).sum() / w[ge].sum()) * 100 if ge.any() else float("nan")
    mape_b = float(((e_b[nz].abs() / d.loc[nz, ac].abs()) * w[nz]).sum() / w[nz].sum()) * 100 if nz.any() else float("nan")
    mape_b_ge = float(((e_b[ge].abs() / d.loc[ge, ac].abs()) * w[ge]).sum() / w[ge].sum()) * 100 if ge.any() else float("nan")
    return dict(contrast_label=lab_, n_cells=len(d), n_targets=int(d.target.nunique()), n_years=int(d.target_year.nunique()),
                MAE_cand=mae_c, MAE_bench=mae_b, D_MAE_cand_minus_bench=mae_c - mae_b,
                gain_pct=(mae_b - mae_c) / mae_b * 100 if mae_b > 0 else float("nan"),
                RMSE_cand=rmse_c, RMSE_bench=rmse_b, ME_cand_signed=float((w * e_c).sum() / W),
                ME_bench_signed=float((w * e_b).sum() / W),
                OOS_R2=r2, MAPE_cand_pct=mape, MAPE_bench_pct=mape_b, n_MAPE=int(nz.sum()),
                MAPE_cand_pct_abs_ge_0p5=mape_ge, MAPE_bench_pct_abs_ge_0p5=mape_b_ge, n_MAPE_ge0p5=int(ge.sum()))

def boot_seq(L, b, rng, B=NB):
    nb = math.ceil(L / b)
    starts = rng.integers(0, L, size=(B, nb))
    idx = (starts[:, :, None] + np.arange(b)[None, None, :]) % L        # circular blocks
    return idx.reshape(B, nb * b)[:, :L]

def counts_from(seq, L):
    B = seq.shape[0]
    cnt = np.zeros((B, L), dtype=np.int64)
    np.add.at(cnt, (np.repeat(np.arange(B), seq.shape[1]), seq.ravel()), 1)
    return cnt.astype(float)

def paired_inference(d, cn, spine, cnt):
    cc, bc, ac, _ = CONTRAST[cn]
    L = len(spine); pos = {t: i for i, t in enumerate(spine)}
    W = np.zeros(L); Ac = np.zeros(L); Ab = np.zeros(L); Sc = np.zeros(L); Sb = np.zeros(L); yr = np.zeros(L, dtype=int)
    for tn, w, a_, c_, b_, yy in zip(d.tn.values, d.w.values, d[ac].values, d[cc].values, d[bc].values, d.target_year.values):
        i = pos[int(tn)]
        ec = c_ - a_; eb = b_ - a_
        W[i] += w; Ac[i] += w * abs(ec); Ab[i] += w * abs(eb); Sc[i] += w * ec * ec; Sb[i] += w * eb * eb
        yr[i] = int(yy)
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
    lo, hi = np.percentile(Dstar, [2.5, 97.5]) if nvalid else (np.nan, np.nan)
    rlo, rhi = np.percentile(r2s, [2.5, 97.5]) if len(r2s) else (np.nan, np.nan)
    loyo = {}
    for y_ in sorted(set(yr[W > 0])):
        m = (yr != y_)
        Wm = W[m].sum()
        loyo[int(y_)] = float(Ac[m].sum() / Wm - Ab[m].sum() / Wm) if Wm > 0 else float("nan")
    return dict(p=float(p), D=float(D), D_lo=float(lo), D_hi=float(hi), R2_lo=float(rlo), R2_hi=float(rhi),
                n_valid=nvalid, valid_share=nvalid / NB, loyo=loyo,
                loyo_all_negative=bool(all(v < 0 for v in loyo.values())), blocks=int(math.ceil(L / 1)))

def guard_deterioration(d):
    out = {}
    for gname, (cc, bc, ac) in GUARDS.items():
        e_c = (d[cc] - d[ac]).abs(); e_b = (d[bc] - d[ac]).abs()
        out[gname] = float((d.w * e_c).sum() / (d.w * e_b).sum() - 1) * 100 if (d.w * e_b).sum() > 0 else float("nan")
    return out

def run_scoring(df):
    rng_seed = SEED
    NA = {s: slot_na(df, s) for s in SLOTS}
    score_rows, slot_info, gate_rows, raw_slot = [], {}, [], {}
    for sname, spec in SLOTS.items():
        L = len(spec["spine"]); b = spec["block"]
        rng = np.random.default_rng(rng_seed)
        seq = boot_seq(L, b, rng)
        cnt = counts_from(seq, L)
        full_frame, use = slot_frame(df, sname, NA[sname], eligible_only=False)
        elig_frame, _ = slot_frame(df, sname, NA[sname], eligible_only=True)
        cov_full = dict(n_paired=len(full_frame), scheduled=spec["sched"], coverage=len(full_frame) / spec["sched"],
                        n_targets=int(full_frame.target.nunique()), n_years=int(full_frame.target_year.nunique()),
                        feature_avail_share=float(full_frame.feature_available.mean()) if len(full_frame) else float("nan"),
                        n_feature_eligible=int(elig_frame.shape[0]))
        if sname == "path":
            per_origin = full_frame.groupby("origin").h.nunique()
            cov_full["complete_nine_lead_origins"] = int((per_origin == 9).sum())
        slot_info[sname] = cov_full
        for variant, frame in [("full_grid_with_fallback", full_frame), ("feature_eligible", elig_frame)]:
            if len(frame) == 0:
                continue
            for cn in use:
                m = metrics_for(frame, cn)
                pin = paired_inference(frame, cn, spec["spine"], cnt)
                row = dict(slot=sname, variant=variant, contrast_code=cn, status="tested", na_reason="", **m)
                row.update(p_onesided=pin["p"], D_ci95_lo=pin["D_lo"], D_ci95_hi=pin["D_hi"], R2_ci95_lo=pin["R2_lo"],
                           R2_ci95_hi=pin["R2_hi"], n_valid_draws=pin["n_valid"], valid_draw_share=pin["valid_share"],
                           effective_blocks=int(math.ceil(L / b)), loyo_D={k_: round(v_, 5) for k_, v_ in pin["loyo"].items()},
                           loyo_all_negative=pin["loyo_all_negative"], draws=NB, seed=SEED, block_len=b)
                score_rows.append(row)
            if variant == "full_grid_with_fallback":
                for cn, why in NA[sname].items():
                    if cn in SLOTS[sname]["req"] and cn not in use:
                        score_rows.append(dict(slot=sname, variant=variant, contrast_code=cn, status="NA_design_flaw",
                                               na_reason=why, contrast_label=CONTRAST[cn][3], p_onesided=np.nan))
            if variant == "full_grid_with_fallback" and SLOTS[sname]["guard"]:
                gd = guard_deterioration(frame)
                for gname, val in gd.items():
                    score_rows.append(dict(slot=sname, variant=variant, contrast_code=gname, status="guardrail",
                                           na_reason="", contrast_label="%s MAE deterioration vs regulatory base (%%)" % gname[:3],
                                           deterioration_pct=val))
        # ---- local gates (training evidence only; BH/BY and promotion belong to the coordinator) ----
        fa = full_frame
        g1_cov = cov_full["coverage"] >= 0.75 and cov_full["n_targets"] >= 16 and cov_full["n_years"] >= 5 and cov_full["feature_avail_share"] >= 0.75
        if sname == "path":
            g1_cov = g1_cov and cov_full.get("complete_nine_lead_origins", 0) >= 15
        g1_strict = sname != "EVE"     # EVE rows rely on the deadline-assumed Y-9C clock (assumption_based_eve)
        g1 = bool(g1_cov and g1_strict)
        sub = [r for r in score_rows if r["slot"] == sname and r["variant"] == "full_grid_with_fallback" and r["status"] == "tested"]
        g2_ok, notes = True, []
        for r in sub:
            ok = (r["gain_pct"] >= GATE_GAIN) and (r["OOS_R2"] > 0) and r["loyo_all_negative"] and (r["valid_draw_share"] >= VALID_MIN)
            g2_ok = g2_ok and ok
            notes.append("%s gain %.2f%% R2 %.3f loyo_neg=%s valid %.3f p=%.4f" % (r["contrast_code"], r["gain_pct"], r["OOS_R2"],
                         r["loyo_all_negative"], r["valid_draw_share"], r["p_onesided"]))
        guard_rows = [r for r in score_rows if r["slot"] == sname and r["status"] == "guardrail"]
        if SLOTS[sname]["guard"]:
            nii_g = [r for r in guard_rows if r["contrast_code"] == "NII_guard"][0]["deterioration_pct"]
            g2_ok = g2_ok and (nii_g <= GATE_NII)
            notes.append("NII guard deterioration %.2f%% (limit 10%%); NIR/NIE identical to base by construction" % nii_g)
        # candidate minus no-claim on feature-eligible rows, computed for every slot (gate-2 element)
        nc_pos = bool(len(elig_frame) and metrics_for(elig_frame, "C_NC")["D_MAE_cand_minus_bench"] < 0)
        g2_ok = g2_ok and nc_pos
        # raw p for the slot: max over applicable required contrasts (full grid); invalid inference -> 1
        tested = [r for r in sub]
        if not tested:
            slot_p = np.nan; why = "no testable contrasts"
        elif any(r["valid_draw_share"] < VALID_MIN for r in tested):
            slot_p = 1.0; why = "valid draws below 95%: inference invalid, p=1"
        else:
            slot_p = float(max(r["p_onesided"] for r in tested)); why = "max over %d applicable required contrasts" % len(tested)
        raw_slot[sname] = dict(raw_p=slot_p, why=why, g1=g1, g2=g2_ok)
        gate_rows.append(dict(slot=sname, gate1_coverage_support=bool(g1_cov), gate1_strict_public_by=bool(g1_strict),
                              gate1_pass=g1, gate2_pass=bool(g2_ok), gate2_nc_positive_on_eligible=nc_pos,
                              n_paired=cov_full["n_paired"], scheduled=cov_full["scheduled"], n_targets=cov_full["n_targets"],
                              n_years=cov_full["n_years"], raw_p_slot=slot_p, p_basis=why, detail=" | ".join(notes)))
    scores = pd.DataFrame(score_rows)
    gates = pd.DataFrame(gate_rows)
    return scores, gates, raw_slot, slot_info, NA, seq, cnt

if __name__ == "__main__":
    pass

def main():
    os.makedirs(OUT, exist_ok=True)
    ex = explanatory()
    df = build_cells()
    df["tn"] = [N_of(t) for t in df.target]
    # ---- assertions on the firewall ----
    assert max(df.tn) <= END and max(df.tn) == END
    assert all(lab(int(t)) and t <= END for t in df.tn)
    # ---- scoring ----
    scores, gates, raw_slot, slot_info, NA, _, _ = run_scoring(df)
    # ---- outputs: explanatory ----
    ex["expl"].to_csv(os.path.join(OUT, "explanatory.csv"), index=False)
    ex["coef"].to_csv(os.path.join(OUT, "explanatory_coefficients.csv"), index=False)
    ex["stab"].to_csv(os.path.join(OUT, "explanatory_stability_pooled_terms.csv"), index=False)
    ex["ident"].to_csv(os.path.join(OUT, "dollar_identity_by_era.csv"), index=False)
    ex["ddf"].to_csv(os.path.join(OUT, "dollar_identity_by_quarter.csv"), index=False)
    ex["scale"].to_csv(os.path.join(OUT, "asset_scale_sensitivity_conditional.csv"), index=False)
    ex["diag"].to_csv(os.path.join(OUT, "explanatory_descriptives.csv"), index=False)
    pd.DataFrame(ex["sign"]).to_csv(os.path.join(OUT, "explanatory_sign_check.csv"), index=False)
    # ---- outputs: forecasts, fits, counts, fallbacks ----
    fcols = ["grid", "clock", "issue_time", "origin", "s_quarter", "u_rate_quarter", "target", "target_year", "h",
             "actual_NII", "base_B_RL", "noclaim_NII", "candidate_NII", "SR_NII", "SR_quarter", "F_NII", "V10_NII", "ENS_NII",
             "feature_available", "feature_eligible", "F_matched", "fit_status", "fallback_or_zero_reason",
             "n_train", "train_first_s", "train_last_t", "aggregate_base_src", "F_PPNR", "RL_PPNR", "SR_PPNR", "PPNR_base",
             "PPNR_cand", "NII_agg", "NIR_agg", "NIE_agg", "actual_PPNR", "actual_NIR", "actual_NIE", "d_revision",
             "A_s", "ctrl_c", "claim_f1", "claim_f2", "claim_f3", "claim_f4"]
    df[[c for c in fcols if c in df.columns]].to_csv(os.path.join(OUT, "forecasts.csv"), index=False)
    fitc = ["grid", "clock", "origin", "target", "h", "s_quarter", "u_rate_quarter", "n_train", "train_first_s", "train_last_t",
            "fit_status", "fallback_or_zero_reason", "feature_available", "feature_eligible", "n_active_aug",
            "aug_r2_in", "aug_adj_r2_in", "nc_r2_in", "nc_adj_r2_in", "aug_slope_c_raw", "aug_slope_f1_raw", "aug_slope_f2_raw",
            "aug_slope_f3_raw", "aug_slope_f4_raw"]
    df[[c for c in fitc if c in df.columns]].to_csv(os.path.join(OUT, "fit.csv"), index=False)
    df["F_matched"] = df["F_matched"].map(lambda v: bool(v) if isinstance(v, (bool, np.bool_)) else False)
    cnt = df.groupby(["grid", "h"]).agg(cells=("target", "size"), fit=("fit_status", lambda s_: int((s_ == "fit").sum())),
                                        fallback=("fit_status", lambda s_: int((s_ != "fit").sum())),
                                        feature_available=("feature_available", "sum"),
                                        feature_eligible=("feature_eligible", "sum"),
                                        F_matched=("F_matched", "sum")).reset_index()
    cnt.to_csv(os.path.join(OUT, "grid_counts.csv"), index=False)
    fb = df[df.fit_status != "fit"][["grid", "origin", "target", "h", "fallback_or_zero_reason"]]
    fb.to_csv(os.path.join(OUT, "fallback_cells.csv"), index=False)
    # ---- outputs: scores and gates ----
    scores.to_csv(os.path.join(OUT, "scores.csv"), index=False)
    gates.to_csv(os.path.join(OUT, "gates_local.csv"), index=False)
    # ---- path: cumulative nine-quarter view and per-lead view ----
    p = df[df.grid == "Q_primary"].copy()
    cum = []
    for o_, g in p.groupby("origin"):
        g = g.sort_values("h")
        if len(g) == 9:
            cum.append(dict(origin=o_, cum_PPNR_cand=g.PPNR_cand.sum(), cum_PPNR_F=g.F_PPNR.sum(),
                            cum_PPNR_RL=g.RL_PPNR.sum(), cum_PPNR_SR=g.SR_PPNR.sum(), cum_PPNR_actual=g.actual_PPNR.sum(),
                            cum_err_cand=(g.PPNR_cand - g.actual_PPNR).sum(), cum_err_F=(g.F_PPNR - g.actual_PPNR).sum(),
                            cum_err_RL=(g.RL_PPNR - g.actual_PPNR).sum(), cum_err_SR=(g.SR_PPNR - g.actual_PPNR).sum(),
                            cum_NII_cand=g.NII_agg.sum(), cum_NII_F=g.F_NII.sum(), cum_NII_actual=g.actual_NII.sum()))
    pd.DataFrame(cum).to_csv(os.path.join(OUT, "path_cumulative.csv"), index=False)
    pl = []
    for h_, g in p.groupby("h"):
        pl.append(dict(h=h_, n=len(g), MAE_PPNR_cand=(g.PPNR_cand - g.actual_PPNR).abs().mean(),
                       MAE_PPNR_F=(g.F_PPNR - g.actual_PPNR).abs().mean(), MAE_PPNR_RL=(g.RL_PPNR - g.actual_PPNR).abs().mean(),
                       MAE_PPNR_SR=(g.SR_PPNR - g.actual_PPNR).abs().mean(),
                       MAE_NII_cand=(g.NII_agg - g.actual_NII).abs().mean(), MAE_NII_F=(g.F_NII - g.actual_NII).abs().mean(),
                       MAE_NII_native_cand=(g.candidate_NII - g.actual_NII).abs().mean(),
                       MAE_NII_native_noclaim=(g.noclaim_NII - g.actual_NII).abs().mean(),
                       MAE_NII_RL=(g.base_B_RL - g.actual_NII).abs().mean()))
    pd.DataFrame(pl).to_csv(os.path.join(OUT, "path_by_lead.csv"), index=False)
    # ---- descriptive: matched F h1 reference on EVE dates (labelled Q, no selection weight) ----
    e = df[df.grid == "EVE"].copy()
    fref = []
    for _, r in e.iterrows():
        k_ = (N_of(r["origin"]), 1)
        if k_ in FN and not np.isnan(r["candidate_NII"]):
            fref.append(dict(target=r["target"], EVE_cand_err=r["candidate_NII"] - r["actual_NII"],
                             F_h1_Q_err=FN[k_]["II"] - FN[k_]["IE"] - r["actual_NII"],
                             EVE_RL_err=r["base_B_RL"] - r["actual_NII"], EVE_NC_err=r["noclaim_NII"] - r["actual_NII"]))
    fref = pd.DataFrame(fref)
    if len(fref):
        fsum = dict(n=len(fref), MAE_EVE_cand=fref.EVE_cand_err.abs().mean(), MAE_F_h1_Q=fref.F_h1_Q_err.abs().mean(),
                    MAE_EVE_RL=fref.EVE_RL_err.abs().mean(), MAE_EVE_NC=fref.EVE_NC_err.abs().mean())
        pd.DataFrame([fsum]).to_csv(os.path.join(OUT, "descriptive_F_h1_reference_on_EVE_dates.csv"), index=False)
    # ---- registry raw p (6 primary items for H-NII) ----
    raw = [
        dict(family="H-NII", item="explanatory_claim", raw_p=ex["p_claim"], applicable=True,
             basis="full-sample augmented OLS, HAC lag-4 Bartlett, Wald chi2(4) on claim block"),
        dict(family="H-NII", item="explanatory_stability", raw_p=ex["p_stab"], applicable=True,
             basis="pooled model with all controls x post and claim x post, Wald chi2(4) on claim x post"),
    ]
    for sname, item in [("EVE", "utility_EVE"), ("h1", "utility_h1"), ("h4", "utility_h4"), ("path", "utility_path")]:
        rs = raw_slot[sname]
        rawv = rs["raw_p"]
        raw.append(dict(family="H-NII", item=item, raw_p=rawv, applicable=(not np.isnan(rawv)),
                        basis=rs["why"] + (" | assumption_based_eve: fails strict gate 1" if sname == "EVE" else "")))
    rawdf = pd.DataFrame(raw)
    rawdf.to_csv(os.path.join(OUT, "raw_p.csv"), index=False)
    # ---- inputs manifest ----
    man = []
    for lbl, path in [("ms_y9c_training.csv", os.path.join(D00, "ms_y9c_training.csv")),
                      ("balance_training.csv", os.path.join(D02, "balance_training.csv")),
                      ("macro_activity_training.csv (DGS3MO quarter means)", os.path.join(D02, "macro_activity_training.csv")),
                      ("ms_clock.csv", os.path.join(D00, "ms_clock.csv")),
                      ("f_train.csv (saved F training cells)", os.path.join(D00, "f_train.csv")),
                      ("nii_controls_train.csv (V10, ensemble)", os.path.join(D00, "nii_controls_train.csv")),
                      ("code/load_inputs.py", os.path.join(HERE, "load_inputs.py")),
                      ("code/hnii_run.py", os.path.abspath(__file__))]:
        man.append(dict(file=lbl, path=path, sha256=sha256(path)))
    pd.DataFrame(man).to_csv(os.path.join(OUT, "manifest.csv"), index=False)
    skipped = pd.DataFrame(SKIP_LOG, columns=["file", "key_field", "out_of_period_records_skipped"])
    skipped.to_csv(os.path.join(OUT, "read_skip_log.csv"), index=False)
    summary = dict(raw_p=raw_slot, slot_info=slot_info,
                   explanatory=dict(p_claim=ex["p_claim"], p_stab=ex["p_stab"],
                                    era_claim_p={k_: v_["p"] for k_, v_ in ex["era"].items()},
                                    sign=[dict(term=s_["term"], expected=s_["expected"], coef=float(s_["coef"]),
                                               sign_matches=s_["sign_matches"]) for s_ in ex["sign"]]),
                   n_cells=len(df), n_fallback=int((df.fit_status != "fit").sum()),
                   na_contrasts={k_: v_ for k_, v_ in NA.items() if v_}, seed=SEED, draws=NB)
    json.dump(summary, open(os.path.join(OUT, "run_summary.json"), "w"), indent=1, default=lambda o: float(o) if hasattr(o, "__float__") else str(o))
    # ---- printed summary for the run log ----
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print("INPUT HASHES", {m["file"]: m["sha256"][:12] for m in man})
    print(skipped.to_string())
    print(ex["expl"].to_string())
    print(ex["coef"].to_string())
    print(ex["stab"].to_string())
    print(ex["ident"].to_string())
    print(ex["scale"].to_string())
    print(ex["diag"].to_string())
    print(pd.DataFrame(ex["sign"]).to_string())
    print(cnt.to_string())
    print(rawdf.to_string())
    print(gates.to_string())
    print(scores[[c for c in ["slot", "variant", "contrast_code", "status", "n_cells", "n_targets", "MAE_cand", "MAE_bench",
                              "gain_pct", "OOS_R2", "p_onesided", "valid_draw_share", "na_reason", "deterioration_pct"] if c in scores.columns]].to_string())
    print(pd.DataFrame(cum).to_string())
    print(pd.DataFrame(pl).to_string())
    return df

if __name__ == "__main__":
    main()
