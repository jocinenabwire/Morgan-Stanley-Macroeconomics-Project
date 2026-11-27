# POST-TEST DIAGNOSIS (2024Q3-2026Q3 outcomes are already spent). Not clean out-of-sample evidence.
# Builds (a) Y-9C quarterly line items from the YTD source file (same YTD->quarter logic as
# research_drivers_20261126/haiku_episode_angle/scripts/decumulate_ms_lines.py) and
# (b) realized macro inputs for the frozen NIR/NIE equations, 2009Q1-2026Q3.
# Stdlib only; run as: python3 -I 01_build_inputs.py <repo_root>
import csv, math, os, sys
from collections import defaultdict

ROOT = sys.argv[1]
OUT = os.path.join(ROOT, "research_diagnosis_20261126")
DD = os.path.join(OUT, "data_public")
DER = os.path.join(OUT, "derived")
os.makedirs(DER, exist_ok=True)

def qlabel(date_iso):  # '2024-09-30' -> '2024 Q3'
    y, m = int(date_iso[:4]), int(date_iso[5:7])
    return f"{y} Q{(m - 1) // 3 + 1}"

def read_fred(name):
    out = {}
    with open(os.path.join(DD, f"{name}.csv")) as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            if len(row) < 2 or row[1] in ("", "."):
                continue
            out[row[0]] = float(row[1])
    return out

def qmean(series):  # {iso_date: v} -> {'YYYY Qn': (mean, count)}
    acc = defaultdict(list)
    for d, v in series.items():
        acc[qlabel(d)].append(v)
    return {q: (sum(v) / len(v), len(v)) for q, v in acc.items()}

def qend(series):  # last available observation in each quarter
    last = {}
    for d in sorted(series):
        last[qlabel(d)] = series[d]
    return last

def qavg_levels(series):
    return {q: m for q, (m, n) in qmean(series).items()}

# ---------------------------------------------------------------- Y-9C
src = list(csv.DictReader(open(os.path.join(ROOT, "y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv"))))
LINES = {"BHCK4107": "II", "BHCK4073": "IE", "BHCK4079": "NIR", "BHCK4093": "NIE", "BHCK4135": "Comp_salaries",
         "BHCK4217": "Premises", "BHCK4092": "NIE_other_4092",
         "BHCKA220": "NIR_trading_A220", "BHCKC888": "NIR_IB_advisory_AM_C888", "BHCKC886": "NIR_brokerage_C886",
         "BHCK4070": "NIR_fiduciary_4070", "BHCKB492": "NIR_servicing_B492", "BHCK4483": "NIR_service_charges_4483",
         "BHCKB497": "NIR_other_B497", "BHCKC887": "NIR_annuity_C887", "BHCKC386": "NIR_insurance_uw_C386",
         "BHCKC387": "NIR_insurance_other_C387", "BHCKB491": "NIR_venture_B491", "BHCKB493": "NIR_securitization_B493",
         "BHCK8560": "NIR_gain_loans_8560", "BHCK8561": "NIR_gain_oreo_8561", "BHCKB496": "NIR_gain_other_B496",
         "BHCK2170": "Total_assets_pit"}
ytd = {}
for r in src:
    ytd[r["ReportDate"]] = {v: float(r[k]) / 1e6 for k, v in LINES.items()}  # USD bn, YTD
dates = sorted(ytd)
qflow = {}
for d in dates:
    y, m = int(d[:4]), int(d[5:7])
    qlab = qlabel(d)
    rec = {}
    for k in LINES.values():
        if k == "Total_assets_pit":
            rec[k] = ytd[d][k]
            continue
        cur = ytd[d][k]
        if m == 3:
            rec[k] = cur
        else:
            prev_d = f"{y}-{ {6: '03-31', 9: '06-30', 12: '09-30'}[m] }"
            prev_d = f"{y}-{ {6: '03', 9: '06', 12: '09'}[m] }-{ {6: '31', 9: '30', 12: '30'}[m] }"
            prev_d = {6: f"{y}-03-31", 9: f"{y}-06-30", 12: f"{y}-09-30"}[m]
            rec[k] = cur - ytd[prev_d][k]
    qflow[qlab] = rec
