#!/usr/bin/env python3
"""H-FEE training run: SEC WM asset-management revenue (subline-only; bridge unbridged).
Training period only. Every input is gated on its leading quarter key (load_inputs.gated_rows)
and every feature is asserted to use periods <= 2024 Q2 and public dates <= 2024-07-15.
No test-period outcome is read, scored or frozen."""
import sys, os, json, math, calendar, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from load_inputs import load_fee, load_market, load_sec_wm, load_clock, sha256, MS, DRV

RUN = os.path.dirname(HERE)
OUT = RUN
SEED = 20261127
NDRAW = 10000
LAST = None  # set below
def qi(y, q): return y * 4 + (q - 1)
def ql(i): return "%04d Q%d" % (i // 4, i % 4 + 1)
LAST = qi(2024, 2)
def qend(i):
    y, q = i // 4, i % 4 + 1
    m = 3 * q
    return dt.date(y, m, calendar.monthrange(y, m)[1])
def pdate(s):
    s = (s or "").strip()[:10]
    if not s or s.lower() in ("unknown", "na", "nan", "none"):
        return None
    return dt.date.fromisoformat(s)
BR = {qi(2020, 4), qi(2021, 1)}          # WM perimeter transitions (E*TRADE, Eaton Vance)
OUTER_CUT = dt.date(2024, 6, 30)          # firewall date (inputs must not exceed it)
MAX_PUB = dt.date(2024, 7, 15)            # latest issue cutoff in the grid (EVE 2024Q2)

# ---------------- load (gated) ----------------
fee, s_f, b_f, h_f = load_fee()
mkt, s_m, b_m, h_m = load_market()
wm, s_w, b_w, h_w = load_sec_wm()
clk, s_c, b_c, h_c = load_clock()

A, pubA, Fl, pubF = {}, {}, {}, {}
Y2, pubY2 = {}, {}
for k, r in fee.items():
    i = qi(*k)
    v = r["fee_based_client_assets_USD_bn"].strip()
    if v: A[i] = float(v); pubA[i] = pdate(r["public_by_fee_based_client_assets_USD_bn"])
    v = r["fee_based_asset_flows_USD_bn"].strip()
    if v: Fl[i] = float(v); pubF[i] = pdate(r["public_by_fee_based_asset_flows_USD_bn"])
    v = r["wm_asset_management_revenue_USD_mn"].strip()
    if v: Y2[i] = float(v) / 1000.0; pubY2[i] = pdate(r["public_by_wm_asset_management_revenue_USD_mn"])

Y0, pubY0, doc0 = {}, {}, {}
for k, r in wm.items():
    i = qi(*k)
    v = r["amount_usd_bn"].strip()
    if v:
        Y0[i] = float(v); pubY0[i] = pdate(r["public_by_bound"]); doc0[i] = r["document_type"]

Rn = {}
for k, r in mkt.items():
    v = r["nasdaq_log_change"].strip()
    if v: Rn[qi(*k)] = float(v)

EVE, EVE_RES = {}, {}
for k, r in clk.items():
    t = qi(*k)
    if r["eve_cutoff_ny"].strip():
        EVE[t] = pdate(r["eve_cutoff_ny"]); EVE_RES[t] = r["ms_results_date"]

# overlap check D02 vs D00 (same SEC line, same scope)
overlap = sorted(set(Y2) & set(Y0))
max_abs_diff = max(abs(Y2[i] - Y0[i]) for i in overlap) if overlap else float("nan")
assert max_abs_diff < 1e-9, "D00/D02 WM values disagree on overlap"

# PRIMARY target: D02 verified values, then D00 non-Q4 gap-fill at its filing date (late bound).
Y, pubY, srcY = {}, {}, {}
for i in Y2:
    Y[i] = Y2[i]; pubY[i] = pubY2[i]; srcY[i] = "D02_verified"
for i in sorted(Y0):
    if i in Y: continue
    if i % 4 == 3: continue                     # D00 derived Q4: no original-filing proof (G9 open, D02 excludes all WM Q4)
    if i == qi(2023, 4): continue               # D02: local value points to FY2024 comparative column
    Y[i] = Y0[i]; pubY[i] = pubY0[i]; srcY[i] = "D00_gapfill_10Q_or_extract"
# SENSITIVITY target: adds D00 derived Q4 values except 2023 Q4 (descriptive only)
Ys, pubYs, srcYs = dict(Y), dict(pubY), dict(srcY)
for i in sorted(Y0):
    if i in Ys or i == qi(2023, 4): continue
    Ys[i] = Y0[i]; pubYs[i] = pubY0[i]; srcYs[i] = "D00_derivedQ4_sensitivity"
for i in Y:
    assert pubY[i] is None or pubY[i] >= qend(i), "public-by before quarter end"

# ---------------- availability helpers (as of cutoff C) ----------------
def av_A(i, C): return i in A and A[i] > 0 and pubA.get(i) is not None and pubA[i] <= C
def av_F(i, C): return i in Fl and pubF.get(i) is not None and pubF[i] <= C
def make_av_Y(Yd, pd_):
    return lambda i, C: (i in Yd) and pd_.get(i) is not None and pd_[i] <= C

def latest(pred, start, lookback=60):
    for i in range(start, start - lookback, -1):
        if i < qi(2008, 1): break
        if pred(i): return i
    return None

def median(v):
    v = sorted(v); n = len(v)
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])

