# Descriptive only. Episode windows and quarterly co-movement correlations on the 62-quarter training panel.
# Usage: python3 -I episodes_and_comovement.py <panel_csv> <out_dir>
import csv, math, sys, os
from collections import OrderedDict
PANEL, OUT = sys.argv[1], sys.argv[2]
P = list(csv.DictReader(open(PANEL)))
Q = [r["quarter"] for r in P]
idx = {q: i for i, q in enumerate(Q)}
def f(x):
    try: return float(x)
    except: return float("nan")
col = {k: [f(r[k]) for r in P] for k in P[0].keys() if k not in ("date", "quarter")}
TA = col["total_assets"]
# quarterly NIM proxy: annualised NII over quarter-end assets
col["NII_ann_pct_assets"] = [400 * n / t for n, t in zip(col["NII"], TA)]
col["NIR_pct_assets_ann"] = [400 * n / t for n, t in zip(col["NIR"], TA)]

# ---------- episodes ----------
EPISODES = OrderedDict([
    ("2013 taper tantrum", ("2013Q1", "2013Q4")),
    ("2015-18 hiking cycle", ("2015Q4", "2018Q4")),
    ("2019 cuts", ("2019Q2", "2020Q1")),
    ("2020 Covid shock", ("2020Q1", "2020Q2")),
    ("2020-21 E*TRADE / Eaton Vance integration", ("2020Q3", "2021Q2")),
    ("2022-23 hiking cycle", ("2021Q4", "2023Q3")),
    ("2023Q4-2024Q2 plateau (training end)", ("2023Q4", "2024Q2")),
])
ep_vars = ["II", "IE", "NII", "NII_ann_pct_assets", "NIR", "NIR_trading", "NIR_investment_banking",
           "NIR_brokerage", "NIR_other_ex_fid", "NIE", "PPNR", "rate_3m_pct", "rate_10y_pct",
           "slope_10y_3m_pp", "dep_to_assets_pct", "vix_qavg", "log_nasdaq", "baa_10y_spread_pp",
           "eq_issuance_flow_usd_bn", "total_assets"]
summ = []
for name, (a, b) in EPISODES.items():
    i0, i1 = idx[a], idx[b]
    base = i0 - 1
    win = list(range(i0, i1 + 1))
    for v in ep_vars:
        bv = col[v][base]
        wv = [col[v][i] for i in win]
        mean_w = sum(wv) / len(wv)
        summ.append({"episode": name, "window": f"{a}-{b}", "baseline_quarter": Q[base], "variable": v,
                     "baseline_value": round(bv, 4), "window_mean": round(mean_w, 4),
                     "window_mean_minus_baseline": round(mean_w - bv, 4),
                     "window_quarter_values": ";".join(f"{Q[i]}={col[v][i]:.3f}" for i in win)})
with open(os.path.join(OUT, "episode_summary.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(summ[0].keys())); w.writeheader(); w.writerows(summ)

# ---------- co-movement ----------
def pearson(x, y):
    n = len(x)
    if n < 5: return float("nan")
    mx, my = sum(x)/n, sum(y)/n
    sxy = sum((a-mx)*(b-my) for a, b in zip(x, y))
    sxx = sum((a-mx)**2 for a in x); syy = sum((b-my)**2 for b in y)
    return sxy / math.sqrt(sxx*syy) if sxx > 0 and syy > 0 else float("nan")
def ranks(x):
    order = sorted(range(len(x)), key=lambda i: x[i]); r = [0.0]*len(x); i = 0
    while i < len(x):
        j = i
        while j+1 < len(x) and x[order[j+1]] == x[order[i]]: j += 1
        for k in range(i, j+1): r[order[k]] = (i+j)/2 + 1
        i = j+1
    return r
def spearman(x, y): return pearson(ranks(x), ranks(y))

def diff(series):
    return [float("nan")] + [series[i]-series[i-1] if not (math.isnan(series[i]) or math.isnan(series[i-1])) else float("nan") for i in range(1, len(series))]
def pct_diff(series):  # log-point change x100
    return [float("nan")] + [100*(math.log(series[i]) - math.log(series[i-1])) if series[i] > 0 and series[i-1] > 0 else float("nan") for i in range(1, len(series))]

comp_levels = {"II": col["II"], "IE": col["IE"], "NII": col["NII"], "NIR": col["NIR"],
               "NIR_trading": col["NIR_trading"], "NIR_investment_banking": col["NIR_investment_banking"],
               "NIR_brokerage": col["NIR_brokerage"], "NIR_other_ex_fid": col["NIR_other_ex_fid"]}
drv_levels = {
    "d_rate_3m_pp": diff(col["rate_3m_pct"]), "d_rate_10y_pp": diff(col["rate_10y_pct"]),
    "d_slope_10y_3m_pp": diff(col["slope_10y_3m_pp"]), "d_dep_to_assets_pp": diff(col["dep_to_assets_pct"]),
    "d_log_vix_pct": pct_diff(col["vix_qavg"]), "d_log_nasdaq_pct": pct_diff(col["log_nasdaq"]),
    "d_baa_spread_pp": diff(col["baa_10y_spread_pp"]), "d_eq_issuance_flow_usd_bn": diff(col["eq_issuance_flow_usd_bn"]),
}
# log_nasdaq is already a log -> pct change = 100*diff
drv_levels["d_log_nasdaq_pct"] = [100*x if not math.isnan(x) else x for x in diff(col["log_nasdaq"])]

def comp_change(series, scaling):
    d = diff(series)
    if scaling == "usd_bn":
        return d
    return [float("nan")] + [1e4 * d[i] / TA[i-1] if not math.isnan(d[i]) else float("nan") for i in range(1, len(d))]

WINDOWS = OrderedDict([
    ("full_targets_2009Q2_2024Q2", [q for q in Q[1:]]),
    ("last32_targets_2016Q4_2024Q2", [q for q in Q if q >= "2016Q4"]),
    ("full_ex_covid_mna_2020Q1_2021Q2", [q for q in Q[1:] if not ("2020Q1" <= q <= "2021Q2")]),
])
rows = []
for scaling in ["usd_bn", "bp_of_lagged_assets"]:
    for cname, clev in comp_levels.items():
        cdiff = comp_change(clev, scaling)
        for dname, dser in drv_levels.items():
            for lag in [0, 1, 2]:
                for wname, targets in WINDOWS.items():
                    xs, ys = [], []
                    for q in targets:
                        t = idx[q]
                        if t-lag < 1: continue
                        yv = cdiff[t]; xv = dser[t-lag]
                        if math.isnan(yv) or math.isnan(xv): continue
                        xs.append(xv); ys.append(yv)
                    rows.append({"scaling": scaling, "component": cname, "driver_change": dname, "lag_quarters": lag,
                                 "window": wname, "n": len(xs),
                                 "pearson_r": round(pearson(xs, ys), 3) if len(xs) >= 5 else "",
                                 "spearman_rho": round(spearman(xs, ys), 3) if len(xs) >= 5 else "",
                                 "interpretation": "descriptive co-movement only; not causal; lag = driver quarters before component change"})
with open(os.path.join(OUT, "comovement_table.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("episode rows", len(summ), "comovement rows", len(rows))