qs = sorted(qflow)
nir_lines = [v for v in LINES.values() if v.startswith("NIR_")]

# Integrity checks on the decumulated quarterly flows
checks = []
for q in qs:
    rec = qflow[q]
    s = sum(rec[k] for k in nir_lines)
    checks.append((q, s - rec["NIR"]))
max_line_gap = max(abs(g) for _, g in checks)

# Cross-check against the approved outcome split (thousands USD) for 2009Q1-2026Q3
outs = {}
for fn in ("train_y9c_outcomes_2009Q1_2024Q2.csv", "test_y9c_outcomes_2024Q3_2026Q3.csv"):
    for r in csv.DictReader(open(os.path.join(ROOT, "data_splits", fn))):
        outs[qlabel(r["Date"])] = r
xchk = []
for q in outs:
    r = outs[q]
    xchk.append((q, abs(qflow[q]["II"] - float(r["Total interest income"]) / 1e6),
                 abs(qflow[q]["IE"] - float(r["Total interest expense"]) / 1e6),
                 abs(qflow[q]["NIR"] - float(r["Total noninterest income"]) / 1e6),
                 abs(qflow[q]["NIE"] - float(r["Total noninterest expense"]) / 1e6)))
xmax = max(max(x[1:]) for x in xchk)

with open(os.path.join(DER, "ms_quarterly_lines_2009Q1_2026Q3.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Quarter", "Date"] + list(LINES.values()) + ["NII", "PPNR", "NIR_line_sum_minus_4079"])
    for q in qs:
        rec = qflow[q]
        date_iso = [d for d in dates if qlabel(d) == q][0]
        nii = rec["II"] - rec["IE"]
        ppnr = nii + rec["NIR"] - rec["NIE"]
        gap = sum(rec[k] for k in nir_lines) - rec["NIR"]
        w.writerow([q, date_iso] + [f"{rec[k]:.6f}" for k in LINES.values()] + [f"{nii:.6f}", f"{ppnr:.6f}", f"{gap:.6f}"])

# ---------------------------------------------------------------- Fed macro vintages
def fed_rows(path):
    return {r["Date"]: r for r in csv.DictReader(open(path))}
t1a = fed_rows(os.path.join(ROOT, "2025-Table_1A_Historic_Domestic.csv"))
roll = fed_rows(os.path.join(ROOT, "data_splits/rolling_test_inputs/fed_2026_historic_2024Q3_2025Q3.csv"))
jump = fed_rows(os.path.join(ROOT, "data_splits/fed_2026_domestic/2026_Fed_Macro_Jump_Off_2025Q4.csv"))
DJ_COL = "Dow Jones Total Stock Market Index (Level)"
CPI_COL = "CPI inflation rate"
CRE_COL = "Commercial Real Estate Price Index (Level)"

def fed_value(col, q):
    """Newest Fed vintage that contains quarter q (2026 files > 2025 Table 1A)."""
    for src_name, tbl in (("fed2026_jump", jump), ("fed2026_rolling", roll), ("fed2025_table1A", t1a)):
        if q in tbl and tbl[q][col] not in ("", None):
            return float(tbl[q][col]), src_name
    return None, None

# ---------------------------------------------------------------- FRED public series
gdpc1 = read_fred("GDPC1")
nasdaq = read_fred("NASDAQCOM")
sp500 = read_fred("SP500")
nfci = read_fred("NFCICREDIT")
jolts = read_fred("JTSJOL")
unemp = read_fred("UNEMPLOY")
ciu = read_fred("CIU202520A000000I")
cpi_m = read_fred("CPIAUCSL")

# Quarter-average and quarter-end levels for market indices
sp_avg = qavg_levels(sp500)
sp_end = qend(sp500)
nd_avg = qavg_levels(nasdaq)
nd_end = qend(nasdaq)