class Feat(dict): pass

def features(anchor, C, target, is_eve, Yd, pd_):
    """Issue features frozen at cutoff C with information quarter `anchor`.
    Returns dict with B, RL, SR, control dY, M (augmented market term), G (augmented flow term)
    plus the maximum public-by date of any input actually used (firewall audit)."""
    assert anchor <= LAST and (target is None or target <= LAST), "firewall: anchor/target outside range"
    avY = make_av_Y(Yd, pd_)
    f = Feat(anchor=anchor, cutoff=C, target=target, B=None, RL=None, SR=None, dY=None, M=None, G=None,
             a=None, s=None, k=None, reasons=[], max_input_pub=None)
    used = []
    a = latest(lambda i: av_A(i, C), anchor)
    f["a"] = a
    s = None
    if a is not None:
        def ok_s(i):
            if not (avY(i, C) and av_A(i - 1, C) and av_A(i, C)): return False
            lo, hi = min(i - 1, a), max(i, a)
            return not any(j in BR for j in range(lo, hi + 1))
        s = latest(ok_s, anchor)
    f["s"] = s
    if a is not None and s is not None:
        k = Yd[s] / (0.5 * (A[s - 1] + A[s]))
        f["k"] = k
        f["B"] = A[a] * k
        used += [pubA[a], pubA[s - 1], pubA[s], pd_[s]]
    if a is None: f["reasons"].append("no_eligible_assets")
    elif s is None: f["reasons"].append("no_eligible_yield_observation")
    u = latest(lambda i: avY(i, C), anchor)
    if u is not None:
        f["RL"] = Yd[u]; used.append(pd_[u]); f["RL_q"] = u
    if target is not None:
        v = latest(lambda i: ((i - target) % 4 == 0) and avY(i, C), anchor)
        if v is not None:
            f["SR"] = Yd[v]; used.append(pd_[v]); f["SR_q"] = v
    w = latest(lambda i: avY(i, C) and avY(i - 1, C) and (i not in BR) and ((i - 1) not in BR), anchor)
    if w is not None:
        f["dY"] = Yd[w] - Yd[w - 1]; used += [pd_[w], pd_[w - 1]]; f["dY_q"] = w
    if f["k"] is not None:
        if is_eve:
            if target in Rn and qend(target) <= C:
                f["M"] = 0.5 * f["k"] * A[a] * math.expm1(Rn[target])
                used.append(qend(target))
        else:
            f["M"] = 0.0          # Q clock: fixed zero market term (no forecast appreciation)
    fw = latest(lambda i: all(av_F(j, C) for j in range(i - 3, i + 1)) and not any(j in BR for j in range(i - 3, i + 1)), anchor)
    if fw is not None and f["k"] is not None:
        med = median([Fl[j] for j in range(fw - 3, fw + 1)])
        f["G"] = 0.5 * f["k"] * med
        used += [pubF[j] for j in range(fw - 3, fw + 1)]; f["G_q"] = fw
    else:
        f["reasons"].append("no_4_consecutive_released_flow_quarters" if fw is None else "no_k")
    used = [d for d in used if d is not None]
    f["max_input_pub"] = max(used) if used else None
    if f["max_input_pub"] is not None:
        assert f["max_input_pub"] <= OUTER_CUT, "firewall: input public date after 2024-06-30"
    return f

def complete_aug(f): return f["B"] is not None and f["dY"] is not None and f["M"] is not None and f["G"] is not None
def complete_nc(f): return f["B"] is not None and f["dY"] is not None

# ---------------- issue grids ----------------
Q_ORIGINS = list(range(qi(2017, 2), qi(2022, 1) + 1))     # 2017Q2..2022Q1
Q_LEADS = list(range(1, 10))
EVE_TARGETS = [t for t in range(qi(2018, 1), LAST + 1) if t in EVE]

