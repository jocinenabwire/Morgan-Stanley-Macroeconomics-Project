"""H-IB training run (Haiku 5.5 high). Target: SEC IS investment-banking revenue (IS_IB_revenue in
ms_sec_training.csv; USD bn per quarter; 10-Q / derived-Q4 values with filing-date public-by bound).
Claim: equal-weight peer IB YoY log growth (GS, JPM, BAC, C) from the D01 release panel.
Subline-only: D00 bridge verdict is 'unbridged', so no NIR/PPNR revision is produced and the path slot is unscorable.
Mechanism checks (IPO, corporate bond issuance, completed M&A): no series could be built -> data_unavailable (p = NA; lead decision).
Writes training outputs only. Every mixed-period input passes load_inputs.gated() on the raw leading key (<= 2024 Q2).
The test period (2024 Q3+) is not read, not scored, not frozen here. No multiplicity decision is taken here."""
import os, json, math, calendar, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from load_inputs import (gated, rows_as_dicts, qkey, qlabel, sha256, fnum, D00, D01, D02, ROOT)

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # .../runs/H-IB
SEED = 20261127
NB = 10000
LAGS = 4
LAM = 1.0
MIN_ROWS, MAX_ROWS = 16, 24
GATE_GAIN, GATE_NIR, VALID_MIN = 5.0, 10.0, 0.95
BANKS = ["GS", "JPM", "BAC", "C"]