# Choose the equity-index convention by matching Fed Dow Jones TSM log changes in the
# training window (2010Q1-2024Q2). Fed's DJ TSM is only available as a Fed-series level.
dj_train = {}
for q, r in t1a.items():
    v = r[DJ_COL]
    if v not in ("", None) and "2010 Q1" <= q <= "2024 Q2":
        dj_train[q] = float(v)
def dlog(series, qs_):
    out = {}
    prev = None
    for q in qs_:
        if q in series and prev in series:
            out[q] = 100 * (math.log(series[q]) - math.log(series[prev]))
        prev = q
    return out
def qlist(a, b):
    res, y, qq = [], int(a[:4]), int(a[-1])
    while True:
        lab = f"{y} Q{qq}"
        res.append(lab)
        if lab == b:
            return res
        qq += 1
        if qq == 5:
            qq, y = 1, y + 1
allq = qlist("2009 Q1", "2026 Q3")
conv_report = []
for name, ser in (("SP500_qavg", sp_avg), ("SP500_qend", sp_end), ("NASDAQ_qavg", nd_avg), ("NASDAQ_qend", nd_end)):
    dj_d = dlog(dj_train, allq)
    ix_d = dlog(ser, allq)
    common = [q for q in dj_d if q in ix_d]
    x = [ix_d[q] for q in common]
    y = [dj_d[q] for q in common]
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    corr = sxy / math.sqrt(sxx * syy)
    beta = sxy / sxx
    resid_sd = math.sqrt(sum((b - (my + beta * (a - mx))) ** 2 for a, b in zip(x, y)) / (n - 2))
    conv_report.append((name, n, corr, beta, resid_sd))
best = max(conv_report, key=lambda t: t[2])
print("equity convention (2010Q1-2024Q2, dlog DJ TSM vs dlog index):")
for t in conv_report:
    print(f"  {t[0]:14s} n={t[1]} corr={t[2]:.4f} beta={t[3]:.4f} resid_sd={t[4]:.3f}")

# ---------------------------------------------------------------- CPI convention
cpi_q_avg = qavg_levels(cpi_m)
cpi_q_end = qend(cpi_m)
def ann_infl(levels):
    out = {}
    for i, q in enumerate(allq):
        if i >= 1 and q in levels and allq[i - 1] in levels:
            out[q] = 100 * ((levels[q] / levels[allq[i - 1]]) ** 4 - 1)
    return out
cpi_ann_avg = ann_infl(cpi_q_avg)
cpi_ann_end = ann_infl(cpi_q_end)
fed_cpi_train = {q: float(r[CPI_COL]) for q, r in t1a.items() if "2010 Q1" <= q <= "2024 Q2"}
cpi_conv = []
for name, ser in (("CPI_qavg_annualized", cpi_ann_avg), ("CPI_qend_annualized", cpi_ann_end)):
    common = [q for q in fed_cpi_train if q in ser]
    err = [ser[q] - fed_cpi_train[q] for q in common]
    mae = sum(abs(e) for e in err) / len(err)
    cpi_conv.append((name, len(common), mae))
cpi_best = min(cpi_conv, key=lambda t: t[2])
print("CPI convention vs Fed training CPI inflation rate:")
for t in cpi_conv:
    print(f"  {t[0]:22s} n={t[1]} MAE={t[2]:.3f} pp")
cpi_best_ser = cpi_ann_avg if cpi_best[0].startswith("CPI_qavg") else cpi_ann_end

# Equity convention chosen by the best correlation; fallback to SP500 quarter average if SP500 wins
eq_choice = best[0]
eq_series = {"SP500_qavg": sp_avg, "SP500_qend": sp_end, "NASDAQ_qavg": nd_avg, "NASDAQ_qend": nd_end}[eq_choice]
print("equity proxy chosen:", eq_choice)

# Splice: Fed DJ TSM through 2025Q4 (realized Fed series), then proxy growth for 2026Q1-2026Q3.
dj_realized = {}
dj_source = {}
for q in allq:
    if "2009 Q1" <= q <= "2024 Q2" and q in t1a and t1a[q][DJ_COL] != "":
        dj_realized[q] = float(t1a[q][DJ_COL]); dj_source[q] = "fed2025_table1A"