# precompute features once per anchor (feature values do not depend on the lead)
FQ = {}
for o in range(qi(2009, 1), qi(2022, 1) + 1):
    FQ[o] = features(o, qend(o), None, False, Y, pubY)
FE = {}
for t in range(qi(2014, 1), LAST + 1):
    if t in EVE:
        FE[t] = features(t - 1, EVE[t], t, True, Y, pubY)

def ridge_fit(y, season, Xc, lam=1.0):
    """Direct ridge on actual minus base. Unpenalised intercept and season dummies.
    Continuous columns are centred/scaled with fit-sample mean and population SD; a zero-variance
    column gets zero slope (flag). Penalty lam * sum(scaled slope^2)."""
    n, k = Xc.shape
    mu = Xc.mean(axis=0); sd = Xc.std(axis=0, ddof=0)
    keep = [j for j in range(k) if sd[j] > 0]
    flags = ["zero_variance:%d" % j for j in range(k) if sd[j] <= 0]
    Xs = (Xc[:, keep] - mu[keep]) / sd[keep] if keep else np.zeros((n, 0))
    Z = np.column_stack([np.ones(n), season, Xs])
    if np.linalg.matrix_rank(Z[:, :4]) < 4:
        return None, "seasonal_controls_not_identified", flags
    P = np.diag([0.0, 0.0, 0.0, 0.0] + [lam] * len(keep))
    M = Z.T @ Z + P
    if np.linalg.matrix_rank(M) < M.shape[0]:
        return None, "rank_deficient", flags
    beta = np.linalg.solve(M, Z.T @ y)
    return dict(beta=beta, mu=mu, sd=sd, keep=keep), "ok", flags

def predict_ridge(model, season_now, x_now):
    xs = (x_now[model["keep"]] - model["mu"][model["keep"]]) / model["sd"][model["keep"]] if model["keep"] else np.zeros(0)
    z = np.concatenate([[1.0], season_now, xs])
    return float(z @ model["beta"])

def season_dummies(i):
    q = i % 4 + 1
    return np.array([1.0 if q == 2 else 0.0, 1.0 if q == 3 else 0.0, 1.0 if q == 4 else 0.0])

def fit_issue(clock, cand_rows, label_of, issue_C, f_issue, target):
    """cand_rows: list of (feature dict, training-row target quarter index) ordered most recent first.
    Returns (aug_pred_resid, nc_pred_resid, status, reason, fitinfo)."""
    eligible = []
    for fr in cand_rows:
        tq = fr["target"]
        if tq not in Y: continue
        if not (pubY.get(tq) is not None and pubY[tq] <= issue_C and tq in Y): continue   # label matured at fit issue date
        if not complete_aug(fr): continue
        eligible.append(fr)
    n_elig = len(eligible)
    rows = eligible[:24]
    if n_elig < 16:
        return None, None, "fallback_B", "fewer_than_16_complete_matured_rows(n=%d)" % n_elig, dict(n_used=len(rows), n_elig=n_elig)
    y = np.array([Y[fr["target"]] - fr["B"] for fr in rows])
    season = np.vstack([season_dummies(fr["target"]) for fr in rows])
    Xa = np.array([[fr["dY"], fr["M"], fr["G"]] for fr in rows])
    Xn = Xa[:, [0]]
    ma, sa, fa = ridge_fit(y, season, Xa)
    if ma is None:
        return None, None, "fallback_B", sa, dict(n_used=len(rows), n_elig=n_elig)
    mn, sn, fn = ridge_fit(y, season, Xn)
    if mn is None:
        return None, None, "fallback_B", sn, dict(n_used=len(rows), n_elig=n_elig)
    sea_now = season_dummies(target)
    xa_now = np.array([f_issue["dY"], f_issue["M"], f_issue["G"]])
    xn_now = xa_now[[0]]
    return predict_ridge(ma, sea_now, xa_now), predict_ridge(mn, sea_now, xn_now), "ok", "", dict(n_used=len(rows), n_elig=n_elig)