def N(y, q): return y * 4 + (q - 1)
def K(n): return (n // 4, n % 4 + 1)
def lab(n): return qlabel(K(n))
def qoy(n): return n % 4 + 1
def qend(n):
    y, q = K(n); m = 3 * q
    return dt.date(y, m, calendar.monthrange(y, m)[1])
def qend_cut(n): return dt.datetime.combine(qend(n), dt.time(23, 59, 59))


# ---------------- inputs (gated on raw leading key) ----------------
hS, rS, rejS, _ = gated(os.path.join(D00, "ms_sec_training.csv"), 1)
SEC = rows_as_dicts(hS, rS)
IS, PUB, IS_META = {}, {}, {}
for r in SEC:
    if r["metric"] != "IS_IB_revenue":
        continue
    n = N(*qkey(r["quarter"]))
    assert r["native_unit"] == "USD million"
    assert abs(float(r["native_value"]) / 1000.0 - float(r["amount_usd_bn"])) < 1e-9
    assert r["public_by_bound"] == r["filing_date"]
    IS[n] = float(r["amount_usd_bn"])
    PUB[n] = dt.date.fromisoformat(r["public_by_bound"])
    IS_META[n] = dict(doc=r["document_type"], restatement=r["restatement_status"], restated_value=r["restated_value"],
                      accession=r["accession"])
START_IS = min(IS); END = max(IS)
assert START_IS == N(2014, 1) and END == N(2024, 2) and len(IS) == 42
# the other three SEC mechanism metrics are only counted (for the data_unavailable note), not used
SUBLINES = {m: sum(1 for r in SEC if r["metric"] == m and r["amount_usd_bn"].strip() != "")
            for m in ["IS_equity_underwriting_revenue", "IS_fixed_income_underwriting_revenue", "IS_advisory_revenue"]}

hC, rC, rejC, _ = gated(os.path.join(D00, "ms_clock.csv"), 0)
CLK = rows_as_dicts(hC, rC)
EVE_CUT, EVE_DATE, EVE_META = {}, {}, {}
for r in CLK:
    n = N(*qkey(r["target_quarter"]))
    if n < START_IS or not r["eve_cutoff_ny"]:
        continue
    EVE_CUT[n] = dt.datetime.strptime(r["eve_cutoff_ny"][:19], "%Y-%m-%d %H:%M:%S")
    EVE_DATE[n] = EVE_CUT[n].date()
    EVE_META[n] = dict(ms_results_date=r["ms_results_date"], source=r["ms_results_date_source"], status=r["clock_status"],
                       strict=r["strict_eve_verified"])
assert min(EVE_CUT) == N(2014, 1) and max(EVE_CUT) == END and len(EVE_CUT) == 42

hP, rP, rejP, _ = gated(os.path.join(D01, "peer_capital_markets_training.csv"), 1)
PEER = rows_as_dicts(hP, rP)
RAW, ACC = {}, {}
for r in PEER:
    if r["metric"] != "ib":
        continue
    b = r["bank"]; n = N(*qkey(r["fiscal_quarter"]))
    acc = dt.datetime.strptime(r["accepted_timestamp_et"][:19], "%Y-%m-%d %H:%M:%S") if r["accepted_timestamp_et"].strip() else None
    RAW[(b, n)] = dict(val=fnum(r["amount_usd_bn"]), status=r["status"], rounded=("rounded" in r["status"]),
                       label=r["source_label"], acc=acc, form=r["form"], accession=r["accession"])
    if acc is not None:
        ACC[(b, n)] = acc

hX, rX, rejX, _ = gated(os.path.join(D01, "exclusion_register.csv"), 1)
EXC = {(r["bank"], N(*qkey(r["fiscal_quarter"]))) for r in rows_as_dicts(hX, rX) if r["metric"] == "ib"}
EXC_REASON = {(r["bank"], N(*qkey(r["fiscal_quarter"]))): r["reason"] for r in rows_as_dicts(hX, rX) if r["metric"] == "ib"}

hB, rB, rejB, _ = gated(os.path.join(D01, "definition_breaks.csv"), 2)
BRK = [(r["bank"], N(*qkey(r["first_quarter"]))) for r in rows_as_dicts(hB, rB) if r["metric"] == "ib"]

hM, rM, rejM, _ = gated(os.path.join(D02, "macro_activity_training.csv"), 0)
MAC = rows_as_dicts(hM, rM)
MECH_COUNTS = {c: sum(1 for r in MAC if r[c].strip() != "") for c in ["ipo_proceeds_bn", "corporate_bond_issue_bn", "completed_ma_bn"]}

REJECTED = dict(ms_sec=rejS, ms_clock=rejC, peers=rejP, exclusion_register=rejX, definition_breaks=rejB, macro_activity=rejM)
assert all(v == 0 for v in REJECTED.values()), REJECTED


# ---------------- admitted peer values per scenario ----------------
def admitted(scenario):
    adm = {}
    for (b, n), d in RAW.items():
        v = d["val"]
        if v is None or v <= 0:              # strictly positive comparable values only
            continue
        if (b, n) in EXC:                    # exclusion register applied exactly
            continue
        if scenario == "S1" and (b, n) in BRK:          # break cell removed (YoY touching it drops)
            continue
        if scenario == "S2" and b in ("GS", "BAC", "C") and any(bb == b for bb, _ in BRK):   # flagged bank series removed
            continue
        if scenario == "S3" and d["rounded"]:            # rounded BAC narratives removed
            continue
        adm[(b, n)] = v
    return adm

SCEN = ["primary", "S1", "S2", "S3"]
ADM = {s: admitted(s) for s in SCEN}


def bank_logs(adm, u, cut):
    """per-bank log YoY for quarter u. cut=None -> explanatory (no clock); else both original releases must be accepted by cut."""
    out = {}
    for b in BANKS:
        a = adm.get((b, u)); p = adm.get((b, u - 4))
        if a is None or p is None:
            continue
        if cut is not None:
            ta = ACC.get((b, u)); tp = ACC.get((b, u - 4))
            if ta is None or tp is None or ta > cut or tp > cut:
                continue
        out[b] = math.log(a / p)
    return out


def factor_expl(scn, t):
    lg = bank_logs(ADM[scn], t, None)
    if len(lg) < 2:
        return None
    return dict(u=t, f=float(np.mean(list(lg.values()))), banks=sorted(lg), logs=lg)


def factor_Q(scn, o):
    """Q clock: latest completed u <= o with >=2 eligible banks; both original operands accepted by quarter-end o."""
    cut = qend_cut(o)
    for u in range(o, N(2015, 1) - 1, -1):
        lg = bank_logs(ADM[scn], u, cut)
        if len(lg) >= 2:
            return dict(u=u, f=float(np.mean(list(lg.values()))), banks=sorted(lg), logs=lg)
    return None


def factor_EVE(scn, T):
    """EVE clock: target quarter only (no step-back). Both numerator and prior-year operand accepted by the EVE cutoff."""
    if T not in EVE_CUT:
        return None
    lg = bank_logs(ADM[scn], T, EVE_CUT[T])
    if len(lg) < 2:
        return None
    return dict(u=T, f=float(np.mean(list(lg.values()))), banks=sorted(lg), logs=lg)


def public_by(n, cut_date):
    return (n in PUB) and (PUB[n] <= cut_date)


def latest_public(cut_date, max_index, qoy_target=None):
    """latest index m <= max_index with a SEC IS value public by cut_date (optionally same quarter-of-year)."""
    m = max_index
    while m >= START_IS:
        if m in IS and public_by(m, cut_date) and (qoy_target is None or qoy(m) == qoy_target):
            return m
        m -= 1
    return None


def base_and_change(cut_date, max_index):
    """B = latest public IS (RL); dA = last consecutive public quarterly change (needs both quarters public)."""
    B = latest_public(cut_date, max_index)
    if B is None:
        return None, None
    m = B
    while m - 1 >= START_IS:
        if public_by(m, cut_date) and public_by(m - 1, cut_date) and (m in IS) and (m - 1 in IS):
            return B, IS[m] - IS[m - 1]
        m -= 1
    return B, None


# ---------------- ridge fit (scaled slopes penalised, unpenalised intercept and season dummies) ----------------
def fit_ridge(rows, with_claim):
    n = len(rows)
    if n < MIN_ROWS:
        return dict(status="fallback", reason="insufficient_rows(%d<%d)" % (n, MIN_ROWS), n=n)
    y = np.array([r["y"] for r in rows], dtype=float)
    qy = np.array([r["qy"] for r in rows])
    U = np.column_stack([np.ones(n), (qy == 2), (qy == 3), (qy == 4)]).astype(float)
    if np.linalg.matrix_rank(U) < 4:
        return dict(status="fallback", reason="seasonal_unidentified", n=n)
    cont = {"dA": np.array([r["dA"] for r in rows], dtype=float)}
    if with_claim:
        cont["f"] = np.array([r["f"] for r in rows], dtype=float)
    flags, active, st = [], [], {}
    for nm, v in cont.items():
        sd = v.std(ddof=0)
        if not np.isfinite(sd) or sd == 0:
            flags.append("%s_zero_variance_slope_set_0" % nm)
        else:
            active.append(nm); st[nm] = (v.mean(), sd)
    Z = np.column_stack([(cont[nm] - st[nm][0]) / st[nm][1] for nm in active]) if active else np.zeros((n, 0))
    X = np.column_stack([U, Z])
    Lam = np.diag([0.0] * 4 + [LAM] * len(active))
    beta = np.linalg.solve(X.T @ X + Lam, X.T @ y)
    fitted = X @ beta
    sse = ((y - fitted) ** 2).sum(); sst = ((y - y.mean()) ** 2).sum()
    r2 = 1 - sse / sst if sst > 0 else float("nan")
    p = X.shape[1]
    adj = 1 - (1 - r2) * (n - 1) / (n - p) if (sst > 0 and n - p > 0) else float("nan")
    raw = {nm: beta[4 + j] / st[nm][1] for j, nm in enumerate(active)}
    return dict(status="fit", reason=";".join(flags), n=n, beta=beta, active=active, stats=st, r2=r2, adj=adj, raw=raw,
                first_target=min(r["t"] for r in rows), last_target=max(r["t"] for r in rows))


def predict(fit, vals, qy):
    if fit["status"] != "fit":
        return None
    b = fit["beta"]
    val = b[0] + b[1] * (qy == 2) + b[2] * (qy == 3) + b[3] * (qy == 4)
    for j, nm in enumerate(fit["active"]):
        mu, sd = fit["stats"][nm]
        val += b[4 + j] * (vals[nm] - mu) / sd
    return val


# issue rows: direct ridge on (actual - B), features rebuilt at historical issue cutoff, labels matured by the fit clock
def train_rows_Q(scn, o, h):
    rows = []
    cut_o = qend(o)
    for op in range(N(2015, 2), o - h + 1):
        tp = op + h
        if tp not in IS or not public_by(tp, cut_o):          # label must be matured by o's quarter-end
            continue
        fB = factor_Q(scn, op)
        if fB is None:
            continue
        Bi, dA = base_and_change(qend(op), op)
        if Bi is None or dA is None:
            continue
        rows.append(dict(o=op, t=tp, y=IS[tp] - IS[Bi], dA=dA, f=fB["f"], qy=qoy(tp), fu=fB["u"], banks=";".join(fB["banks"])))
    return sorted(rows, key=lambda r: r["o"])[-MAX_ROWS:]


def train_rows_EVE(scn, T):
    rows = []
    for tp in range(N(2015, 1), T):
        if tp not in IS or tp not in EVE_CUT:
            continue
        if not public_by(tp, EVE_DATE[T]):                    # label matured at T's EVE cutoff
            continue
        fE = factor_EVE(scn, tp)
        if fE is None:
            continue
        Bi, dA = base_and_change(EVE_DATE[tp], tp - 1)
        if Bi is None or dA is None:
            continue
        rows.append(dict(o=tp - 1, t=tp, y=IS[tp] - IS[Bi], dA=dA, f=fE["f"], qy=qoy(tp), fu=fE["u"], banks=";".join(fE["banks"])))
    return sorted(rows, key=lambda r: r["t"])[-MAX_ROWS:]


# ---------------- explanatory OLS with Bartlett HAC (lag 4 calendar quarters, n/(n-k) corrected) ----------------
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
    return dict(b=b, se=se, lo=b - tc * se, hi=b + tc * se, r2=r2, adj=adj, n=n, k=k, V=V_, e=e)


def wald_p(res, idx):
    bR = res["b"][idx]; VR = res["V"][np.ix_(idx, idx)]
    W = float(bR @ np.linalg.solve(VR, bR))
    return W, float(stats.chi2.sf(W, len(idx)))


def explanatory_frame(scn):
    recs = []
    for t in range(N(2015, 1), END + 1):
        fx = factor_expl(scn, t)
        if fx is None or (t - 1) not in IS or (t - 2) not in IS or t not in IS:
            continue
        recs.append(dict(n=t, qy=qoy(t), y=IS[t] - IS[t - 1], lag=IS[t - 1] - IS[t - 2], f=fx["f"], nb=len(fx["banks"]),
                         banks=";".join(fx["banks"]), post=int(t >= N(2017, 1))))
    return pd.DataFrame(recs)


def explanatory(scn="primary"):
    df = explanatory_frame(scn)
    n_rows = len(df)
    out, coef_rows = [], []
    if n_rows < 12 or n_rows - 6 < 6:
        return dict(status="unavailable", n=n_rows), df
    qy = df.qy.values
    D = np.column_stack([np.ones(n_rows), (qy == 2), (qy == 3), (qy == 4), df.lag.values]).astype(float)
    Xa = np.column_stack([D, df.f.values])
    yv = df.y.values; qidx = df.n.values
    res_nc = ols_hac(yv, D, qidx)
    res_a = ols_hac(yv, Xa, qidx)
    W, pW = wald_p(res_a, [5])
    names_a = ["const", "Q2", "Q3", "Q4", "dIS_lag1", "peer_IB_yoy_logfactor"]
    for i, nm in enumerate(names_a):
        coef_rows.append(dict(scenario=scn, term=nm, coef=res_a["b"][i], se_hac=res_a["se"][i], ci_lo=res_a["lo"][i],
                              ci_hi=res_a["hi"][i], n=res_a["n"], units=("USD bn per quarter" if nm not in ("peer_IB_yoy_logfactor",)
                                                                        else "USD bn per unit of log YoY growth")))
    summary = dict(scenario=scn, n=n_rows, k_no_claim=res_nc["k"], k_aug=res_a["k"], df_resid_aug=res_a["n"] - res_a["k"],
                   adj_r2_no_claim=res_nc["adj"], adj_r2_aug=res_a["adj"], delta_adj_r2=res_a["adj"] - res_nc["adj"],
                   claim_wald_chi2_1=W, claim_p_two_sided=pW, claim_coef=res_a["b"][5], claim_ci_lo=res_a["lo"][5],
                   claim_ci_hi=res_a["hi"][5], claim_expected_sign="+", claim_sign_matches=bool(res_a["b"][5] > 0),
                   claim_ci_excludes_zero=bool(res_a["lo"][5] > 0 or res_a["hi"][5] < 0), first_row=lab(int(df.n.min())),
                   last_row=lab(int(df.n.max())), banks_per_row_min=int(df.nb.min()), banks_per_row_max=int(df.nb.max()))
    # stability: era rows and pooled interaction test (both eras must meet support minimums)
    era_support = {}
    for en, msk in {"2015Q1-2016Q4 (2009-2016 era, IS data from 2014Q1)": df.n <= N(2016, 4),
                    "2017Q1-2024Q2": df.n >= N(2017, 1)}.items():
        m = msk.values
        era_support[en] = int(m.sum())
    era_ok = all(v >= 12 and (v - 6) >= 6 for v in era_support.values())
    stab = dict(era_rows=era_support, era_support_ok=era_ok)
    if era_ok:
        post = df.post.values.astype(float)
        Xp = np.column_stack([Xa, Xa * post[:, None]])     # 12 columns: claim slope at 5, claim x post at 11
        rp = ols_hac(yv, Xp, qidx)
        Wi, pi = wald_p(rp, [11])
        stab.update(p=pi, wald_chi2_1=Wi, claim_slope_era_all=rp["b"][5], claim_x_post=rp["b"][11],
                    claim_x_post_ci=(rp["lo"][11], rp["hi"][11]))
    else:
        stab.update(p=1.0, reason="era_support_insufficient: 2015Q1-2016Q4 has %d rows (<12 or <6 residual df); IS and peer history begin 2014Q1; stability unresolved (p=1)" % era_support["2015Q1-2016Q4 (2009-2016 era, IS data from 2014Q1)"])
    return dict(summary=summary, coef_rows=coef_rows, stab=stab, res_a=res_a, res_nc=res_nc, df=df), df


# ================= predictive cells =================
def build_cells():
    cells = []
    for o in range(N(2017, 2), N(2022, 1) + 1):            # primary Q grid (h1..h9)
        for h in range(1, 10):
            cells.append(dict(grid="Q_primary", clock="Q", o=o, h=h))
    for o in range(N(2022, 2), N(2024, 1) + 1):            # secondary h1 (zero promotion weight)
        cells.append(dict(grid="Q_secondary", clock="Q", o=o, h=1))
    for o in range(N(2022, 2), N(2023, 2) + 1):            # secondary h4
        cells.append(dict(grid="Q_secondary", clock="Q", o=o, h=4))
    for T in range(N(2018, 1), END + 1):                   # EVE targets 2018Q1-2024Q2, origin T-1
        cells.append(dict(grid="EVE", clock="EVE", T=T, o=T - 1, h=1))
    for c in cells:
        c["t"] = c["o"] + c["h"] if c["clock"] == "Q" else c["T"]
        assert c["t"] <= END, "target beyond 2024 Q2 cutoff"
    return cells


def score_cell(c, scn="primary"):
    o, h, t = c["o"], c["h"], c["t"]
    if c["clock"] == "Q":
        cut_date = qend(o); issue_time = qend_cut(o).strftime("%Y-%m-%d %H:%M:%S") + " America/New_York"
        Bi, dA = base_and_change(cut_date, o)
        sri = latest_public(cut_date, o, qoy_target=qoy(t))
        fq = factor_Q(scn, o)
        rows = train_rows_Q(scn, o, h)
        ev_label = "Q_documented_public_by (SEC 10-Q/10-K filing-date bound; SEC acceptance for peers)"
    else:
        T = t
        cut_date = EVE_DATE[T]; issue_time = EVE_CUT[T].strftime("%Y-%m-%d %H:%M:%S") + " America/New_York"
        Bi, dA = base_and_change(cut_date, T - 1)
        sri = latest_public(cut_date, T - 1, qoy_target=qoy(t))
        fq = factor_EVE(scn, T)
        rows = train_rows_EVE(scn, T)
        ev_label = "assumption_based_eve (lead label; no Y-9C input in H-IB; SEC/peer public-by documentary)"
    B = IS[Bi] if Bi is not None else np.nan
    SR = IS[sri] if sri is not None else np.nan
    feat_avail = (fq is not None) and (dA is not None) and (Bi is not None)
    fa = fit_ridge(rows, True)
    fn = fit_ridge(rows, False)
    claim_active = fa["status"] == "fit" and ("f" in fa["active"])
    if fa["status"] != "fit":
        aug = nc = B; status = "fallback"; reason = fa["reason"]
    elif not feat_avail:
        aug = nc = B; status = "fallback"; reason = "issue_feature_unavailable"
    else:
        vals = dict(dA=dA, f=fq["f"])
        aug = B + predict(fa, vals, qoy(t)); nc = B + predict(fn, vals, qoy(t))
        status = "fit"
        reason = (("" if claim_active else "claim_slope_not_active_in_fit_window;") + fa["reason"]).strip(";")
    feature_eligible = bool(status == "fit" and claim_active and feat_avail)
    rec = dict(scenario=scn, grid=c["grid"], clock=c["clock"], origin=lab(o), target=lab(t), h=h, target_year=K(t)[0],
               issue_time=issue_time, evidence_label=ev_label,
               B_quarter=(lab(Bi) if Bi is not None else ""), SR_quarter=(lab(sri) if sri is not None else ""),
               feature_quarter=(lab(fq["u"]) if fq is not None else ""),
               feature_lag_quarters=((o - fq["u"]) if (fq is not None and c["clock"] == "Q") else (0 if fq is not None else np.nan)),
               banks_used=(";".join(fq["banks"]) if fq is not None else ""), n_banks=(len(fq["banks"]) if fq is not None else 0),
               n_train=fa["n"], train_first_target=(lab(rows[0]["t"]) if rows else ""),
               train_last_target=(lab(rows[-1]["t"]) if rows else ""),
               fit_status=status, fallback_or_zero_reason=reason, feature_available=bool(feat_avail),
               feature_eligible=feature_eligible, factor=(fq["f"] if fq is not None else np.nan), dA_origin=dA if dA is not None else np.nan,
               actual_IS=IS[t] if t in IS else np.nan, RL_IS=B, SR_IS=SR, noclaim_IS=nc, candidate_IS=aug,
               RL_SR_identical=bool(sri is not None and Bi is not None and sri == Bi))
    if fa["status"] == "fit":
        rec.update(aug_adj_r2_in=fa["adj"], nc_adj_r2_in=fn["adj"], aug_slope_dA_raw=fa["raw"].get("dA", np.nan),
                   aug_slope_f_raw=fa["raw"].get("f", np.nan), nc_slope_dA_raw=fn["raw"].get("dA", np.nan))
    rec["claim_revision_delta"] = aug - nc
    return rec


def run_all(scn="primary"):
    return pd.DataFrame([score_cell(c, scn) for c in build_cells()])


SLOTS = {
    "EVE": dict(filt=lambda d: d.grid == "EVE", block=4, spine=list(range(N(2018, 1), END + 1)), scheduled=26),
    "h1": dict(filt=lambda d: (d.grid == "Q_primary") & (d.h == 1), block=4, spine=list(range(N(2017, 3), N(2022, 2) + 1)), scheduled=20),
    "h4": dict(filt=lambda d: (d.grid == "Q_primary") & (d.h == 4), block=4, spine=list(range(N(2018, 2), N(2023, 1) + 1)), scheduled=20),
    "path": dict(filt=lambda d: (d.grid == "Q_primary"), block=9, spine=list(range(N(2017, 3), END + 1)), scheduled=180),
    "h1_secondary": dict(filt=lambda d: (d.grid == "Q_secondary") & (d.h == 1), block=4, spine=list(range(N(2022, 3), END + 1)), scheduled=8),
    "h4_secondary": dict(filt=lambda d: (d.grid == "Q_secondary") & (d.h == 4), block=4, spine=list(range(N(2023, 2), END + 1)), scheduled=5),
}
SLOT_CONTRASTS = {"EVE": ["C_RL", "C_SR", "C_NC"], "h1": ["C_RL", "C_SR", "C_NC"], "h4": ["C_RL", "C_SR", "C_NC"],
                  "path": [], "h1_secondary": ["C_RL", "C_SR", "C_NC"], "h4_secondary": ["C_RL", "C_SR", "C_NC"]}
CONTRAST_COLS = {
    "C_NC": ("candidate_IS", "noclaim_IS", "actual_IS"),
    "C_RL": ("candidate_IS", "RL_IS", "actual_IS"),
    "C_SR": ("candidate_IS", "SR_IS", "actual_IS"),
}
CONTRAST_LABEL = {"C_RL": "IS IB vs repeat-last (RL)", "C_SR": "IS IB vs seasonal repeat (SR)",
                  "C_NC": "IS IB augmented vs no-claim fit"}


def slot_frame(df, sname, eligible_only):
    s = SLOTS[sname]
    d = df[s["filt"](df)].copy()
    if eligible_only:
        d = d[d.feature_eligible]
    need = []
    for cn in SLOT_CONTRASTS[sname]:
        need += list(CONTRAST_COLS[cn])
    need = list(dict.fromkeys(need))
    d = d.dropna(subset=need) if need else d
    d["w"] = 1.0 / d.groupby("target").target.transform("count") if len(d) else []
    d["tn"] = [N(int(t.split()[0]), int(t.split()[1][1])) for t in d.target] if len(d) else []
    return d


def metrics_for(d, cn):
    cc, bc, ac = CONTRAST_COLS[cn]
    e_c = d[cc] - d[ac]; e_b = d[bc] - d[ac]
    w = d.w; W = w.sum()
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


def paired_inference(d, cn, spine, cnt, b):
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
    # Apple BLAS raises spurious 'divide by zero / overflow' flags on these products; the inputs are finite and
    # the products equal explicit sums exactly (checked in blas_check()). Errors are suppressed only here.
    with np.errstate(all="ignore"):
        denom = cnt @ W
        valid = denom > 0
        mc = (cnt @ Ac)[valid] / denom[valid]; mb = (cnt @ Ab)[valid] / denom[valid]
        sb = cnt @ Sb; sc = cnt @ Sc
    Dstar = mc - mb
    nvalid = int(valid.sum())
    p = (1 + np.sum((Dstar - D) <= D)) / (1 + nvalid)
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
                valid_share=nvalid / NB, loyo=loyo, loyo_all_negative=all(v < 0 for v in loyo.values()) if loyo else False,
                effective_blocks=math.ceil(L / b))


