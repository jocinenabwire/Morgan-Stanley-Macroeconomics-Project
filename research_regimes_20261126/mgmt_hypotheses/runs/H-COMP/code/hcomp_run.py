"""H-COMP training run (Haiku 5.5 high). Target C = Comp_salaries (BHCK4135).
Writes training outputs only. Uses in-period rows (<= 2024 Q2) exclusively.
Test period (2024 Q3+) is not read, not scored, not frozen here."""
import os, json, math
import numpy as np, pandas as pd
from scipy import stats
from load_inputs import load_y9c, load_clock, load_F, sha256, qlabel, qshift, qindex, qkey

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # .../runs/H-COMP
SEED = 20261127
NB = 10000
LAGS = 4
LAM = 1.0
MIN_ROWS, MAX_ROWS = 16, 24

Y, _, hY = load_y9c()
CL, _, hC = load_clock()
F, _, hF = load_F()

def N(y, q): return y * 4 + (q - 1)
def K(n): return (n // 4, n % 4 + 1)
def lab(n): return qlabel(K(n))
def qoy(n): return n % 4 + 1

Cn = {N(*k): Y[k]["Comp_salaries"] for k in Y}
Rn = {N(*k): Y[k]["NII"] + Y[k]["NIR"] for k in Y}
NIEn = {N(*k): Y[k]["NIE"] for k in Y}
PPn = {N(*k): Y[k]["PPNR"] for k in Y}
IIn = {N(*k): Y[k]["II"] for k in Y}
IEn = {N(*k): Y[k]["IE"] for k in Y}
NIRn = {N(*k): Y[k]["NIR"] for k in Y}
NIIn = {N(*k): Y[k]["NII"] for k in Y}
FN = {}
for (o, h), d in F.items():
    FN[(N(*o), h)] = dict(d, tn=N(*d["target"]))
START, END = N(2009, 1), N(2024, 2)
assert max(Cn) == END and min(Cn) == START and len(Cn) == 62

# ---- identity checks (training file) ----
maxdev_y = max(abs(IIn[n] - IEn[n] + NIRn[n] - NIEn[n] - PPn[n]) for n in Cn)
maxdev_F = max(abs(d["II"] - d["IE"] + d["NIR"] - d["NIE"] - d["PPNR_F"]) for d in FN.values())
assert maxdev_y < 1e-6 and maxdev_F < 1e-6, (maxdev_y, maxdev_F)
assert all(0 < Cn[n] < NIEn[n] for n in Cn), "Comp must sit inside NIE every quarter"

# ---- clock ----
EVE_T = {}
for k, v in CL.items():
    n = N(*k)
    if v["ms_results_date"]:
        EVE_T[n] = v

def sr_index(o, t):
    """latest m<=o with same quarter-of-year as t, or None if not in data."""
    m = o
    while qoy(m) != qoy(t):
        m -= 1
    return m if m in Rn else None

def feats(o, t):
    """origin o (info through o), target t. Returns dict or None fields."""
    dC = Cn[o] - Cn[o - 1] if (o in Cn and (o - 1) in Cn) else None
    RL = Rn.get(o)
    m = sr_index(o, t)
    SR = Rn[m] if m is not None else None
    x = 0.5 * (SR - RL) if (SR is not None and RL is not None) else None
    return dict(dC=dC, x=x, RL=RL, SR=SR, msr=m, C_o=Cn.get(o), C_sr=(Cn[m] if m is not None else None), qy=qoy(t))

# ---- ridge fit (scaled slopes penalised, unpenalised intercept + season dummies) ----
def fit_ridge(rows, with_claim):
    n = len(rows)
    if n < MIN_ROWS:
        return dict(status="fallback", reason="insufficient_rows(%d<16)" % n, n=n)
    y = np.array([r["y"] for r in rows])
    qy = np.array([r["qy"] for r in rows])
    U = np.column_stack([np.ones(n), (qy == 2), (qy == 3), (qy == 4)]).astype(float)
    if np.linalg.matrix_rank(U) < 4:
        return dict(status="fallback", reason="seasonal_unidentified", n=n)
    cont = {"dC": np.array([r["dC"] for r in rows])}
    if with_claim:
        cont["x"] = np.array([r["x"] for r in rows])
    flags, active = [], []
    stats_ = {}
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
    raw = {}
    for j, nm in enumerate(active):
        raw[nm] = beta[4 + j] / stats_[nm][1]
    return dict(status="fit", reason=";".join(flags), n=n, beta=beta, active=active, stats=stats_,
                r2=r2, adj=adj, raw=raw, p=p, first_origin=min(r["o"] for r in rows), last_origin=max(r["o"] for r in rows),
                last_target=max(r["t"] for r in rows), first_target=min(r["t"] for r in rows))

def predict(fit, dC, x, qy):
    if fit["status"] != "fit":
        return None
    b = fit["beta"]
    val = b[0] + b[1] * (qy == 2) + b[2] * (qy == 3) + b[3] * (qy == 4)
    j = 4
    for nm in fit["active"]:
        v = dC if nm == "dC" else x
        if v is None:
            return None
        mu, sd = fit["stats"][nm]
        val += b[j] * (v - mu) / sd
        j += 1
    return val

def training_rows(o, h, min_t):
    rows = []
    for op in range(START, o - h + 1):
        tp = op + h
        if min_t is not None and tp < min_t:
            continue
        if tp > o or tp not in Cn or op not in Cn:
            continue
        f = feats(op, tp)
        if f["dC"] is None or f["x"] is None:
            continue
        rows.append(dict(o=op, t=tp, y=Cn[tp] - Cn[op], dC=f["dC"], x=f["x"], qy=f["qy"]))
    rows = sorted(rows, key=lambda r: r["o"])[-MAX_ROWS:]
    return rows

# ---- explanatory OLS with lag-4 Bartlett HAC, calendar-gap preserving, n/(n-k) corrected ----
def ols_hac(y, X, qidx, L=LAGS):
    n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    e = y - X @ b
    sse = e @ e; sst = ((y - y.mean()) ** 2).sum()
    r2 = 1 - sse / sst
    adj = 1 - (1 - r2) * (n - 1) / (n - k)
    u = X * e[:, None]
    S = u.T @ u
    pos = {int(q): i for i, q in enumerate(qidx)}
    for j in range(1, L + 1):
        w = 1 - j / (L + 1)
        G = np.zeros((k, k))
        for i, q in enumerate(qidx):
            s = pos.get(int(q) - j)
            if s is not None:
                G += np.outer(u[i], u[s])
        S += w * (G + G.T)
    V = XtXi @ S @ XtXi * n / (n - k)
    se = np.sqrt(np.diag(V))
    tc = stats.t.ppf(0.975, n - k)
    return dict(b=b, se=se, lo=b - tc * se, hi=b + tc * se, r2=r2, adj=adj, n=n, k=k, V=V, e=e, tc=tc)

def wald_p(res, idx):
    bR = res["b"][idx]; VR = res["V"][np.ix_(idx, idx)]
    W = float(bR @ np.linalg.solve(VR, bR))
    return W, float(stats.chi2.sf(W, len(idx)))

EXPL_ROWS = []
def explanatory():
    out = []
    recs = []
    for n in range(START + 2, END + 1):  # t from 2009 Q3 (needs dC_{t-1})
        recs.append(dict(n=n, qy=qoy(n), y=Cn[n] - Cn[n - 1], lag=(Cn[n - 1] - Cn[n - 2]), claim=Rn[n] - Rn[n - 1],
                         post=int(n >= N(2017, 1))))
    df = pd.DataFrame(recs)
    qy = df.qy.values
    D = np.column_stack([np.ones(len(df)), (qy == 2), (qy == 3), (qy == 4), df.lag.values]).astype(float)
    Xa = np.column_stack([D, df.claim.values])
    yv = df.y.values; qidx = df.n.values
    res_nc = ols_hac(yv, D, qidx)
    res_a = ols_hac(yv, Xa, qidx)
    names_nc = ["const", "Q2", "Q3", "Q4", "dC_lag1"]
    names_a = names_nc + ["dR_claim"]
    W, pW = wald_p(res_a, [5])
    out.append(dict(model="full_sample_no_claim", sample="2009Q3-2024Q2", n=res_nc["n"], k=res_nc["k"], adj_r2=res_nc["adj"], r2=res_nc["r2"], note=""))
    out.append(dict(model="full_sample_augmented", sample="2009Q3-2024Q2", n=res_a["n"], k=res_a["k"], adj_r2=res_a["adj"], r2=res_a["r2"],
                    note="claim slope %.4f [%.4f, %.4f] se %.4f; HAC Wald chi2(1)=%.3f p=%.4f; delta adj R2 = %.4f" % (
                        res_a["b"][5], res_a["lo"][5], res_a["hi"][5], res_a["se"][5], W, pW, res_a["adj"] - res_nc["adj"])))
    coef_rows = []
    for nm, i in zip(names_a, range(len(names_a))):
        coef_rows.append(dict(model="full_sample_augmented", sample="2009Q3-2024Q2", term=nm, coef=res_a["b"][i], se_hac=res_a["se"][i],
                              ci_lo=res_a["lo"][i], ci_hi=res_a["hi"][i], n=res_a["n"]))
    # era fits
    era = {"2009Q3-2016Q4": df.n <= N(2016, 4), "2017Q1-2024Q2": df.n >= N(2017, 1)}
    era_rows = []
    for en, msk in era.items():
        m = msk.values
        if m.sum() < 12 or (m.sum() - 6) < 6:
            raise SystemExit("era support failed")
        rn = ols_hac(yv[m], D[m], qidx[m]); ra = ols_hac(yv[m], Xa[m], qidx[m])
        Wc, pc = wald_p(ra, [5])
        era_rows.append(dict(model="era_augmented", sample=en, n=ra["n"], k=ra["k"], df_resid=ra["n"] - ra["k"], adj_r2=ra["adj"], r2=ra["r2"],
                             adj_r2_no_claim=rn["adj"], delta_adj_r2=ra["adj"] - rn["adj"],
                             claim_coef=ra["b"][5], claim_ci_lo=ra["lo"][5], claim_ci_hi=ra["hi"][5], claim_se_hac=ra["se"][5],
                             claim_wald_p=pc, note="within-era full spec"))
    # pooled interaction: all terms x post, test claim x post
    post = df.post.values.astype(float)
    Xp = np.column_stack([Xa, Xa * post[:, None]])
    rp = ols_hac(yv, Xp, qidx)
    Wi, pi = wald_p(rp, [11])
    stab = dict(model="pooled_interaction", sample="2009Q3-2024Q2", n=rp["n"], k=rp["k"], df_resid=rp["n"] - rp["k"],
                claim_slope_era_A=rp["b"][5], claim_slope_era_A_ci=(rp["lo"][5], rp["hi"][5]),
                claim_slope_diff_post=rp["b"][11], claim_slope_diff_ci=(rp["lo"][11], rp["hi"][11]),
                claim_slope_era_B=rp["b"][5] + rp["b"][11], stab_wald_chi2=Wi, stab_p=pi)
    # descriptive exclusion of the 2020Q4 and 2021Q1 perimeter quarters (as targets)
    keep = ~df.n.isin([N(2020, 4), N(2021, 1)]).values
    rx = ols_hac(yv[keep], Xa[keep], qidx[keep])
    Wx, px = wald_p(rx, [5])
    excl = dict(model="sensitivity_exclude_2020Q4_2021Q1", sample="2009Q3-2024Q2 minus 2 target quarters", n=rx["n"], k=rx["k"],
                adj_r2=rx["adj"], claim_coef=rx["b"][5], claim_ci_lo=rx["lo"][5], claim_ci_hi=rx["hi"][5], claim_wald_p=px)
    # descriptives: shares by era with exact denominators
    desc = []
    for en, lo_, hi_ in [("2009Q1-2016Q4", N(2009, 1), N(2016, 4)), ("2017Q1-2024Q2", N(2017, 1), N(2024, 2))]:
        ns = [n for n in range(lo_, hi_ + 1)]
        cr = [Cn[n] / Rn[n] for n in ns]
        nps = [(NIEn[n] - Cn[n]) / NIEn[n] for n in ns]
        cn = [Cn[n] / NIEn[n] for n in ns]
        desc.append(dict(regime=en, n_quarters=len(ns), comp_over_rev_median=float(np.median(cr)), comp_over_rev_mean=float(np.mean(cr)),
                         comp_over_nie_median=float(np.median(cn)), nonpay_share_nie_median=float(np.median(nps)),
                         nonpay_share_nie_mean=float(np.mean(nps)), denominator_note="quarters with Comp, R=NII+NIR, NIE in USD bn"))
    # sign and interval relative to 0 and 1 for claim slope
    b5, lo5, hi5 = res_a["b"][5], res_a["lo"][5], res_a["hi"][5]
    sign_note = dict(claim_slope=b5, ci=(lo5, hi5), expected_sign="+", sign_matches=bool(b5 > 0),
                     ci_excludes_zero=bool(lo5 > 0 or hi5 < 0), ci_excludes_one=bool(lo5 > 1 or hi5 < 1))
    return out, coef_rows, era_rows, stab, excl, desc, sign_note, pW, pi

# ================= cell construction and scoring =================
def build_cells():
    cells = []
    for o in range(N(2017, 2), N(2022, 1) + 1):          # primary matched Q grid (F origins)
        for h in range(1, 10):
            cells.append(dict(grid="Q_primary", clock="Q", o=o, h=h, min_t=None))
    for o in range(N(2022, 2), N(2024, 1) + 1):          # secondary h1 (zero promotion weight)
        cells.append(dict(grid="Q_secondary", clock="Q", o=o, h=1, min_t=None))
    for o in range(N(2022, 2), N(2023, 2) + 1):          # secondary h4
        cells.append(dict(grid="Q_secondary", clock="Q", o=o, h=4, min_t=None))
    for T in range(N(2018, 1), N(2024, 2) + 1):          # EVE targets 2018Q1-2024Q2, origin T-1
        assert T in EVE_T, "EVE clock missing for %s" % lab(T)
        cells.append(dict(grid="EVE", clock="EVE", o=T - 1, h=1, min_t=N(2014, 1), T=T))
    for c in cells:
        c["t"] = c["o"] + c["h"]
        assert c["t"] <= END, "target beyond 2024 Q2 cutoff"
    return cells

def score_cell(c):
    o, h, t = c["o"], c["h"], c["t"]
    f = feats(o, t)
    rows = training_rows(o, h, c["min_t"])
    fa = fit_ridge(rows, True)
    fn = fit_ridge(rows, False)
    B = Cn[o]
    feat_avail = f["x"] is not None and f["dC"] is not None
    x_active = fa["status"] == "fit" and ("x" in fa["active"])
    if fa["status"] != "fit":
        aug = nc = B; status = "fallback"; reason = fa["reason"]
    elif not feat_avail:
        aug = nc = B; status = "fallback"; reason = "issue_feature_unavailable"
    else:
        aug = B + predict(fa, f["dC"], f["x"], f["qy"])
        nc = B + predict(fn, f["dC"], f["x"], f["qy"])
        status = "fit"
        reason = ("x_zero_variance_in_fit_window" if not x_active else "") + (fa["reason"] if fa["reason"] else "")
    feature_eligible = bool(status == "fit" and x_active and feat_avail)
    rec = dict(grid=c["grid"], clock=c["clock"], origin=lab(o), target=lab(t), h=h, target_year=K(t)[0],
               issue_time=(CL[K(t)]["eve_cutoff_ny"] if c["clock"] == "EVE" else lab(o) + " quarter-end 23:59:59 America/New_York"),
               n_train=fa["n"], train_first_origin=(lab(rows[0]["o"]) if rows else ""),
               train_last_target=(lab(rows[-1]["t"]) if rows else ""),
               fit_status=status, fallback_or_zero_reason=reason, feature_available=bool(feat_avail),
               feature_eligible=feature_eligible,
               actual_C=Cn[t], base_B_RL_C=B, sr_C=(Cn[f["msr"]] if f["msr"] is not None else np.nan),
               sr_quarter=(lab(f["msr"]) if f["msr"] is not None else ""),
               noclaim_C=nc, candidate_C=aug, dC_origin=(f["dC"] if f["dC"] is not None else np.nan),
               feature_x=(f["x"] if f["x"] is not None else np.nan))
    if fa["status"] == "fit":
        rec.update(aug_r2_in=fa["r2"], aug_adj_r2_in=fa["adj"], nc_r2_in=fn["r2"], nc_adj_r2_in=fn["adj"],
                   aug_slope_x_raw=fa["raw"].get("x", np.nan), aug_slope_dC_raw=fa["raw"].get("dC", np.nan))
    # aggregate PPNR translation (single-family: NIE += augmented - no-claim)
    if c["grid"] == "Q_primary":
        fd = FN[(o, h)]
        b_II, b_IE, b_NIR, b_NIE = fd["II"], fd["IE"], fd["NIR"], fd["NIE"]
        base_src = "F"
        rec.update(F_PPNR=fd["PPNR_F"], F_NIE=b_NIE, F_NII=b_II - b_IE)
    elif c["grid"] == "EVE":
        b_II, b_IE, b_NIR, b_NIE = IIn[o], IEn[o], NIRn[o], NIEn[o]
        base_src = "RL_components_prev_release"
        rec.update(F_PPNR=np.nan, F_NIE=b_NIE, F_NII=b_II - b_IE)
    else:
        b_II = None; base_src = "none"
        rec.update(F_PPNR=np.nan, F_NIE=np.nan, F_NII=np.nan)
    rec["aggregate_base_src"] = base_src
    if b_II is not None:
        d_comp = aug - nc
        b_NII = b_II - b_IE
        nie_c = b_NIE + d_comp
        rec.update(
            comp_revision=d_comp,
            PPNR_cand=b_NII + b_NIR - nie_c,
            NIE_cand=nie_c,
            PPNR_base=b_NII + b_NIR - b_NIE,
            PPNR_RL=PPn[o],
            PPNR_SR=(PPn[f["msr"]] if f["msr"] is not None else np.nan),
            NII_base=b_NII, NIR_base=b_NIR,
        )
    rec.update(actual_PPNR=PPn[t], actual_NII=NIIn[t], actual_NIR=NIRn[t], actual_NIE=NIEn[t])
    return rec

def cum_path(df):
    p = df[df.grid == "Q_primary"].copy()
    rows = []
    for o, g in p.groupby("origin"):
        g = g.sort_values("h")
        if len(g) == 9:
            rows.append(dict(origin=o, cum_PPNR_cand=g.PPNR_cand.sum(), cum_PPNR_F=g.F_PPNR.sum(), cum_PPNR_actual=g.actual_PPNR.sum(),
                             cum_err_cand=(g.PPNR_cand - g.actual_PPNR).sum(), cum_err_F=(g.F_PPNR - g.actual_PPNR).sum()))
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

def contrast_cols(name):
    """return (cand_col, bench_col, actual_col)"""
    m = {
        "C_NC": ("candidate_C", "noclaim_C", "actual_C"),
        "C_RL": ("candidate_C", "base_B_RL_C", "actual_C"),
        "C_SR": ("candidate_C", "sr_C", "actual_C"),
        "PF": ("PPNR_cand", "F_PPNR", "actual_PPNR"),
        "PRL": ("PPNR_cand", "PPNR_RL", "actual_PPNR"),
        "PSR": ("PPNR_cand", "PPNR_SR", "actual_PPNR"),
        "PBASE": ("PPNR_cand", "PPNR_base", "actual_PPNR"),
        "NIE_G": ("NIE_cand", "F_NIE", "actual_NIE"),
    }
    return m[name]

CONTRAST_NAME = {"RL": "C_RL", "SR": "C_SR", "NC": "C_NC", "PF": "PF", "PRL": "PRL", "PSR": "PSR", "PBASE": "PBASE"}
CONTRAST_LABEL = {"C_RL": "native C vs RL", "C_SR": "native C vs SR", "C_NC": "native C vs no-claim", "PF": "PPNR vs F (aggregate base, Q)",
                  "PRL": "PPNR vs aggregate RL", "PSR": "PPNR vs aggregate SR", "PBASE": "PPNR vs aggregate base (EVE RL components)"}

def slot_frame(df, slot_name, eligible_only):
    s = SLOTS[slot_name]
    d = df[s["filt"](df)].copy()
    if eligible_only:
        d = d[d.feature_eligible]
    contrasts = [CONTRAST_NAME[x] for x in s["native"] + s["agg"]]
    # aggregate contrasts only where PPNR candidate exists; native only where C forecast exists
    need = []
    for cn in contrasts:
        cc, bc, ac = contrast_cols(cn)
        need += [cc, bc, ac]
    need = list(dict.fromkeys(need))
    d = d.dropna(subset=need)
    # one exact intersection per slot: keep cells where all contrasts exist
    d["w"] = 1.0 / d.groupby("target").target.transform("count")
    d["tn"] = [N(int(t.split()[0]), int(t.split()[1][1])) for t in d.target]
    return d, contrasts

def metrics_for(d, cn):
    cc, bc, ac = contrast_cols(cn)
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
    cc, bc, ac = contrast_cols(cn)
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
    r2s = None
    sb = cnt @ Sb; sc = cnt @ Sc
    okr = sb > 0
    r2s = 1 - sc[okr] / sb[okr]
    lo, hi = np.percentile(Dstar, [2.5, 97.5])
    rlo, rhi = (np.percentile(r2s, [2.5, 97.5]) if len(r2s) else (np.nan, np.nan))
    loyo = {}
    for y in sorted(set(yr[W > 0])):
        m = (yr != y)
        Wm = W[m].sum()
        Dm = Ac[m].sum() / Wm - Ab[m].sum() / Wm if Wm > 0 else np.nan
        loyo[int(y)] = float(Dm)
    return dict(p=float(p), D=float(D), D_ci=(float(lo), float(hi)), R2_ci=(float(rlo), float(rhi)), n_valid=nvalid,
                valid_share=nvalid / NB, loyo=loyo, loyo_all_negative=all(v < 0 for v in loyo.values()),
                blocks=None)

def run_all():
    cells = build_cells()
    recs = [score_cell(c) for c in cells]
    df = pd.DataFrame(recs)
    df["target"] = df.target
    return df


GATE_GAIN, GATE_NIE, VALID_MIN = 5.0, 10.0, 0.95

def main():
    os.makedirs(OUT, exist_ok=True)
    rep = {}
    # ---- explanatory ----
    out, coef_rows, era_rows, stab, excl, desc, sign_note, pW, pi = explanatory()
    expl = pd.DataFrame(out + era_rows + [excl])
    expl.to_csv(os.path.join(OUT, "explanatory.csv"), index=False)
    pd.DataFrame(coef_rows).to_csv(os.path.join(OUT, "explanatory_coefficients.csv"), index=False)
    pd.DataFrame(desc).to_csv(os.path.join(OUT, "explanatory_descriptives.csv"), index=False)
    stab_row = {k: (str(v) if isinstance(v, tuple) else v) for k, v in stab.items()}
    pd.DataFrame([stab_row]).to_csv(os.path.join(OUT, "explanatory_stability_pooled.csv"), index=False)
    rep["expl"] = dict(claim_p=pW, stab_p=pi, sign=sign_note, stab=stab)
    # ---- cells ----
    df = run_all()
    df.to_csv(os.path.join(OUT, "forecasts.csv"), index=False)
    fitcols = ["grid", "clock", "origin", "target", "h", "n_train", "train_first_origin", "train_last_target", "fit_status",
               "fallback_or_zero_reason", "feature_available", "feature_eligible", "aug_slope_dC_raw", "aug_slope_x_raw",
               "aug_r2_in", "aug_adj_r2_in", "nc_r2_in", "nc_adj_r2_in"]
    df[[c for c in fitcols if c in df.columns]].to_csv(os.path.join(OUT, "fit.csv"), index=False)
    cum = cum_path(df)
    cum.to_csv(os.path.join(OUT, "path_cumulative.csv"), index=False)
    # counts & support
    cnt = df.groupby(["grid", "h"]).agg(cells=("origin", "size"), fit=("fit_status", lambda s: int((s == "fit").sum())),
                                        feature_eligible=("feature_eligible", "sum"),
                                        feature_available=("feature_available", "sum")).reset_index()
    cnt.to_csv(os.path.join(OUT, "grid_counts.csv"), index=False)
    fb = df[df.fit_status != "fit"][["grid", "origin", "target", "h", "fallback_or_zero_reason"]]
    fb.to_csv(os.path.join(OUT, "fallback_cells.csv"), index=False)
    xpos = df[(df.fit_status == "fit") & df.feature_eligible]
    rep["signs"] = dict(n_eligible_fits=len(xpos), x_slope_pos=int((xpos.aug_slope_x_raw > 0).sum()),
                        x_slope_neg=int((xpos.aug_slope_x_raw < 0).sum()),
                        n_fallback=int((df.fit_status != "fit").sum()), n_cells=len(df))
    # ---- slots ----
    score_rows = []
    slot_summary = {}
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
            for cn in contrasts + (["NIE_G"] if (spec["guard"] and sname != "path" or sname == "path") else []):
                if cn == "NIE_G" and not spec["guard"]:
                    continue
                if cn == "NIE_G":
                    cc, bc, ac = contrast_cols("NIE_G")
                    e_c = (d[cc] - d[ac]).abs(); e_b = (d[bc] - d[ac]).abs()
                    gr = float((d.w * e_c).sum() / (d.w * e_b).sum() - 1) * 100
                    score_rows.append(dict(slot=sname, variant=variant, contrast_code="NIE_GUARD",
                                           contrast="NIE MAE vs regulatory base (guardrail, +% = deterioration)",
                                           n_cells=len(d), n_targets=d.target.nunique(), MAE_cand=float((d.w * e_c).sum() / d.w.sum()),
                                           MAE_bench=float((d.w * e_b).sum() / d.w.sum()), gain_pct=-gr,
                                           deterioration_pct=gr))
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
            # eligible-row candidate vs no-claim (required gate element)
            slot_summary[(sname, variant)] = cov
    scores = pd.DataFrame(score_rows)
    scores.to_csv(os.path.join(OUT, "scores.csv"), index=False)
    rep["cov"] = {f"{k[0]}|{k[1]}": v for k, v in slot_summary.items()}
    # NC on eligible rows
    nc_elig = {}
    for sname in ["EVE", "h1", "h4", "h1_secondary", "h4_secondary"]:
        d, _ = slot_frame(df, sname, eligible_only=True)
        if len(d):
            m = metrics_for(d, "C_NC")
            nc_elig[sname] = dict(n=m["n_cells"], D_MAE_candidate_minus_nc=m["D_MAE"], gain_pct=m["gain_pct"])
    rep["nc_eligible"] = nc_elig
    # ---- gates and raw p ----
    raw_rows = []
    gate_rows = []
    rp = {}
    for sname in ["EVE", "h1", "h4", "path"]:
        full = scores[(scores.slot == sname) & (scores.variant == "full_grid_with_fallback") & (scores.contrast_code != "NIE_GUARD")]
        guard = scores[(scores.slot == sname) & (scores.variant == "full_grid_with_fallback") & (scores.contrast_code == "NIE_GUARD")]
        g1 = slot_summary[(sname, "full_grid_with_fallback")]
        gate1 = (g1["coverage"] >= 0.75) and (g1["n_targets"] >= 16) and (g1["n_years"] >= 5) and (g1["feature_avail_share"] >= 0.75)
        if sname == "path":
            gate1 = gate1 and (g1.get("complete_nine_lead_origins", 0) >= 15)
        g2_ok = True; notes = []
        for _, r in full.iterrows():
            ok = (r.gain_pct >= GATE_GAIN) and (r.OOS_R2 > 0) and r.loyo_all_negative and (r.valid_share >= VALID_MIN)
            if not ok:
                g2_ok = False
            notes.append("%s: gain %.2f%%, R2 %.3f, loyo_neg=%s, valid %.3f, p=%.4f" % (r.contrast_code, r.gain_pct, r.OOS_R2, r.loyo_all_negative, r.valid_share, r.p_onesided))
        if len(guard):
            gd = float(guard.deterioration_pct.iloc[0])
            nie_ok = gd <= GATE_NIE
            g2_ok = g2_ok and nie_ok
            notes.append("NIE guardrail deterioration %.2f%% (limit 10%%)" % gd)
        slot_p = float(full.p_onesided.max()) if len(full) else 1.0
        if len(full) and (full.valid_share < VALID_MIN).any():
            slot_p = 1.0
        zero_feat = bool(df[SLOTS[sname]["filt"](df)].feature_x.abs().max() == 0)
        if zero_feat:
            slot_p = 1.0
            notes.append("ZERO-VARIANCE FEATURE: x identically 0 on every scored cell of this slot (SR quarter = last observed quarter), slot inapplicable, p=1")
        nc_row = [x for x in full.itertuples() if x.contrast_code == "C_NC"]
        nc_ok = True
        if nc_row and sname in nc_elig:
            nc_ok = nc_elig[sname]["D_MAE_candidate_minus_nc"] < 0
        rp[sname] = dict(raw_p=slot_p, gate1=bool(gate1), gate2=bool(g2_ok and nc_ok), notes=" | ".join(notes),
                         nc_eligible_positive=bool(nc_ok), guard=(float(guard.deterioration_pct.iloc[0]) if len(guard) else None))
        if zero_feat:
            g2_ok = False
        gate_rows.append(dict(slot=sname, gate1_coverage_support=bool(gate1), gate2_comparators_and_guardrail=bool(g2_ok and nc_ok),
                              raw_p_max=slot_p, detail=" | ".join(notes)))
    gates = pd.DataFrame(gate_rows)
    gates.to_csv(os.path.join(OUT, "gates_local.csv"), index=False)
    raw = [
        dict(family="H-COMP", item="explanatory_claim", raw_p=pW, applicable=True, note="HAC Wald chi2(1) two-sided, claim = dR, expected +"),
        dict(family="H-COMP", item="explanatory_stability", raw_p=pi, applicable=True, note="pooled interaction post2016 x claim, HAC, two-sided"),
    ]
    for sname in ["EVE", "h1", "h4", "path"]:
        note = {"EVE": "assumption_based_eve (deadline-assumed Y-9C availability, lead decision); max over native RL/SR/NC + PPNR bridged contrasts",
                "h1": "max over native RL/SR/NC + PPNR vs F, aggregate RL, aggregate SR (bridged, definitional Comp-in-NIE)",
                "h4": "max over native RL/SR/NC + PPNR vs F, aggregate RL, aggregate SR (bridged, definitional Comp-in-NIE)",
                "path": "max over PPNR vs F, aggregate RL, aggregate SR on the complete 9-lead grid; NIE guardrail separate"}[sname]
        raw.append(dict(family="H-COMP", item="utility_" + sname, raw_p=rp[sname]["raw_p"], applicable=True, note=note))
    rawdf = pd.DataFrame(raw)
    rawdf.to_csv(os.path.join(OUT, "raw_p.csv"), index=False)
    rep["raw"] = raw
    rep["gates"] = gate_rows
    json.dump(rep, open(os.path.join(OUT, "run_summary.json"), "w"), indent=1, default=lambda o: float(o) if hasattr(o, "__float__") else str(o))
    print(rawdf.to_string())
    print(gates.to_string())
    print(json.dumps(rep["signs"], indent=1), json.dumps(rep["nc_eligible"], indent=1))
    print(cnt.to_string())
    print(scores[["slot", "variant", "contrast_code", "n_cells", "MAE_cand", "MAE_bench", "gain_pct", "OOS_R2", "p_onesided", "valid_share"]].to_string())

if __name__ == "__main__":
    main()