# ---------------- predictive issues ----------------
recs = []   # forecasts
fits = []   # fit log
for o in Q_ORIGINS:
    for h in Q_LEADS:
        t = o + h
        f = FQ[o]; f_t = dict(f); f_t["target"] = t
        C = qend(o)
        actual = Y.get(t)
        pool = []
        for op in range(o - 1, o - 60, -1):
            fr = dict(FQ.get(op, {}))
            if not fr or fr.get("B") is None: continue
            fr["target"] = op + h
            pool.append(fr)
        aug_r, nc_r, st, rs, info = (None, None, "no_base", "no_base", {})
        if f["B"] is None:
            st, rs = "no_base", ";".join(f["reasons"]) or "no_B"
        else:
            aug_r, nc_r, st, rs, info = fit_issue("Q", pool, None, C, f, t)
        B = f["B"]
        cand = (B + aug_r) if (B is not None and aug_r is not None) else B
        nc = (B + nc_r) if (B is not None and nc_r is not None) else B
        sr_f = features(o, C, t, False, Y, pubY)
        recs.append(dict(clock="Q", origin=ql(o), issue_time=C.isoformat() + " 23:59:59 America/New_York",
            anchor=ql(f["anchor"]), target=ql(t), h=h, target_idx=t, origin_idx=o,
            actual=actual, base_B=B, no_claim=nc, candidate=cand, RL=f["RL"], SR=sr_f["SR"],
            aug_resid=aug_r, nc_resid=nc_r, claim_block_available=(f["M"] is not None and f["G"] is not None),
            M_term=f["M"], G_term=f["G"], dY_control=f["dY"], fit_status=st, fit_reason=rs,
            n_used=info.get("n_used", 0), n_eligible=info.get("n_elig", 0),
            F_match="NA_F_not_applicable_SEC_subline", max_input_public_by=(f["max_input_pub"].isoformat() if f["max_input_pub"] else ""),
            base_source="B = A_a*k_s (last-asset x last-yield)", target_source=srcY.get(t, "")))

for t in EVE_TARGETS:
    f = FE[t]; C = EVE[t]
    actual = Y.get(t)
    pool = []
    for tp in range(t - 1, t - 60, -1):
        if tp not in FE: continue
        fr = dict(FE[tp]); fr["target"] = tp
        if fr.get("B") is None: continue
        pool.append(fr)
    if f["B"] is None:
        aug_r = nc_r = None; st = "no_base"; rs = ";".join(f["reasons"]) or "no_B"; info = {}
    else:
        aug_r, nc_r, st, rs, info = fit_issue("EVE", pool, None, C, f, t)
    B = f["B"]
    cand = (B + aug_r) if (B is not None and aug_r is not None) else B
    nc = (B + nc_r) if (B is not None and nc_r is not None) else B
    recs.append(dict(clock="EVE", origin=ql(t - 1), issue_time=C.isoformat() + " 23:59:59 America/New_York",
        anchor=ql(f["anchor"]), target=ql(t), h=0, target_idx=t, origin_idx=t - 1,
        actual=actual, base_B=B, no_claim=nc, candidate=cand, RL=f["RL"], SR=f["SR"],
        aug_resid=aug_r, nc_resid=nc_r, claim_block_available=(f["M"] is not None and f["G"] is not None),
        M_term=f["M"], G_term=f["G"], dY_control=f["dY"], fit_status=st, fit_reason=rs,
        n_used=info.get("n_used", 0), n_eligible=info.get("n_elig", 0),
        F_match="NA_F_not_applicable_SEC_subline", max_input_public_by=(f["max_input_pub"].isoformat() if f["max_input_pub"] else ""),
        base_source="B = A_a*k_s (last-asset x last-yield)", target_source=srcY.get(t, "")))

# ---------------- cell status ----------------
_fr = {}
for r in recs:
    key = (r["clock"], r["origin_idx"], r["target_idx"])
    src_f = FE[r["target_idx"]] if r["clock"] == "EVE" else FQ[r["origin_idx"]]
    r["G_reason"] = "" if src_f.get("G") is not None else "claim_block_unavailable:no_4_consecutive_released_flow_quarters"
    if r["G_reason"] and r["fit_reason"]:
        r["fit_reason"] = r["G_reason"] + " | " + r["fit_reason"]
    elif r["G_reason"]:
        r["fit_reason"] = r["G_reason"]
for r in recs:
    needs = {"actual": r["actual"], "candidate": r["candidate"], "no_claim": r["no_claim"], "B": r["base_B"], "RL": r["RL"], "SR": r["SR"]}
    miss = [k for k, v in needs.items() if v is None]
    r["slot_missing"] = ";".join(miss)
    r["scorable_intersection"] = (len(miss) == 0)
    r["claim_revision_operational"] = bool(r["claim_block_available"] and r["fit_status"] == "ok")
    if r["actual"] is None: r["cell_status"] = "actual_missing_(no_primary_WM_actual)"
    elif r["base_B"] is None: r["cell_status"] = "no_base"
    elif r["fit_status"] != "ok": r["cell_status"] = "fallback_to_B"
    else: r["cell_status"] = "fitted"

