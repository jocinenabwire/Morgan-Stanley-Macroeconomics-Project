# POST-TEST DIAGNOSIS. Builds quarterly equity series for the equity counterfactual (stdlib only).
# Output: derived/equity_quarterly.csv with NASDAQ and S&P 500 quarter-end closes (FRED, downloaded
# in data_public/) and the Fed Dow Jones Total Stock Market level (frozen model's series) with a
# 2026 proxy splice from S&P 500 quarter-end (see 01_build_inputs.py conventions).
import csv, math, os, sys
ROOT = sys.argv[1]
DD = os.path.join(ROOT, "research_diagnosis_20261126/data_public")
DER = os.path.join(ROOT, "research_diagnosis_20261126/derived")
def qlabel(d): return f"{int(d[:4])} Q{(int(d[5:7]) - 1) // 3 + 1}"
def read_fred(name):
    out = {}
    with open(os.path.join(DD, f"{name}.csv")) as f:
        r = csv.reader(f); next(r)
        for row in r:
            if len(row) >= 2 and row[1] not in ("", "."):
                out[row[0]] = float(row[1])
    return out
def qend(series):
    last = {}
    for d in sorted(series):
        last[qlabel(d)] = (d, series[d])
    return last
nd = qend(read_fred("NASDAQCOM"))
sp = qend(read_fred("SP500"))
fed = {r["Date"]: r for r in csv.DictReader(open(os.path.join(ROOT, "2025-Table_1A_Historic_Domestic.csv")))}
roll = {r["Date"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data_splits/rolling_test_inputs/fed_2026_historic_2024Q3_2025Q3.csv")))}
jump = {r["Date"]: r for r in csv.DictReader(open(os.path.join(ROOT, "data_splits/fed_2026_domestic/2026_Fed_Macro_Jump_Off_2025Q4.csv")))}
DJ = "Dow Jones Total Stock Market Index (Level)"
def dj(q):
    for tbl in (jump, roll, fed):
        if q in tbl and tbl[q][DJ] != "":
            return float(tbl[q][DJ]), "fed"
    return None, None
quarters = [f"{y} Q{k}" for y in range(2008, 2027) for k in range(1, 5) if f"{y} Q{k}" <= "2026 Q3"]
dj_lvl = {}; dj_src = {}
for q in quarters:
    v, s = dj(q)
    if v is not None:
        dj_lvl[q] = v; dj_src[q] = s
prev = None
for q in quarters:
    if q in ("2026 Q1", "2026 Q2", "2026 Q3") and "2025 Q4" in dj_lvl:
        base = dj_lvl["2025 Q4"] if q == "2026 Q1" else dj_lvl[prev]
        sp_base = sp["2025 Q4"][1]
        dj_lvl[q] = base * sp[q][1] / (sp["2025 Q4"][1] if q == "2026 Q1" else sp[prev][1])
        dj_src[q] = "proxy_splice_SP500_qend"
    prev = q
rows = []
for q in quarters:
    if q in nd:
        rows.append({"Quarter": q, "NASDAQ_qend_date": nd[q][0], "NASDAQ_qend": f"{nd[q][1]:.4f}",
                     "SP500_qend_date": sp[q][0] if q in sp else "", "SP500_qend": f"{sp[q][1]:.4f}" if q in sp else "",
                     "DJ_TSM_level": f"{dj_lvl[q]:.3f}" if q in dj_lvl else "", "DJ_TSM_source": dj_src.get(q, "")})
with open(os.path.join(DER, "equity_quarterly.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print("rows", len(rows), rows[-1])
