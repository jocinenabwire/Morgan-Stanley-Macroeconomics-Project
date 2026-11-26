# Descriptive episode pass-through: change in annualised (x4) income / expense / NII as % of quarter-end total assets,
# divided by change in the quarterly-average 3-month Treasury rate (pp). Ratios are episode-level descriptive
# quantities, not fitted elasticities. Confounded by mix, funding structure and quarter-average timing.
# Usage: python3 -I episode_pass_through.py <panel_csv> <out_csv>
import csv, sys
P = list(csv.DictReader(open(sys.argv[1])))
Q = [r["quarter"] for r in P]; idx = {q: i for i, q in enumerate(Q)}
def f(x): return float(x)
EP = [("2013 taper tantrum", "2013Q1", "2013Q4"), ("2015-18 hiking cycle", "2015Q4", "2018Q4"),
      ("2019 cuts", "2019Q2", "2020Q1"), ("2020 Covid shock", "2020Q1", "2020Q2"),
      ("2020-21 E*TRADE / Eaton Vance integration", "2020Q3", "2021Q2"), ("2022-23 hiking cycle", "2021Q4", "2023Q3")]
out = []
for name, a, b in EP:
    i0, i1 = idx[a], idx[b]; base = i0 - 1; win = range(i0, i1+1)
    def ratio(key):
        b0 = 400*f(P[base][key])/f(P[base]["total_assets"])
        w = sum(400*f(P[i][key])/f(P[i]["total_assets"]) for i in win)/len(win)
        return b0, w, w - b0
    r3 = f(P[base]["rate_3m_pct"]); w3 = sum(f(P[i]["rate_3m_pct"]) for i in win)/len(win)
    d3 = w3 - r3
    row = {"episode": name, "window": f"{a}-{b}", "baseline_quarter": Q[base], "d_rate_3m_pp": round(d3, 3)}
    for key in ["II", "IE", "NII"]:
        b0, w, dd = ratio(key)
        row[f"{key}_ann_pct_assets_baseline"] = round(b0, 3)
        row[f"{key}_ann_pct_assets_window"] = round(w, 3)
        row[f"{key}_d_ann_pct_assets"] = round(dd, 3)
        row[f"{key}_pass_through_per_pp_rate"] = round(dd/d3, 3) if abs(d3) > 0.1 else "n/a (rate change < 0.1pp)"
    out.append(row)
with open(sys.argv[2], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
for r in out:
    print(r["episode"], "| d3m", r["d_rate_3m_pp"], "| II pt", r["II_pass_through_per_pp_rate"], "| IE pt", r["IE_pass_through_per_pp_rate"], "| NII pt", r["NII_pass_through_per_pp_rate"])