for q in ("2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3"):
    v, s = fed_value(DJ_COL, q)
    if v is not None:
        dj_realized[q] = v; dj_source[q] = s
v, s = fed_value(DJ_COL, "2025 Q4")
dj_realized["2025 Q4"] = v; dj_source["2025 Q4"] = s
for q in ("2026 Q1", "2026 Q2", "2026 Q3"):
    prev = "2025 Q4" if q == "2026 Q1" else ("2026 Q1" if q == "2026 Q2" else "2026 Q2")
    dj_realized[q] = dj_realized[prev] * eq_series[q] / eq_series[prev]
    dj_source[q] = f"proxy_splice_{eq_choice}"

# Proxy check in the test window where Fed DJ values exist (2024Q3-2025Q4) — evaluated after the fact.
proxy_eval = []
for q_prev, q in zip(["2024 Q2", "2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4"],
                     ["2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4", "2026 Q1"]):
    pass
dj_check_q = ["2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4"]
dj_check_d = dlog(dj_realized, [ "2024 Q2"] + dj_check_q)
ix_check = dlog(eq_series, ["2024 Q2"] + dj_check_q)
for q in dj_check_q:
    proxy_eval.append((q, dj_check_d[q], ix_check[q]))

# ---------------------------------------------------------------- Real GDP (GDPC1 latest vintage)
gdp_q = qavg_levels({})  # placeholder (GDPC1 is quarterly, date = quarter start)
gdp_levels = {qlabel(d): v for d, v in gdpc1.items()}
gdp_growth = {}
for i, q in enumerate(allq):
    if i >= 1 and q in gdp_levels and allq[i - 1] in gdp_levels:
        gdp_growth[q] = 100 * (math.log(gdp_levels[q]) - math.log(gdp_levels[allq[i - 1]]))

# ---------------------------------------------------------------- Credit and labor (latest FRED vintage)
nfci_q = {q: m for q, (m, n) in qmean(nfci).items()}
jolts_q = {q: m for q, (m, n) in qmean(jolts).items()}
unemp_q = {q: m for q, (m, n) in qmean(unemp).items()}
ciu_q = {qlabel(d): v for d, v in ciu.items()}
vacancy_log_ratio = {q: math.log(jolts_q[q] / unemp_q[q]) for q in jolts_q if q in unemp_q}
wage_yoy = {}
for i, q in enumerate(allq):
    if i >= 4 and q in ciu_q and allq[i - 4] in ciu_q:
        wage_yoy[q] = 100 * (ciu_q[q] / ciu_q[allq[i - 4]] - 1)

# Consistency check of FRED-based controls vs the training-window indicator file used by origin_model.R
ind = list(csv.DictReader(open(os.path.join(ROOT, "results/ppnr_component_output_gaps_training/indicators.csv"))))
ind_map = {r["Quarter"]: r for r in ind}
ctrl_chk = []
for q in allq:
    if q in ind_map and q in vacancy_log_ratio and "2010 Q1" <= q <= "2024 Q2":
        ctrl_chk.append((q, float(ind_map[q]["Log vacancies per unemployed"]) - vacancy_log_ratio[q]))
ctrl_max = max(abs(d) for _, d in ctrl_chk)

# CRE (Fed series only; no realized Fed value for 2026)
cre_fed = {}
for q in allq:
    v, s = fed_value(CRE_COL, q)
    if v is not None:
        cre_fed[q] = (v, s)

# Fed-published CPI inflation for the test quarters (newest 2026 vintages), used where available
cpi_fed_recent = {}
for q in ("2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4"):
    v, s_ = fed_value(CPI_COL, q)
    if v is not None:
        cpi_fed_recent[q] = (v, s_)
# Wage-growth check against the training indicator file (financial wage growth, yoy %)
wage_chk = []
for q in allq:
    if q in ind_map and q in wage_yoy and "2010 Q1" <= q <= "2024 Q2":
        wage_chk.append((q, float(ind_map[q]["Financial wage growth"]) - wage_yoy[q]))