def score_scenario(df, tag):
    """Scores for one scenario. Returns scores DataFrame and slot-level coverage dict. Primary scenario is the registry run."""
    rows, cov = [], {}
    for sname, spec in SLOTS.items():
        L = len(spec["spine"]); b = spec["block"]
        rng = np.random.default_rng(SEED)
        seq = boot_seq(L, b, rng)
        cntm = counts_from(seq, L)
        for variant in ["full_grid_with_fallback", "feature_eligible"]:
            d = slot_frame(df, sname, eligible_only=(variant == "feature_eligible"))
            if len(d) == 0 or len(SLOT_CONTRASTS[sname]) == 0:
                cov[(sname, variant)] = dict(n_paired=len(d), scheduled=spec["scheduled"], coverage=(len(d) / spec["scheduled"]))
                continue
            sl = df[spec["filt"](df)]
            cv = dict(n_paired=len(d), scheduled=spec["scheduled"], coverage=len(d) / spec["scheduled"],
                      n_targets=d.target.nunique(), n_years=d.target_year.nunique(),
                      claim_operational_share=float((d.fit_status == "fit").mean()) if variant == "full_grid_with_fallback" else 1.0,
                      feature_avail_share=float(d.feature_available.mean()), n_feature_eligible=int(d.feature_eligible.sum()),
                      n_RL_eq_SR=int(d.RL_SR_identical.sum()))
            cov[(sname, variant)] = cv
            for cn in SLOT_CONTRASTS[sname]:
                m = metrics_for(d, cn)
                pinf = paired_inference(d, cn, spec["spine"], cntm, b)
                row = dict(scenario=tag, slot=sname, variant=variant, contrast_code=cn, **m)
                row.update(p_onesided=pinf["p"], D_ci_lo=pinf["D_ci"][0], D_ci_hi=pinf["D_ci"][1],
                           R2_ci_lo=pinf["R2_ci"][0], R2_ci_hi=pinf["R2_ci"][1], n_valid_draws=pinf["n_valid"],
                           valid_share=pinf["valid_share"], block_len=b, effective_blocks=math.ceil(L / b),
                           loyo_D={k: round(v, 5) for k, v in pinf["loyo"].items()}, loyo_all_negative=pinf["loyo_all_negative"])
                rows.append(row)
    return pd.DataFrame(rows), cov