# structural check: are there four consecutive quarters with fee-based flows?
FLOW_WINDOWS = sum(1 for i in range(qi(2009, 1) + 3, LAST + 1) if all((i - j) in Fl for j in range(4)))
FLOW_Q4_PRESENT = sum(1 for i in Fl if i % 4 == 3)
# ---------------- explanatory dataset (realised values, no clock) ----------------
def explanatory_rows(Yd):
    rows = []
    for t in range(qi(2009, 1) + 2, LAST + 1):
        if t in BR or (t - 1) in BR or (t - 2) in BR: continue
        if not all(x in Yd for x in (t, t - 1, t - 2)): continue
        if not (t - 1 in A and t - 2 in A and t in Fl and t in Rn): continue
        k = Yd[t - 1] / (0.5 * (A[t - 2] + A[t - 1]))
        M = 0.5 * k * A[t - 1] * math.expm1(Rn[t])
        G = 0.5 * k * Fl[t]
        dy = Yd[t] - Yd[t - 1]; dyp = Yd[t - 1] - Yd[t - 2]
        rows.append(dict(t=t, quarter=ql(t), dy=dy, dy_prev=dyp, season=season_dummies(t), M=M, G=G, k=k,
                         era="2009Q1-2016Q4" if t <= qi(2016, 4) else "2017Q1-2024Q2"))
    return rows
EXP = explanatory_rows(Y)
EXP_S = explanatory_rows(Ys)

def rank_info(rows):
    if not rows: return dict(n=0, rank_nc=0, rank_aug=0, k_aug=7)
    X_nc = np.array([np.concatenate([[1.0], r["season"], [r["dy_prev"]]]) for r in rows])
    X_a = np.array([np.concatenate([[1.0], r["season"], [r["dy_prev"]], [r["M"], r["G"]]]) for r in rows])
    return dict(n=len(rows), k_nc=X_nc.shape[1], k_aug=X_a.shape[1],
                rank_nc=int(np.linalg.matrix_rank(X_nc)), rank_aug=int(np.linalg.matrix_rank(X_a)),
                corr_M_G=(float(np.corrcoef([r["M"] for r in rows], [r["G"] for r in rows])[0, 1]) if len(rows) > 2 else None))

exp_info = rank_info(EXP); exps_info = rank_info(EXP_S)
era_n = {e: sum(1 for r in EXP if r["era"] == e) for e in ("2009Q1-2016Q4", "2017Q1-2024Q2")}

# ---------------- scoring ----------------
def mets(err_c, err_b=None, act=None):
    pass

def slot_cells(clock, h):
    if clock == "EVE": return [r for r in recs if r["clock"] == "EVE"]
    return [r for r in recs if r["clock"] == "Q" and r["h"] == h]

def spine_for(clock, h):
    if clock == "EVE": return EVE_TARGETS
    return sorted({o + h for o in Q_ORIGINS})

def slot_metrics(cells, key):
    e = np.array([r[key] - r["actual"] for r in cells])
    a = np.array([r["actual"] for r in cells])
    nz = a != 0
    return dict(n=len(cells), MAE=float(np.mean(np.abs(e))) if len(e) else float("nan"),
                RMSE=float(np.sqrt(np.mean(e ** 2))) if len(e) else float("nan"),
                ME=float(np.mean(e)) if len(e) else float("nan"),
                MAPE=float(np.mean(np.abs(e[nz] / a[nz])) * 100) if nz.sum() else float("nan"),
                n_mape=int(nz.sum()))

def block_bootstrap(spine, idx_map, e_c, e_b, L, rng, ndraw):
    """spine: target indices in order; e_c/e_b: arrays over spine positions (NaN = hole).
    Returns D* and R2* arrays (NaN for undefined draws) for candidate vs benchmark."""
    N = len(spine)
    nblk = math.ceil(N / L)
    starts = rng.integers(0, N, size=(ndraw, nblk))
    pos = (starts[:, :, None] + np.arange(L)[None, None, :]) % N
    pos = pos.reshape(ndraw, -1)[:, :N]
    EC = e_c[pos]; EB = e_b[pos]
    mask = ~np.isnan(EC) & ~np.isnan(EB)
    cnt = mask.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        mae_c = np.where(cnt > 0, np.nansum(np.where(mask, np.abs(EC), 0), axis=1) / cnt, np.nan)
        mae_b = np.where(cnt > 0, np.nansum(np.where(mask, np.abs(EB), 0), axis=1) / cnt, np.nan)
        sse_c = np.nansum(np.where(mask, EC ** 2, 0), axis=1)
        sse_b = np.nansum(np.where(mask, EB ** 2, 0), axis=1)
        D = mae_c - mae_b
        R2 = np.where(sse_b > 0, 1 - sse_c / sse_b, np.nan)
    valid = ~np.isnan(D)
    return D, R2, valid