wage_max = max(abs(d) for _, d in wage_chk)

# ---------------------------------------------------------------- Output: realized inputs panel
rows = []
for q in qlist("2024 Q2", "2026 Q3"):
    rows.append({
        "Quarter": q,
        "DJ_TSM_level": dj_realized.get(q, ""),
        "DJ_TSM_source": dj_source.get(q, ""),
        "Equity_dlog100": "",
        "SP500_or_NASDAQ_proxy_level": eq_series.get(q, ""),
        "CPI_inflation_ann": (f"{cpi_fed_recent[q][0]:.6f}" if q in cpi_fed_recent else f"{cpi_best_ser[q]:.6f}"),
        "CPI_source": cpi_fed_recent[q][1] if q in cpi_fed_recent else "CPIAUCSL_computed_qavg_annualized",
        "GDP_level_GDPC1": gdp_levels.get(q, ""),
        "GDP_growth_100dlog": gdp_growth.get(q, ""),
        "NFCI_credit_qmean": nfci_q.get(q, ""),
        "Log_vacancies_per_unemployed": vacancy_log_ratio.get(q, ""),
        "Wage_growth_yoy": wage_yoy.get(q, ""),
        "CRE_index_fed": cre_fed[q][0] if q in cre_fed else "",
        "CRE_source": cre_fed[q][1] if q in cre_fed else "",
    })
# Equity change column
prev_dj = dj_realized.get("2024 Q2")
for r in rows:
    q = r["Quarter"]
    if q == "2024 Q2":
        continue
    r["Equity_dlog100"] = f"{100 * (math.log(dj_realized[q]) - math.log(dj_realized[prev_q])):.6f}" if False else ""
prev = "2024 Q2"
for r in rows:
    q = r["Quarter"]
    if q == "2024 Q2":
        continue
    r["Equity_dlog100"] = f"{100 * (math.log(dj_realized[q]) - math.log(dj_realized[prev])):.6f}"
    prev = q
with open(os.path.join(DER, "realized_inputs_2024Q2_2026Q3.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

# Also the 2024Q2 origin row values, for reference
with open(os.path.join(DER, "build_checks.txt"), "w") as f:
    f.write(f"Y-9C quarterly line sum minus BHCK4079 (max abs, USD bn): {max_line_gap:.9f}\n")
    f.write(f"Y-9C vs approved outcome split (max abs diff over II/IE/NIR/NIE, USD bn): {xmax:.9f}\n")
    f.write(f"Equity convention chosen (best corr vs Fed DJ TSM, 2010Q1-2024Q2): {eq_choice}\n")
    for t in conv_report:
        f.write(f"  {t[0]}: corr={t[2]:.4f} beta={t[3]:.4f}\n")
    f.write(f"CPI convention chosen: {cpi_best[0]} (MAE vs Fed training {cpi_best[2]:.3f} pp)\n")
    for t in cpi_conv:
        f.write(f"  {t[0]}: MAE={t[2]:.3f}\n")
    f.write(f"FRED-based vacancies vs training indicator file (max abs diff, log ratio): {ctrl_max:.6f}\n")
    f.write(f"FRED-based wage growth vs training indicator file (max abs diff, pp yoy): {wage_max:.6f}\n")
    f.write("CPI inflation used for 2024Q3-2025Q4: Fed 2026 rolling/jump-off vintages (Fed-published); 2026Q1-Q3: CPIAUCSL quarter-average annualized.\n")
    f.write("Equity proxy check, 2024Q3-2025Q4 (dlog100 Fed DJ TSM vs dlog100 proxy):\n")
    for q, a, b in proxy_eval:
        f.write(f"  {q}: DJ={a:.3f} proxy={b:.3f}\n")
print("max line-sum gap:", max_line_gap, "| max diff vs outcome split:", xmax, "| ctrl max diff:", ctrl_max)
print("wrote", os.path.join(DER, "realized_inputs_2024Q2_2026Q3.csv"))