# ================= audit: admission log and EVE/Q clock comparison with D01 provisional availability =================
def admission_log():
    rows = []
    for b in BANKS:
        for n in range(N(2014, 1), END + 1):
            d = RAW.get((b, n))
            if d is None:
                continue
            acc = d["acc"]
            rows.append(dict(bank=b, quarter=lab(n), raw_value_usd_bn=d["val"], status=d["status"], rounded_precision=d["rounded"],
                             source_label=d["label"], accepted_et=(acc.strftime("%Y-%m-%d %H:%M:%S") if acc else ""),
                             exclusion_register=((b, n) in EXC), exclusion_reason=EXC_REASON.get((b, n), ""),
                             definition_break_cell=((b, n) in BRK),
                             admitted_primary=((b, n) in ADM["primary"]),
                             admitted_S1=((b, n) in ADM["S1"]), admitted_S3=((b, n) in ADM["S3"]),
                             eve_clock_accepted_by_cutoff=(bool(acc and n in EVE_CUT and acc <= EVE_CUT[n]) if n in EVE_CUT else ""),
                             q_clock_accepted_by_quarter_end=(bool(acc and acc <= qend_cut(n)))))
    return pd.DataFrame(rows)


def clock_comparison():
    """Compare D01 availability.csv (ib rows) with an independent recomputation on the same panel values.
    fiscal_quarter is the MS origin: Q cutoff = that quarter-end 23:59:59 NY; EVE cutoff = ms_clock eve_cutoff_ny.
    The source quarter is the one D01 selected (peer_fiscal_quarter). Stale = Q source quarter other than origin-1."""
    hA, rA, rejA, _ = gated(os.path.join(D01, "availability.csv"), 1)
    AV = rows_as_dicts(hA, rA)
    out = []
    for r in AV:
        if r["metric"] != "ib":
            continue
        T = N(*qkey(r["fiscal_quarter"]))
        if T < START_IS:
            continue
        b = r["bank"]; clk = r["clock"]
        d01_elig = r["eligible"].strip().lower() in ("true", "yes", "1")
        u = N(*qkey(r["peer_fiscal_quarter"])) if r["peer_fiscal_quarter"].strip() else None
        cut = EVE_CUT.get(T) if clk == "EVE" else qend_cut(T)
        acc = ACC.get((b, u)) if u is not None else None
        rv = RAW.get((b, u), {}).get("val") if u is not None else None
        admitted_here = (u is not None and rv is not None and rv > 0 and (b, u) not in EXC)
        mine = bool(admitted_here and acc is not None and cut is not None and acc <= cut)
        d01_val = fnum(r["amount_usd_bn"])
        val_match = ((d01_val is None and rv is None) or (d01_val is not None and rv is not None and abs(d01_val - rv) < 1e-9))
        stale = bool(clk == "Q" and u is not None and u != T - 1)
        out.append(dict(bank=b, origin_fiscal_quarter=r["fiscal_quarter"], clock=clk, D01_eligible=d01_elig,
                        D01_source_quarter=r["peer_fiscal_quarter"], D01_cutoff_ny=r["cutoff_ny"],
                        recomputed_public_by_cutoff_and_admitted=mine, D01_vs_recompute_agree=(d01_elig == mine),
                        D01_amount_matches_panel=val_match, stale_source_quarter_Q=stale))
    return pd.DataFrame(out), rejA