def point_stats(cells_by_t, spine, cand_key, bench_key):
    ec = []; eb = []
    for t in spine:
        r = cells_by_t.get(t)
        if r is None: ec.append(np.nan); eb.append(np.nan); continue
        ec.append(r[cand_key] - r["actual"]); eb.append(r[bench_key] - r["actual"])
    return np.array(ec), np.array(eb)

SCORES = []; RAW = []; GATES = []
rng = np.random.default_rng(SEED)
slot_defs = [("EVE", 0), ("Q", 1), ("Q", 4)]
slot_names = {("EVE", 0): "utility_EVE", ("Q", 1): "utility_h1", ("Q", 4): "utility_h4"}
for clock, h in slot_defs:
    name = slot_names[(clock, h)]
    cells = slot_cells(clock, h)
    spine = spine_for(clock, h)
    # one exact intersection of required forecasts, actuals and controls
    inter = [r for r in cells if r["scorable_intersection"] and r["claim_revision_operational"] is not None]
    n_sched = len(cells)
    by_t = {r["target_idx"]: r for r in inter}
    years = sorted({ql(t)[:4] for t in by_t})
    n_claim_ok = sum(1 for r in cells if r["claim_revision_operational"])
    n_base = sum(1 for r in cells if r["base_B"] is not None)
    n_act = sum(1 for r in cells if r["actual"] is not None)
    gate1 = dict(slot=name, scheduled_cells=n_sched, actuals_available=n_act, base_available=n_base,
                 claim_revision_operational=n_claim_ok, intersection_cells=len(inter),
                 distinct_targets=len(by_t), target_years=len(years),
                 claim_operational_share=(n_claim_ok / n_sched if n_sched else 0.0),
                 coverage_pass=(len(by_t) >= 16 and len(years) >= 5 and n_claim_ok >= 0.75 * n_sched and len(inter) >= 0.75 * n_sched))
    GATES.append(gate1)
    bench_keys = {"RL": "RL", "SR": "SR", "NC": "no_claim", "B": "base_B"}
    met = {k: slot_metrics(inter, k) for k in ["candidate", "no_claim", "base_B", "RL", "SR"]} if inter else {}
    for k, v in met.items():
        SCORES.append(dict(slot=name, model=k, **v))
    for bk, bcol in bench_keys.items():
        if not inter:
            SCORES.append(dict(slot=name, model="candidate_vs_%s" % bk, n=0, note="no intersection cells"))
            continue
        ec, eb = point_stats(by_t, spine, "candidate", bcol)
        valid_pos = ~np.isnan(ec) & ~np.isnan(eb)
        Dpt = float(np.mean(np.abs(ec[valid_pos])) - np.mean(np.abs(eb[valid_pos])))
        sse_c = float(np.sum(ec[valid_pos] ** 2)); sse_b = float(np.sum(eb[valid_pos] ** 2))
        R2pt = 1 - sse_c / sse_b if sse_b > 0 else float("nan")
        Dst, R2st, vld = block_bootstrap(spine, None, ec, eb, 4, rng, NDRAW)
        nv = int(vld.sum())
        Dc = Dst[vld] - Dpt
        p_raw = (1 + int(np.sum(Dc <= Dpt))) / (1 + nv) if nv else float("nan")
        loyo = {}
        for yr in years:
            keep_mask = np.array([ql(t)[:4] != yr for t in spine])
            ec2 = np.where(keep_mask, ec, np.nan); eb2 = np.where(keep_mask, eb, np.nan)
            vp = ~np.isnan(ec2) & ~np.isnan(eb2)
            loyo[yr] = (np.mean(np.abs(ec2[vp])) - np.mean(np.abs(eb2[vp]))) if vp.sum() else float("nan")
        SCORES.append(dict(slot=name, model="candidate_vs_%s" % bk, n=int(valid_pos.sum()), MAE_diff=Dpt, R2=R2pt,
            boot_draws=NDRAW, boot_valid=nv, boot_valid_share=nv / NDRAW,
            MAE_diff_CI_lo=float(np.nanpercentile(Dst, 2.5)) if nv else float("nan"),
            MAE_diff_CI_hi=float(np.nanpercentile(Dst, 97.5)) if nv else float("nan"),
            R2_CI_lo=float(np.nanpercentile(R2st, 2.5)) if nv else float("nan"),
            R2_CI_hi=float(np.nanpercentile(R2st, 97.5)) if nv else float("nan"),
            loyo_neg_all=all((v < 0) for v in loyo.values()) if loyo else None,
            loyo_detail=";".join("%s:%.4f" % (k, v) for k, v in loyo.items()),
            one_sided_centered_p=p_raw,
            effective_blocks=round(len(spine) / 4.0, 2)))
        RAW.append(dict(slot=name, contrast="candidate_vs_%s" % bk, raw_p=p_raw, D=Dpt, n=int(valid_pos.sum())))

