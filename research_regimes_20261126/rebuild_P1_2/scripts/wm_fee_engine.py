#!/usr/bin/env python3
"""P1.2 Wealth Management fee engine: frozen scoring script (Python stdlib only).

Implements rebuild_P1_2/PREREGISTRATION.md. Usage:

  python3 -I wm_fee_engine.py --mode training --series primary
  python3 -I wm_fee_engine.py --mode training --series S1
  python3 -I wm_fee_engine.py --mode informational      # only after the training decision is hashed

Training mode stops reading each fee CSV at the first row flagged after_2024Q2 = TRUE
and scores only targets through 2024 Q2. Informational mode scores targets 2024 Q3 - 2026 Q3
from origins at or after 2024 Q2, and writes into informational/ with a zero-weight label.
"""
import argparse
import csv
import datetime
import json
import math
import os
import random
import statistics

MODEL_VERSION = "wm_fee_engine_v1.0"
SEED = 20261127
N_BOOT = 10000
THRESH = 0.95

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_ROOT = os.path.dirname(HERE)          # rebuild_P1_2
REG = os.path.dirname(OUT_ROOT)            # research_regimes_20261126
REPO = os.path.dirname(REG)                # Morgan-Stanley-Macroeconomics-Project
FEE_ASSETS = os.path.join(REG, "fee_assets_data", "fee_based_assets_quarterly.csv")
FEE_BRIDGE = os.path.join(REG, "fee_bridge_data", "fee_bridge_inputs_quarterly.csv")
NASDAQ = os.path.join(REPO, "research_diagnosis_20261126", "data_public", "NASDAQCOM.csv")


def qidx(label):
    y, qn = label.strip().split()
    return int(y) * 4 + int(qn[1]) - 1