def factor_table():
    rows = []
    for n in range(N(2014, 1), END + 1):
        ex = factor_expl("primary", n)
        ev = factor_EVE("primary", n) if n in EVE_CUT else None
        q = factor_Q("primary", n + 1)     # factor a Q origin at quarter n+1 would use (u <= n+1 : latest usable)
        rows.append(dict(quarter=lab(n),
                         explanatory_factor=(ex["f"] if ex else np.nan), explanatory_banks=(";".join(ex["banks"]) if ex else ""),
                         EVE_factor=(ev["f"] if ev else np.nan), EVE_banks=(";".join(ev["banks"]) if ev else ""),
                         IS_IB_usd_bn=IS.get(n, np.nan), IS_public_by=(str(PUB[n]) if n in PUB else "")))
    return pd.DataFrame(rows)


# ================= gates and raw p (primary scenario only; no multiplicity decision here) =================
def gate_row(sname, scores, cov):
    spec = SLOTS[sname]
    full = scores[(scores.slot == sname) & (scores.variant == "full_grid_with_fallback") & (scores.scenario == "primary")]
    elig = scores[(scores.slot == sname) & (scores.variant == "feature_eligible") & (scores.scenario == "primary")]
    cv = cov.get((sname, "full_grid_with_fallback"), {})
    notes = []
    if sname == "path":
        return dict(slot=sname, gate1=False, gate1_strict=False, gate2=False, raw_p=1.0,
                    detail="UNSCORABLE: subline-only (D00 bridge verdict 'unbridged'); no validated regulatory PPNR identity -> p = 1 (inapplicable)")
    if len(full) == 0:
        return dict(slot=sname, gate1=False, gate1_strict=True, gate2=False, raw_p=1.0, detail="no paired cells")
    g1 = bool(cv.get("coverage", 0) >= 0.75 and cv.get("n_targets", 0) >= 16 and cv.get("n_years", 0) >= 5
              and cv.get("claim_operational_share", 0) >= 0.75)
    notes.append("coverage %.2f (%d/%d); targets %d; years %d; claim operational (fit) share %.2f; feature-available share %.2f; feature-eligible cells %d"
                 % (cv.get("coverage", np.nan), cv.get("n_paired", 0), cv.get("scheduled", 0), cv.get("n_targets", 0), cv.get("n_years", 0),
                    cv.get("claim_operational_share", np.nan), cv.get("feature_avail_share", np.nan), cv.get("n_feature_eligible", 0)))
    g2 = True
    pvals = []
    for _, r in full.iterrows():
        if r.contrast_code == "C_SR" and cv.get("n_RL_eq_SR", 0) == cv.get("n_paired", -1):
            notes.append("C_SR NA: duplicate of RL by construction (design flaw)")
            continue
        ok = (r.gain_pct >= GATE_GAIN) and (r.OOS_R2 > 0) and bool(r.loyo_all_negative) and (r.valid_share >= VALID_MIN)
        g2 = g2 and ok
        pvals.append(r.p_onesided)
        notes.append("%s: gain %.2f%%, OOS R2 %.3f, LOYO all neg %s, valid %.3f, p %.4f, n %d, targets %d" %
                     (r.contrast_code, r.gain_pct, r.OOS_R2, bool(r.loyo_all_negative), r.valid_share, r.p_onesided, r.n_cells, r.n_targets))
    nc_row = elig[elig.contrast_code == "C_NC"]
    if len(nc_row):
        nc_ok = bool(nc_row.D_MAE.iloc[0] < 0)
        notes.append("feature-eligible candidate vs no-claim D_MAE %.4f (n %d)" % (nc_row.D_MAE.iloc[0], nc_row.n_cells.iloc[0]))
        g2 = g2 and nc_ok
    else:
        notes.append("feature-eligible no-claim comparison unavailable")
        g2 = False
    slot_p = float(max(pvals)) if pvals else float("nan")
    if len(full) and (full.valid_share < VALID_MIN).any():
        slot_p = 1.0; notes.append("bootstrap valid share below 95%: p set to 1")
    if not pvals:
        slot_p = float("nan")
    return dict(slot=sname, gate1=g1, gate1_strict=True, gate2=bool(g2), raw_p=slot_p, detail=" | ".join(notes))