# explanatory and stability rows
def ols_status(rows, label):
    n = len(rows)
    k = 7
    if n < 12 or (n - k) < 6:
        return dict(sample=label, n=n, k_aug=k, df_resid=n - k, status="insufficient_support",
                    reason="n=%d < 12 or residual df=%d < 6 (7 parameters: intercept, 3 season dummies, prior change, 2 claim slopes)" % (n, n - k),
                    raw_p=1.0)
    return dict(sample=label, n=n, k_aug=k, df_resid=n - k, status="not_implemented_at_this_n", reason="", raw_p=1.0)

EXPL_STATUS = ols_status(EXP, "2009Q1-2024Q2 primary")
EXPL_SENS = ols_status(EXP_S, "2009Q1-2024Q2 sensitivity (adds D00 derived Q4)")
STAB = [ols_status([r for r in EXP if r["era"] == e], e) for e in ("2009Q1-2016Q4", "2017Q1-2024Q2")]
STAB_P = 1.0

# ---------------- write outputs ----------------
import csv
def wcsv(path, rows, fields):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows: w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})

fc_fields = ["clock","origin","issue_time","anchor","target","target_idx","h","actual","base_B","no_claim","candidate","RL","SR",
             "F_match","claim_block_available","claim_revision_operational","M_term","G_term","dY_control","aug_resid","nc_resid",
             "fit_status","fit_reason","n_used","n_eligible","cell_status","slot_missing","scorable_intersection","max_input_public_by",
             "base_source","target_source"]
wcsv(os.path.join(OUT, "forecasts.csv"), recs, fc_fields)
fit_rows = [dict(clock=r["clock"], origin=r["origin"], target=r["target"], h=r["h"], issue_time=r["issue_time"],
                 fit_status=r["fit_status"], fit_reason=r["fit_reason"], n_used=r["n_used"], n_eligible=r["n_eligible"],
                 aug_resid=r["aug_resid"], nc_resid=r["nc_resid"]) for r in recs]
wcsv(os.path.join(OUT, "fit.csv"), fit_rows, ["clock","origin","target","h","issue_time","fit_status","fit_reason","n_used","n_eligible","aug_resid","nc_resid"])
wcsv(os.path.join(OUT, "scores.csv"), SCORES, ["slot","model","n","MAE","RMSE","ME","MAPE","n_mape","MAE_diff","R2","boot_draws","boot_valid","boot_valid_share","MAE_diff_CI_lo","MAE_diff_CI_hi","R2_CI_lo","R2_CI_hi","loyo_neg_all","loyo_detail","one_sided_centered_p","effective_blocks","note"])
wcsv(os.path.join(OUT, "gates_local.csv"), GATES, list(GATES[0].keys()))

# grid counts
gc = []
for clock, h in slot_defs:
    cells = slot_cells(clock, h)
    gc.append(dict(slot=slot_names[(clock, h)], scheduled_cells=len(cells),
        actual_missing=sum(1 for r in cells if r["actual"] is None),
        base_missing=sum(1 for r in cells if r["base_B"] is None),
        RL_missing=sum(1 for r in cells if r["RL"] is None),
        SR_missing=sum(1 for r in cells if r["SR"] is None),
        claim_block_unavailable=sum(1 for r in cells if not r["claim_block_available"]),
        fallback_to_B=sum(1 for r in cells if r["fit_status"] != "ok" and r["base_B"] is not None),
        fitted=sum(1 for r in cells if r["fit_status"] == "ok"),
        feature_eligible_intersection=sum(1 for r in cells if r["scorable_intersection"])))