def qlabel(i):
    return "%d Q%d" % (i // 4, i % 4 + 1)


TRANS = {qidx("2020 Q4"), qidx("2021 Q1")}     # E*TRADE straddle and conservative EV carry-over
PRE_CLOSE_LAST = qidx("2020 Q3")
TRAIN_CUT = qidx("2024 Q2")
INFO_START = qidx("2024 Q3")
INFO_END = qidx("2026 Q3")
PATH_ORIGIN_MIN = qidx("2017 Q2")
PATH_ORIGIN_MAX = qidx("2022 Q1")


def fnum(x):
    if x is None:
        return None
    s = str(x).strip().replace(",", "")
    if s in ("", ".", "NA", "n/a"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def read_rows(path, mode):
    """Read a fee CSV. Training stops at the first after_2024Q2 = TRUE row without parsing it."""
    rows = []
    n_flagged = 0
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            flag = row["after_2024Q2"].strip().upper()
            if flag == "TRUE":
                n_flagged += 1
                if mode == "training":
                    break
            rows.append(row)
    return rows, n_flagged


def read_market(cap_date):
    last = {}
    with open(NASDAQ, newline="") as f:
        rd = csv.reader(f)
        next(rd)
        for d, v in rd:
            if d > cap_date:
                continue
            val = fnum(v)
            if val is None:
                continue
            y, m = int(d[:4]), int(d[5:7])
            q = y * 4 + (m - 1) // 3
            last[q] = (d, val)          # daily ascending: keeps last trading close in the quarter
    ret = {}
    for q in last:
        if q - 1 in last:
            ret[q] = last[q][1] / last[q - 1][1] - 1.0
    return ret, last


def build(mode, series):
    fa, n_fa_flag = read_rows(FEE_ASSETS, mode)
    fb, n_fb_flag = read_rows(FEE_BRIDGE, mode)
    S = {}
    for row in fa:
        i = qidx(row["quarter"])
        S[i] = dict(
            label=row["quarter"], report_date=row["report_date"], filing_date=row["filing_date"],
            accession=row["accession"], A=fnum(row["fee_based_client_assets_USD_bn"]),
            F=fnum(row["fee_based_asset_flows_USD_bn"]), rate=fnum(row["advisory_fee_rate_bps"]),
            R_fa=fnum(row["wm_asset_management_revenue_USD_mn"]),
            R_fa_ref=row["wm_asset_management_revenue_USD_mn_table_reference"],
            R_fb=None, R_fb_ref="")
    overlap = mismatch = 0
    fb_only = []
    for row in fb:
        i = qidx(row["quarter"])
        v = fnum(row["wm_asset_management_revenue_value"])
        if i in S:
            S[i]["R_fb"] = v
            S[i]["R_fb_ref"] = row["wm_asset_management_revenue_table_reference"]
            if S[i]["R_fa"] is not None and v is not None:
                overlap += 1
                if abs(S[i]["R_fa"] - v) > 0.5:
                    mismatch += 1
            if S[i]["R_fa"] is None and v is not None:
                fb_only.append(S[i]["label"])
        else:
            S[i] = dict(label=row["quarter"], report_date=row["report_date"],
                        filing_date=row["filing_date"], accession="", A=None, F=None, rate=None,
                        R_fa=None, R_fa_ref="", R_fb=v, R_fb_ref=row["wm_asset_management_revenue_table_reference"])
    if mismatch:
        raise SystemExit("fee-asset / fee-bridge WM revenue mismatch on %d overlapping rows" % mismatch)
    for i, d in S.items():
        if series == "primary":
            d["R"] = d["R_fa"] if d["R_fa"] is not None else d["R_fb"]
            d["R_src"] = ("fee_assets" if d["R_fa"] is not None else
                          ("fee_bridge_fill" if d["R_fb"] is not None else "missing"))
        else:  # S1: fee-asset values only
            d["R"] = d["R_fa"]
            d["R_src"] = "fee_assets" if d["R_fa"] is not None else "missing"
    qa = dict(fee_assets_rows=len(fa), fee_assets_flagged_seen=n_fa_flag,
              fee_bridge_rows=len(fb), fee_bridge_flagged_seen=n_fb_flag,
              overlap_rows=overlap, overlap_mismatch=mismatch,
              fee_bridge_fill_labels=fb_only, last_label_read=fa[-1]["quarter"] if fa else None)
    return S, qa


def summary_stats(rows, key, base="RL"):
    """MAE/MAPE/bias/RMSE in USD bn and R2 vs base, on rows where key and base are both available."""
    cells = [r for r in rows if r.get(key) is not None and r["R"] is not None and r.get(base) is not None]
    if not cells:
        return dict(n=0, quarters=0, years=0, MAE=None, MAPE=None, bias=None, RMSE=None, R2_vs_RL=None)
    e = [(r[key] - r["R"]) / 1000.0 for r in cells]
    eb = [(r[base] - r["R"]) / 1000.0 for r in cells]
    mae = sum(abs(x) for x in e) / len(e)
    mape = sum(abs(r[key] - r["R"]) / abs(r["R"]) for r in cells) / len(cells)
    bias = sum(e) / len(e)
    rmse = math.sqrt(sum(x * x for x in e) / len(e))
    sse_m = sum(x * x for x in e)
    sse_b = sum(x * x for x in eb)
    r2 = 1 - sse_m / sse_b if sse_b > 0 else None
    return dict(n=len(cells), quarters=len(set(r["t"] for r in cells)),
                years=len(set(r["year"] for r in cells)), MAE=mae, MAPE=mape, bias=bias,
                RMSE=rmse, R2_vs_RL=r2)


def paired_boot(rows, key, comp):
    """Paired target-block bootstrap of MAE(key) - MAE(comp) on identical cells; blocks = target years."""
    cells = [r for r in rows if r.get(key) is not None and r.get(comp) is not None and r["R"] is not None]
    if not cells:
        return None
    years = sorted(set(r["year"] for r in cells))
    agg = {}
    for y in years:
        cs = [r for r in cells if r["year"] == y]
        agg[y] = (sum(abs(r[key] - r["R"]) for r in cs) / 1000.0,
                  sum(abs(r[comp] - r["R"]) for r in cs) / 1000.0, len(cs))
    rng = random.Random(SEED)
    diffs = []
    for _ in range(N_BOOT):
        draw = [rng.choice(years) for _ in years]
        sa = sum(agg[y][0] for y in draw)
        sc = sum(agg[y][1] for y in draw)
        n = sum(agg[y][2] for y in draw)
        diffs.append((sa - sc) / n)
    diffs.sort()
    lo = diffs[int(0.025 * (N_BOOT - 1))]
    hi = diffs[int(0.975 * (N_BOOT - 1))]
    point = (sum(agg[y][0] for y in years) - sum(agg[y][1] for y in years)) / sum(agg[y][2] for y in years)
    return dict(point_diff_MAE_bn=point, ci95_lo=lo, ci95_hi=hi, blocks=len(years), n=len(cells))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["training", "informational"], required=True)
    ap.add_argument("--series", choices=["primary", "S1"], default="primary")
    args = ap.parse_args()
    mode, series = args.mode, args.series
    if mode == "informational" and series != "primary":
        raise SystemExit("informational run is the primary series only")

    S, qa = build(mode, series)
    # Firewall assertions
    if mode == "training":
        # The reader stops at the first after_2024Q2 = TRUE row, which is not parsed.
        assert qa["last_label_read"] == "2024 Q2", qa["last_label_read"]
        assert len(S) == 62, len(S)           # 2009 Q1 - 2024 Q2
        RET, _ = read_market("2024-06-30")
    else:
        assert qa["fee_assets_flagged_seen"] == 9 and qa["last_label_read"] == "2026 Q3", qa
        RET, _ = read_market("2026-12-31")

    min_q = min(S)

    def A(i): return S.get(i, {}).get("A")
    def F(i): return S.get(i, {}).get("F")
    def R(i): return S.get(i, {}).get("R")
    def rate(i): return S.get(i, {}).get("rate")
    def ret(i): return RET.get(i)

    def matched(s):
        return (s not in TRANS and R(s) is not None and A(s - 1) is not None and A(s) is not None
                and A(s - 1) + A(s) > 0)

    def Qeff(s):  # annualised effective yield on midpoint balance, R in USD mn, A in USD bn
        return 4.0 * R(s) / (1000.0 * (A(s - 1) + A(s)) / 2.0)

    def fbar(o):
        vals, s = [], o
        while s >= min_q and len(vals) < 12:
            if s not in TRANS and F(s) is not None:
                vals.append(F(s))
            s -= 1
        return statistics.median(vals) if len(vals) == 12 else None

    def ybar(o):
        vals, s = [], o
        while s >= min_q + 1 and len(vals) < 8:
            if matched(s):
                vals.append(Qeff(s))
            s -= 1
        return statistics.median(vals) if len(vals) == 8 else None

    def qlast(o):
        s = o
        while s >= min_q + 1:
            if matched(s):
                return Qeff(s), s
            s -= 1
        return None, None

    def bcoef(o):
        xs, ys = [], []
        for s in range(min_q + 1, o + 1):
            if s in TRANS or A(s - 1) is None or A(s) is None or F(s) is None or ret(s - 1) is None:
                continue
            if A(s - 1) <= 0:
                continue
            xs.append(ret(s - 1))
            ys.append((A(s) - A(s - 1) - F(s)) / A(s - 1))
        if len(xs) < 12:
            return 0.0, len(xs), "b_fallback_lt12_pairs"
        sxx = sum(x * x for x in xs)
        if sxx == 0:
            return 0.0, len(xs), "b_fallback_zero_variance"
        return sum(x * y for x, y in zip(xs, ys)) / sxx, len(xs), None

    def rate_at(o):
        s = o
        while s >= min_q:
            if rate(s) is not None:
                return rate(s), o - s
            s -= 1
        return None, None

    def last_same(o, t):
        """Latest s <= o with the same calendar quarter as t and R available; optional skip-prior."""
        s = o
        while s >= min_q:
            if (t - s) % 4 == 0 and R(s) is not None:
                return s
            s -= 1
        return None

    def prev_same(s0):
        s = s0 - 4
        while s >= min_q:
            if R(s) is not None:
                return s
            s -= 4
        return None

    # Majority sign of quarter-on-quarter WM revenue changes observed up to origin o (ties -> down)
    chg_sign = {}
    for s in range(min_q + 1, max(S) + 1):
        if R(s) is not None and R(s - 1) is not None:
            d = R(s) - R(s - 1)
            if d != 0:
                chg_sign[s] = 1 if d > 0 else -1

    def majority_up_to(o):
        ups = sum(1 for s, v in chg_sign.items() if s <= o and v > 0)
        downs = sum(1 for s, v in chg_sign.items() if s <= o and v < 0)
        return "up" if ups > downs else "down"

    def sgn(x):
        if x is None:
            return None
        return 1 if x > 0 else (-1 if x < 0 else 0)

    if mode == "training":
        o_lo, o_hi, t_lo, t_hi = qidx("2014 Q2"), TRAIN_CUT - 1, qidx("2014 Q3"), TRAIN_CUT
    else:
        o_lo, o_hi, t_lo, t_hi = qidx("2024 Q2"), INFO_END - 1, INFO_START, INFO_END

    rows = []
    fallback_rows = []
    for o in range(o_lo, o_hi + 1):
        if o not in S:
            continue
        A_o = A(o)
        fb_ = fbar(o)
        yb = ybar(o)
        ql, sq = qlast(o)
        bb, npairs, bflag = bcoef(o)
        rt, rage = rate_at(o)
        r_o = ret(o)
        # Candidate A path (zero future equity)
        RA = [None] * 10
        Ahat_A = [None] * 10
        if A_o is not None and fb_ is not None and yb is not None:
            Ahat_A[0] = A_o
            for k in range(1, 10):
                Ahat_A[k] = Ahat_A[k - 1] + fb_
                RA[k] = 1000.0 * yb * (Ahat_A[k - 1] + Ahat_A[k]) / 2.0 / 4.0
        # Candidate B path (lagged equity adjustment on lead 1 only)
        RB = [None] * 10
        if A_o is not None and fb_ is not None and yb is not None:
            adj = r_o if r_o is not None else 0.0
            Ahat_B = [A_o, A_o * (1 + bb * adj) + fb_]
            for k in range(2, 10):
                Ahat_B.append(Ahat_B[k - 1] + fb_)
            for k in range(1, 10):
                RB[k] = 1000.0 * yb * (Ahat_B[k - 1] + Ahat_B[k]) / 2.0 / 4.0
        # Candidate C path (advisory rate on the A asset path)
        RC = [None] * 10
        c_elig = rt is not None and rage is not None and rage <= 1 and Ahat_A[0] is not None
        if c_elig:
            for k in range(1, 10):
                RC[k] = (rt / 10000.0) * (Ahat_A[k - 1] + Ahat_A[k]) / 2.0 * 1000.0 / 4.0
        ctrl = 1000.0 * A_o * ql / 4.0 if (A_o is not None and ql is not None) else None
        o_fallback = []
        if A_o is None:
            o_fallback.append("no_origin_balance")
        if fb_ is None:
            o_fallback.append("flow_window_lt12")
        if yb is None:
            o_fallback.append("yield_window_lt8")
        if bflag:
            o_fallback.append(bflag)
        if rt is None or (rage is not None and rage > 1):
            o_fallback.append("rate_missing_or_stale")
        if o == qidx("2020 Q4"):
            o_fallback.append("post_etrade_origin_level")
        for h in range(1, 10):
            t = o + h
            if t < t_lo or t > t_hi:
                continue
            R_t = R(t)
            rl_same = R(o)
            rl_roll = R(t - 1)
            s_sn = last_same(o, t)
            sn = R(s_sn) if s_sn is not None else None
            s_sn2 = prev_same(s_sn) if s_sn is not None else None
            sn_chg = (R(s_sn) - R(s_sn2)) if (s_sn is not None and s_sn2 is not None) else None
            act_chg = (R_t - rl_same) if (R_t is not None and rl_same is not None) else None
            fc_chg = (RA[h] - rl_same) if (RA[h] is not None and rl_same is not None) else None
            t_fall = []
            if R_t is None:
                t_fall.append("target_missing")
            if rl_same is None:
                t_fall.append("RL_same_missing")
            if sn is None:
                t_fall.append("seasonal_missing")
            if ctrl is None:
                t_fall.append("control_missing")
            if RA[h] is None:
                t_fall.append("A_missing")
            if t in TRANS:
                t_fall.append("target_in_transition")
            era = "pre_close" if t <= PRE_CLOSE_LAST else "post_close"
            core = (R_t is not None and rl_same is not None and sn is not None and ctrl is not None
                    and RA[h] is not None)
            lag_days = (datetime.date.fromisoformat(S[o]["filing_date"])
                        - datetime.date.fromisoformat(S[o]["report_date"])).days
            rows.append(dict(
                mode=mode, series=series, model_version=MODEL_VERSION,
                origin=qlabel(o), origin_issue_date=S[o]["filing_date"],
                origin_quarter_end=S[o]["report_date"], origin_accession=S[o]["accession"],
                issue_days_after_origin_end=lag_days,
                target=qlabel(t), lead=h, cutoff="filing_cutoff_next_quarter" if h == 1 else "fixed_path",
                R_actual_mn=R_t, R=R_t, R_source=(S[t]["R_src"] if t in S else "missing"),
                A_origin_bn=A_o, A_target_bn=A(t), Fbar_bn=fb_, Ybar_ann=yb,
                Qlast_ann=ql, Qlast_origin=qlabel(sq) if sq is not None else None,
                b_origin=bb, b_pairs=npairs, r_origin=r_o, rate_bps=rt,
                rate_age_quarters=rage,
                pred_A=RA[h], pred_B=RB[h], pred_C=RC[h], pred_RL_same=rl_same, pred_RL_roll=rl_roll,
                pred_SN=sn, sn_source=(qlabel(s_sn) if s_sn is not None else None),
                pred_CTRL=ctrl, Ahat_A_target=Ahat_A[h] if Ahat_A[h] is not None else None,
                Yield_actual_target=(Qeff(t) if (t not in TRANS and matched(t)) else None),
                sn_prev_source=(qlabel(s_sn2) if s_sn2 is not None else None),
                dir_actual=sgn(act_chg), dir_A=sgn(fc_chg), dir_SN=sgn(sn_chg),
                dir_majority=majority_up_to(o), era=era,
                in_H1=int(h == 1 and core), in_ALL=int(core),
                fallback_A=";".join(o_fallback + t_fall),
                year=t // 4, t=t,
            ))
    # Path membership (complete leads 1-9 inside ALL) for origins in the preregistered path window
    by_origin = {}
    for r in rows:
        by_origin.setdefault(r["origin"], []).append(r)
    for r in rows:
        oi = qidx(r["origin"])
        group = by_origin[r["origin"]]
        full = len([g for g in group if g["in_ALL"]]) == 9
        r["in_PATH"] = int(PATH_ORIGIN_MIN <= oi <= PATH_ORIGIN_MAX and full)
    # Fallback counts
    fb_counts = {}
    for r in rows:
        if r["lead"] != 1:
            continue
        for reason in (r["fallback_A"].split(";") if r["fallback_A"] else ["none"]):
            fb_counts[reason] = fb_counts.get(reason, 0) + 1
    tag = "%s_%s" % (mode, series)
    outdir = os.path.join(OUT_ROOT, "informational" if mode == "informational" else "outputs")
    os.makedirs(outdir, exist_ok=True)
    cols = list(rows[0].keys()) if rows else []
    with open(os.path.join(outdir, "predictions_%s.csv" % tag), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if v is None else (round(v, 6) if isinstance(v, float) else v)) for k, v in r.items()})
    with open(os.path.join(outdir, "fallback_%s.csv" % tag), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["reason_at_h1_row", "count"])
        for k in sorted(fb_counts):
            w.writerow([k, fb_counts[k]])
    with open(os.path.join(outdir, "qa_%s.json" % tag), "w") as f:
        json.dump(dict(qa, n_rows=len(rows), rows_in_H1=sum(r["in_H1"] for r in rows),
                       rows_in_ALL=sum(r["in_ALL"] for r in rows),
                       rows_in_PATH=sum(r["in_PATH"] for r in rows),
                       market_quarters=len(RET), script=os.path.basename(__file__)), f, indent=2)

    # Scorecard: each model on its own available cells inside the sample, plus paired comparisons
    def sample(name):
        if name == "H1":
            return [r for r in rows if r["in_H1"]]
        if name == "ALL":
            return [r for r in rows if r["in_ALL"]]
        if name == "PATH":
            return [r for r in rows if r["in_PATH"]]
        raise KeyError(name)

    models = ["A", "B", "C", "RL_same", "SN", "CTRL"]
    keymap = {"A": "pred_A", "B": "pred_B", "C": "pred_C", "RL_same": "pred_RL_same",
              "SN": "pred_SN", "CTRL": "pred_CTRL", "RL_roll": "pred_RL_roll"}
    score_rows = []
    for sname in ["H1", "ALL", "PATH"]:
        smp = sample(sname)
        for m in models + ["RL_roll"]:
            k = keymap[m]
            for lead_sel in ([1, 4, 9, "all"] if sname != "H1" else [1]):
                sub = [r for r in smp if (lead_sel == "all" or r["lead"] == lead_sel)]
                s = summary_stats(sub, k, base="pred_RL_same")
                row = dict(sample=sname, model=m, lead=lead_sel, era="all", **s)
                score_rows.append(row)
                for era in ["pre_close", "post_close"]:
                    se = summary_stats([r for r in sub if r["era"] == era], k, base="pred_RL_same")
                    score_rows.append(dict(sample=sname, model=m, lead=lead_sel, era=era, **se))
    # Paired comparisons on the H1 complete-case set
    h1 = sample("H1")
    pairs = {}
    for comp in ["pred_RL_same", "pred_SN", "pred_CTRL", "pred_B", "pred_C"]:
        pairs["A_vs_%s" % comp] = paired_boot(h1, "pred_A", comp)
    # Omit-one-target-year robustness for the preregistered screen
    years = sorted(set(r["year"] for r in h1))
    omit = []
    for y in years:
        sub = [r for r in h1 if r["year"] != y]
        mA = summary_stats(sub, "pred_A", base="pred_RL_same")
        mRL = summary_stats(sub, "pred_RL_same", base="pred_RL_same")
        mSN = summary_stats(sub, "pred_SN", base="pred_RL_same")
        mC = summary_stats(sub, "pred_CTRL", base="pred_RL_same")
        ok = (mA["MAE"] is not None and mA["MAE"] <= THRESH * min(mRL["MAE"], mSN["MAE"])
              and mA["MAE"] <= THRESH * mC["MAE"] and (mA["R2_vs_RL"] or -1) > 0)
        omit.append(dict(omitted_year=y, n=mA["n"], A_MAE=mA["MAE"], min_naive_MAE=min(mRL["MAE"], mSN["MAE"]),
                         CTRL_MAE=mC["MAE"], R2_vs_RL=mA["R2_vs_RL"], rule_holds=ok))
    # Component checks on H1 cells
    asset_err = [abs(r["Ahat_A_target"] - r["A_target_bn"]) for r in h1 if r["A_target_bn"] is not None]
    asset_pe = [abs(r["Ahat_A_target"] - r["A_target_bn"]) / abs(r["A_target_bn"]) for r in h1
                if r["A_target_bn"] is not None]
    yld = [abs(r["Ybar_ann"] - r["Yield_actual_target"]) / abs(r["Yield_actual_target"]) for r in h1
           if r["Yield_actual_target"] is not None and r["Ybar_ann"] is not None]
    yld_ctrl = [abs(r["Qlast_ann"] - r["Yield_actual_target"]) / abs(r["Yield_actual_target"]) for r in h1
                if r["Yield_actual_target"] is not None and r["Qlast_ann"] is not None]
    comp = dict(
        assets_MAE_bn_H1=(sum(asset_err) / len(asset_err)) if asset_err else None,
        assets_MAPE_H1=(sum(asset_pe) / len(asset_pe)) if asset_pe else None,
        yield_MAPE_median_H1=(sum(yld) / len(yld)) if yld else None,
        yield_MAPE_lastmatched_H1=(sum(yld_ctrl) / len(yld_ctrl)) if yld_ctrl else None,
        n_yield=len(yld))

    # Verdict under the frozen rule (primary series only)
    stronger_naive = None
    cell_targets = set(r["t"] for r in h1)
    h1_sum = {m: summary_stats(h1, keymap[m], base="pred_RL_same") for m in ["A", "RL_same", "SN", "CTRL"]}
    naive_min = min(h1_sum["RL_same"]["MAE"], h1_sum["SN"]["MAE"])
    cond_thr = (h1_sum["A"]["MAE"] <= THRESH * naive_min) and (h1_sum["A"]["MAE"] <= THRESH * h1_sum["CTRL"]["MAE"])
    cond_r2 = h1_sum["A"]["R2_vs_RL"] is not None and h1_sum["A"]["R2_vs_RL"] > 0
    cond_robust = all(o["rule_holds"] for o in omit) if omit else False
    suff = (len(cell_targets) >= 12 and len(years) >= 4)
    if not suff:
        outcome = "INCONCLUSIVE"
    elif cond_thr and cond_r2 and cond_robust:
        outcome = "PASS_SCREEN_NOT_ADOPTED"
    else:
        outcome = "FAIL_RETAIN_BENCHMARK"
    verdict = dict(
        model_version=MODEL_VERSION, mode=mode, series=series, outcome=outcome,
        sample_sufficiency=dict(distinct_target_quarters=len(cell_targets), distinct_target_years=len(years),
                                required=">=12 quarters and >=4 years", met=suff),
        threshold_MAE_ratio_vs_min_naive=(h1_sum["A"]["MAE"] / naive_min) if naive_min else None,
        threshold_MAE_ratio_vs_CTRL=(h1_sum["A"]["MAE"] / h1_sum["CTRL"]["MAE"]) if h1_sum["CTRL"]["MAE"] else None,
        cond_threshold_5pct=cond_thr, R2_vs_RL_H1=h1_sum["A"]["R2_vs_RL"], cond_R2_positive=cond_r2,
        cond_robust_omit_year=cond_robust, omit_year=omit, paired_intervals_H1=pairs,
        h1_summaries={k: v for k, v in h1_sum.items()}, component=comp,
        fallback_h1_counts=fb_counts, qa=qa, seed=SEED, n_boot=N_BOOT)
    with open(os.path.join(outdir, "verdict_%s.json" % tag), "w") as f:
        json.dump(verdict, f, indent=2, default=str)
    cols2 = ["sample", "model", "lead", "era", "n", "quarters", "years", "MAE", "MAPE", "bias", "RMSE", "R2_vs_RL"]
    with open(os.path.join(outdir, "scorecard_%s.csv" % tag), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols2)
        w.writeheader()
        for r in score_rows:
            w.writerow({k: ("" if r.get(k) is None else (round(r[k], 6) if isinstance(r.get(k), float) else r.get(k)))
                        for k in cols2})
    print("mode=%s series=%s rows=%d H1=%d ALL=%d PATH=%d outcome=%s" % (
        mode, series, len(rows), len(h1), len(sample("ALL")), len(sample("PATH")), outcome))


if __name__ == "__main__":
    main()