def blas_check():
    """Verifies that the matrix products used in the bootstrap equal explicit sums (max abs difference, all slots)."""
    worst, finite = 0.0, True
    df = run_all("primary")
    for sname in SLOTS:
        if not SLOT_CONTRASTS[sname]:
            continue
        spec = SLOTS[sname]; L = len(spec["spine"]); b = spec["block"]
        cnt = counts_from(boot_seq(L, b, np.random.default_rng(SEED)), L)
        d = slot_frame(df, sname, eligible_only=False)
        if len(d) == 0:
            continue
        W = np.zeros(L); pos = {t: i for i, t in enumerate(spec["spine"])}
        for _, r in d.iterrows():
            W[pos[r.tn]] += r.w
        with np.errstate(all="ignore"):
            mm = cnt @ W
        alt = (cnt * W[None, :]).sum(axis=1)
        finite = finite and bool(np.isfinite(mm).all())
        worst = max(worst, float(np.max(np.abs(mm - alt))))
    return dict(max_abs_diff_matmul_vs_explicit_sum=worst, all_products_finite=finite)


def main():
    os.makedirs(OUT, exist_ok=True)
    rep = {"rejected_after_cutoff_records": REJECTED,
           "input_sha256": dict(ms_sec=sha256(os.path.join(D00, "ms_sec_training.csv")), ms_clock=sha256(os.path.join(D00, "ms_clock.csv")),
                                peer_panel=sha256(os.path.join(D01, "peer_capital_markets_training.csv")),
                                exclusion_register=sha256(os.path.join(D01, "exclusion_register.csv")),
                                definition_breaks=sha256(os.path.join(D01, "definition_breaks.csv")),
                                macro_activity=sha256(os.path.join(D02, "macro_activity_training.csv")))}
    rep["mechanism_nonblank_counts"] = MECH_COUNTS
    rep["subline_nonblank_counts"] = SUBLINES
    rep["IS_meta_restatement_values"] = dict(restatement=sorted(set(v["restatement"] for v in IS_META.values())),
                                             restated_value_nonblank=sum(1 for v in IS_META.values() if str(v["restated_value"]).strip()))

    # ---- explanatory (primary + descriptive sensitivities) ----
    expl_rows, coef_all, loyo_rows = [], [], []
    res_primary = None
    for scn in SCEN:
        res, df = explanatory(scn)
        if "summary" in res:
            expl_rows.append(res["summary"]); coef_all += res["coef_rows"]
            if scn == "primary":
                res_primary = (res, df)
        else:
            expl_rows.append(dict(scenario=scn, n=res["n"], status="unavailable (insufficient rows or no peer factor)"))
    pri, pdf = res_primary
    pri_p = pri["summary"]["claim_p_two_sided"]
    stab = pri["stab"]
    pd.DataFrame(expl_rows).to_csv(os.path.join(OUT, "explanatory.csv"), index=False)
    pd.DataFrame(coef_all).to_csv(os.path.join(OUT, "explanatory_coefficients.csv"), index=False)
    pdf.assign(quarter=[lab(x) for x in pdf.n]).to_csv(os.path.join(OUT, "explanatory_rows.csv"), index=False)
    pd.DataFrame([dict(scenario="primary", **{k: (str(v) if isinstance(v, dict) else v) for k, v in stab.items()})]).to_csv(
        os.path.join(OUT, "explanatory_stability.csv"), index=False)
    # leave-one-calendar-year-out (descriptive) on the primary sample
    for y in sorted(set(pdf.n // 4)):
        keep = (pdf.n // 4) != y
        sub = pdf[keep]
        if len(sub) < 12:
            continue
        qy = sub.qy.values
        D = np.column_stack([np.ones(len(sub)), (qy == 2), (qy == 3), (qy == 4), sub.lag.values]).astype(float)
        Xa = np.column_stack([D, sub.f.values])
        ra = ols_hac(sub.y.values, Xa, sub.n.values)
        W, p = wald_p(ra, [5])
        loyo_rows.append(dict(dropped_year=int(y), n=len(sub), claim_coef=ra["b"][5], claim_ci_lo=ra["lo"][5], claim_ci_hi=ra["hi"][5],
                              claim_p=p, sign_positive=bool(ra["b"][5] > 0)))
    pd.DataFrame(loyo_rows).to_csv(os.path.join(OUT, "explanatory_loyo_descriptive.csv"), index=False)
    rep["explanatory_primary"] = pri["summary"]
    rep["stability"] = stab

    # ---- predictive (primary = registry; S1/S2/S3 descriptive) ----
    scores_all, cov_all, grid_out = [], {}, {}
    df_primary = run_all("primary")
    df_primary.to_csv(os.path.join(OUT, "forecasts.csv"), index=False)
    fitcols = ["grid", "clock", "origin", "target", "h", "n_train", "train_first_target", "train_last_target", "fit_status",
               "fallback_or_zero_reason", "feature_available", "feature_eligible", "banks_used", "feature_quarter",
               "aug_slope_dA_raw", "aug_slope_f_raw", "nc_slope_dA_raw", "aug_adj_r2_in", "nc_adj_r2_in"]
    df_primary[[c for c in fitcols if c in df_primary.columns]].to_csv(os.path.join(OUT, "fit.csv"), index=False)
    for scn in SCEN:
        df_s = df_primary if scn == "primary" else run_all(scn)
        if scn != "primary":
            df_s.to_csv(os.path.join(OUT, "forecasts_sensitivity_%s.csv" % scn), index=False)
        sc, cov = score_scenario(df_s, scn)
        scores_all.append(sc)
        if scn == "primary":
            cov_all = cov
            cnt = df_s.groupby(["grid", "h"]).agg(cells=("origin", "size"), fit=("fit_status", lambda s: int((s == "fit").sum())),
                                                  feature_available=("feature_available", "sum"),
                                                  feature_eligible=("feature_eligible", "sum")).reset_index()
            cnt.to_csv(os.path.join(OUT, "grid_counts.csv"), index=False)
            fb = df_s[df_s.fit_status != "fit"][["grid", "origin", "target", "h", "fallback_or_zero_reason"]]
            fb.to_csv(os.path.join(OUT, "fallback_cells.csv"), index=False)
            # path coverage (unscorable, reported only)
            q9 = df_s[df_s.grid == "Q_primary"]
            per_origin = q9.groupby("origin").agg(leads=("h", "nunique"), fit_leads=("fit_status", lambda s: int((s == "fit").sum())),
                                                  feature_eligible_leads=("feature_eligible", "sum"))
            per_origin.reset_index().to_csv(os.path.join(OUT, "path_coverage_unscorable.csv"), index=False)
            grid_out["path_complete_nine_lead_origins"] = int((per_origin.leads == 9).sum())
            grid_out["path_origins_all_nine_fit"] = int((per_origin.fit_leads == 9).sum())
    scores = pd.concat(scores_all, ignore_index=True)
    scores.to_csv(os.path.join(OUT, "scores.csv"), index=False)
    rep["cov_primary"] = {f"{k[0]}|{k[1]}": v for k, v in cov_all.items()}

    # ---- gates and raw p ----
    gate_rows = []
    rp = {}
    for sname in ["EVE", "h1", "h4", "path"]:
        g = gate_row(sname, scores, cov_all)
        gate_rows.append(dict(slot=sname, gate1_coverage_support_clock=g["gate1"], gate1_strict_PROGRAM_clock=g["gate1_strict"],
                              gate2_comparators_and_NC=g["gate2"], raw_p=g["raw_p"], detail=g["detail"]))
        rp[sname] = g["raw_p"]
    pd.DataFrame(gate_rows).to_csv(os.path.join(OUT, "gates_local.csv"), index=False)
    raw = [
        dict(hypothesis_id="IB", item="explanatory_claim", raw_p=pri_p, applicable=True,
             note="HAC Wald chi2(1), two-sided, peer IB YoY log factor, primary sample n=%d" % pri["summary"]["n"]),
        dict(hypothesis_id="IB", item="explanatory_stability", raw_p=1.0, applicable=True,
             note="era support insufficient (2015Q1-2016Q4 n=8 < 12); stability unresolved -> p = 1 per brief"),
        dict(hypothesis_id="IB-IPO", item="mechanism_equity_underwriting_vs_IPO", raw_p=float("nan"), applicable=False,
             note="data_unavailable: IPO proceeds series not built (D02 coverage: 0 quarters); p = NA by lead decision (brief would give 1)"),
        dict(hypothesis_id="IB-BOND", item="mechanism_fixed_income_vs_corporate_bond_issue", raw_p=float("nan"), applicable=False,
             note="data_unavailable: SIFMA gross corporate issuance not built (D02 coverage: 0 quarters); p = NA by lead decision"),
        dict(hypothesis_id="IB-MA", item="mechanism_advisory_vs_completed_MA", raw_p=float("nan"), applicable=False,
             note="data_unavailable: completed M&A series not built (D02 coverage: 0 quarters); p = NA by lead decision"),
    ]
    note_map = {"EVE": "native IS vs RL, SR, no-claim; assumption_based_eve label (no Y-9C input); no aggregate (unbridged)",
                "h1": "native IS vs RL, SR, no-claim; Q_documented clock; no aggregate (unbridged)",
                "h4": "native IS vs RL, SR, no-claim; Q_documented clock; no aggregate (unbridged)",
                "path": "UNSCORABLE: unbridged subline (no PPNR identity); p = 1 (inapplicable)"}
    for sname in ["EVE", "h1", "h4", "path"]:
        raw.append(dict(hypothesis_id="IB", item="utility_" + sname, raw_p=rp[sname], applicable=not (isinstance(rp[sname], float) and np.isnan(rp[sname])),
                        note=note_map[sname]))
    rawdf = pd.DataFrame(raw)
    rawdf.to_csv(os.path.join(OUT, "raw_p.csv"), index=False)
    rep["raw"] = raw
    rep["gates"] = gate_rows
    rep["grid"] = grid_out

    # ---- audit tables ----
    admission_log().to_csv(os.path.join(OUT, "peer_admission_log.csv"), index=False)
    cc, rejA = clock_comparison()
    cc.to_csv(os.path.join(OUT, "clock_recompute_vs_D01_availability.csv"), index=False)
    rep["clock_comparison"] = dict(rows=len(cc), disagreements=int((~cc.D01_vs_recompute_agree).sum()) if len(cc) else 0,
                                   rejected_after_cutoff=rejA)
    factor_table().to_csv(os.path.join(OUT, "factor_by_quarter.csv"), index=False)
    rep["seed"] = SEED; rep["bootstrap_draws"] = NB
    rep["blas_check"] = blas_check()
    json.dump(rep, open(os.path.join(OUT, "run_summary.json"), "w"), indent=1, ensure_ascii=False,
              default=lambda o: float(o) if hasattr(o, "__float__") else str(o))
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    print(rawdf.to_string())
    print(pd.DataFrame(gate_rows).drop(columns=["detail"]).to_string())
    print(pd.DataFrame(expl_rows).to_string())
    print(cnt.to_string() if 'cnt' in dir() else "")
    print(scores[["scenario", "slot", "variant", "contrast_code", "n_cells", "n_targets", "MAE_cand", "MAE_bench", "gain_pct", "OOS_R2", "p_onesided", "valid_share"]].to_string())
    print("cov", {k: v for k, v in rep["cov_primary"].items()})
    print("grid", grid_out, "clock", rep["clock_comparison"])


if __name__ == "__main__":
    main()