wcsv(os.path.join(OUT, "grid_counts.csv"), gc, list(gc[0].keys()))
wcsv(os.path.join(OUT, "fallback_cells.csv"), [r for r in recs if r["fit_status"] != "ok"], fc_fields)

# explanatory outputs
exp_rows = [dict(quarter=r["quarter"], dy=r["dy"], dy_prev=r["dy_prev"], M=r["M"], G=r["G"], k=r["k"], era=r["era"]) for r in EXP]
wcsv(os.path.join(OUT, "explanatory_rows.csv"), exp_rows, ["quarter","dy","dy_prev","k","M","G","era"])
wcsv(os.path.join(OUT, "explanatory.csv"), [EXPL_STATUS, EXPL_SENS] + STAB, ["sample","n","k_aug","df_resid","status","reason","raw_p"])
RAWREG = [
 dict(family="H-FEE", item="explanatory_claim", raw_p=EXPL_STATUS["raw_p"], applicable=True,
      note="insufficient_support: primary n=%d, claim rank %d of %d parameters; sensitivity n=%d (rank %d); Wald not computed (rows < 12 and df < 6)" % (exp_info["n"], exp_info["rank_aug"], exp_info["k_aug"], exps_info["n"], exps_info["rank_aug"])),
 dict(family="H-FEE", item="explanatory_stability", raw_p=STAB_P, applicable=True,
      note="insufficient_support: era rows 2009Q1-2016Q4=%d, 2017Q1-2024Q2=%d (need >=12 and df>=6 each)" % (era_n["2009Q1-2016Q4"], era_n["2017Q1-2024Q2"])),
]
for nm, clk_, h_ in [("utility_EVE", "EVE", 0), ("utility_h1", "Q", 1), ("utility_h4", "Q", 4)]:
    g = [x for x in GATES if x["slot"] == nm][0]
    mx = [x for x in RAW if x["slot"] == nm]
    numeric = max([x["raw_p"] for x in mx]) if mx else float("nan")
    RAWREG.append(dict(family="H-FEE", item=nm, raw_p="NA", applicable=True,
        note="DESIGN FLAW (degenerate by construction): augmented flow block unavailable at every issue (%d/%d cells) because D02 has no four consecutive released flow quarters (0 windows 2009Q1-2024Q2; Q4 flows absent every year); candidate = no-claim = B on all cells. Numeric max over zero-differential contrasts = %.3f, not a test. Descriptive B-vs-benchmark p in scores.csv." % (g["scheduled_cells"] - g["claim_revision_operational"], g["scheduled_cells"], numeric)))
RAWREG.append(dict(family="H-FEE", item="utility_path", raw_p=1.0, applicable=False,
    note="inapplicable: path requires a validated regulatory bridge; D00 verdict unbridged (subline-only)"))
wcsv(os.path.join(OUT, "raw_p.csv"), RAWREG, ["family","item","raw_p","applicable","note"])

summary = dict(
    explanatory_primary=EXPL_STATUS, explanatory_sensitivity=EXPL_SENS, stability=STAB, rank_primary=exp_info, rank_sensitivity=exps_info,
    era_n=era_n, n_recs=len(recs), n_Q=sum(1 for r in recs if r["clock"]=="Q"), n_EVE=sum(1 for r in recs if r["clock"]=="EVE"),
    n_scorable_EVE=sum(1 for r in recs if r["clock"]=="EVE" and r["scorable_intersection"]),
    n_scorable_Q=sum(1 for r in recs if r["clock"]=="Q" and r["scorable_intersection"]),
    n_fitted=sum(1 for r in recs if r["fit_status"]=="ok"), fit_reasons={},
    gates=GATES, d02_d00_overlap=len(overlap), d02_d00_max_abs_diff=max_abs_diff,
    primary_targets=len(Y), primary_sources={s: sum(1 for v in srcY.values() if v==s) for s in set(srcY.values())},
    sensitivity_targets=len(Ys), firewall_max_target=ql(max(r["target_idx"] for r in recs)),
    flow_four_consecutive_windows_2009_2024Q2=FLOW_WINDOWS, flow_Q4_values_present=FLOW_Q4_PRESENT,
    flow_quarters_present=len(Fl), WM_Q4_primary_targets=sum(1 for i in Y if i % 4 == 3),
)
for r in recs:
    summary["fit_reasons"][r["fit_reason"]] = summary["fit_reasons"].get(r["fit_reason"], 0) + 1
with open(os.path.join(OUT, "run_summary.json"), "w") as f:
    json.dump(summary, f, indent=2, default=str)
print(json.dumps(summary, indent=1, default=str)[:4000])
