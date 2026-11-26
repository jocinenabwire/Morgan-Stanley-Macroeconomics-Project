# Builds the quarterly training panel 2009Q1-2024Q2 (62 quarters).
# Sources: approved train split (totals), FFIEC-extracted line items (training archives only),
# FRED public series truncated at 2024-06-30 (quarter averages).
# Usage: python3 -I build_training_panel.py <data_public_dir> <out_csv>
import csv, math, sys, os
from collections import defaultdict
DATA, OUT = sys.argv[1], sys.argv[2]
ROOT = "/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project"

def qkey(d):  # 'YYYY-MM-DD' -> 'YYYYQn'
    y, m = int(d[:4]), int(d[5:7])
    return f"{y}Q{(m-1)//3+1}"

def fred_quarter_mean(path, col):
    acc = defaultdict(list)
    for r in csv.DictReader(open(path)):
        v = r[col].strip()
        if v in ("", "."):
            continue
        acc[qkey(r["observation_date"])].append(float(v))
    return {q: (sum(x)/len(x), len(x)) for q, x in acc.items()}

def load_quarterly(path, keyname, date_field="date"):
    return {qkey(r[date_field]): r for r in csv.DictReader(open(path))}

train = list(csv.DictReader(open(os.path.join(ROOT, "data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv"))))
ms = load_quarterly(os.path.join(DATA, "ms_lines_quarterly_2009Q1_2024Q2.csv"), "date")

m3 = fred_quarter_mean(os.path.join(DATA, "DGS3MO.csv"), "DGS3MO")
m10 = fred_quarter_mean(os.path.join(DATA, "DGS10.csv"), "DGS10")
vix = fred_quarter_mean(os.path.join(DATA, "VIXCLS.csv"), "VIXCLS")
ndq = fred_quarter_mean(os.path.join(DATA, "NASDAQCOM.csv"), "NASDAQCOM")
baa = fred_quarter_mean(os.path.join(DATA, "BAA10Y.csv"), "BAA10Y")
ff = fred_quarter_mean(os.path.join(DATA, "FEDFUNDS.csv"), "FEDFUNDS")
# Z.1 net corporate equity issuance (excl. eREITs): FRED value is an annual rate in $ millions; quarter flow = value/4
eq_raw = {}
for r in csv.DictReader(open(os.path.join(DATA, "BOGZ1FU103164155Q.csv"))):
    v = r["BOGZ1FU103164155Q"].strip()
    if v in ("", "."):
        continue
    eq_raw[qkey(r["observation_date"])] = float(v) / 4.0

rows = []
for r in train:
    d = r["Date"]; q = qkey(d)
    m = ms[q]
    ii = float(r["Total interest income"]) / 1e6
    ie = float(r["Total interest expense"]) / 1e6
    nii = float(r["Net interest income"]) / 1e6
    nir = float(r["Total noninterest income"]) / 1e6
    nie = float(r["Total noninterest expense"]) / 1e6
    tr = float(m["nir_trading"]) / 1e6
    ib = float(m["nir_investment_banking"]) / 1e6
    bro = float(m["nir_brokerage"]) / 1e6
    fid = float(m["nir_fiduciary"]) / 1e6
    other = nir - tr - ib - bro
    dep_ie = sum(float(m[k]) for k in ["ie_other_dom_dep", "ie_foreign_dep"]) / 1e6
    dep_ie_time = sum(float(m[k]) if m[k] != "" else 0.0 for k in ["dep_time_le250k", "dep_time_gt250k"]) / 1e6
    ta = float(m["total_assets"]) / 1e6
    dep = (float(m["dep_int_bearing_domestic"]) + float(m["dep_int_bearing_foreign"])) / 1e6
    def avg(dct): return dct[q][0] if q in dct else float("nan")
    rows.append({
        "date": d, "quarter": q,
        "II": ii, "IE": ie, "NII": nii, "NIR": nir, "NIE": nie, "PPNR": nii + nir - nie,
        "NIR_trading": tr, "NIR_investment_banking": ib, "NIR_brokerage": bro,
        "NIR_fiduciary": fid, "NIR_other_ex_fid": other - fid,
        "IE_deposits_lines": dep_ie, "total_assets": ta, "int_bearing_deposits": dep,
        "dep_to_assets_pct": 100 * dep / ta,
        "rate_3m_pct": avg(m3), "rate_10y_pct": avg(m10), "slope_10y_3m_pp": avg(m10) - avg(m3),
        "fedfunds_pct": avg(ff), "vix_qavg": avg(vix), "log_vix": math.log(avg(vix)),
        "log_nasdaq": math.log(avg(ndq)), "baa_10y_spread_pp": avg(baa),
        "eq_issuance_flow_usd_bn": eq_raw.get(q, float("nan")) / 1000.0,
        "n_obs_m3": m3[q][1], "n_obs_vix": vix[q][1],
    })
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print("panel rows", len(rows), "first", rows[0]["quarter"], "last", rows[-1]["quarter"])
