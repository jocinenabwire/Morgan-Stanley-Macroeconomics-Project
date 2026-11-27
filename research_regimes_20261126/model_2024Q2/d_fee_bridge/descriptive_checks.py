#!/usr/bin/env python3
"""Descriptive, training-only checks that define SPEC_D_DRAFT.md.

Scope and firewall: every input row is filtered to report dates <= 2024-06-30
immediately after reading. No forecast is computed and no forecast is scored.
Only coverage, units, identities, ratio stability, seasonality and filing lags
are reported. Run from the repository root:

  python3 research_regimes_20261126/model_2024Q2/d_fee_bridge/descriptive_checks.py

Writes descriptive_quarterly_table.csv next to this script (training rows only).
Stdlib only.
"""
import csv
import math
import statistics
from datetime import date
from pathlib import Path

ROOT = Path(".")
OUT = Path("research_regimes_20261126/model_2024Q2/d_fee_bridge")
CUT = "2024-06-30"  # last training report date (2024 Q2); later rows are never read
ETRADE_QTR = "2020 Q4"   # E*TRADE closed 2020-10-02: first post-close quarter-end
EV_QTR = "2021 Q1"       # Eaton Vance closed 2021-03-01: transition quarter (one month of EV)


def qlab(iso):
    y, m = iso[:4], int(iso[5:7])
    return f"{y} Q{(m - 1) // 3 + 1}"


def qidx(lab):
    return int(lab[:4]) * 4 + int(lab[-1]) - 1


def qshift(lab, k):
    i = qidx(lab) + k
    return f"{i // 4} Q{i % 4 + 1}"


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def corr(a, b):
    ma, mb = statistics.fmean(a), statistics.fmean(b)
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def acf(x, lag):
    m = statistics.fmean(x)
    den = sum((v - m) ** 2 for v in x)
    return sum((x[t] - m) * (x[t - lag] - m) for t in range(lag, len(x))) / den


# ---------------------------------------------------------------- Y-9C (YTD thousands)
y9 = [r for r in csv.DictReader(open(ROOT / "y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv"))
      if r["ReportDate"] <= CUT]
tr = [r for r in csv.DictReader(open(ROOT / "data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv"))]
assert len(y9) == len(tr) == 62 and y9[-1]["ReportDate"] == CUT and tr[-1]["Date"] == CUT

ytd = {}
for r in y9:
    ytd[qlab(r["ReportDate"])] = {k: float(r[k]) for k in ("BHCK4079", "BHCKC888", "BHCK4135")}
labels = [qlab(r["ReportDate"]) for r in y9]


def quarterly(field):
    out = {}
    for lab in labels:
        yr, qn = lab[:4], int(lab[-1])
        cur = ytd[lab][field]
        if qn == 1:
            out[lab] = cur
        else:
            out[lab] = cur - ytd[f"{yr} Q{qn - 1}"][field]
    return out  # USD thousands, quarterly


nir_q = quarterly("BHCK4079")
c888_q = quarterly("BHCKC888")
comp_q = quarterly("BHCK4135")

print("=== 1. Units and identities (training rows only) ===")
dn = max(abs(nir_q[lab] - float(t["Total noninterest income"])) for lab, t in zip(labels, tr))
print(f"1a  train 'Total noninterest income' (USD thousands, quarterly) vs de-cumulated BHCK4079: max |diff| = {dn:.3g} thousand")
print("    -> train NIR is the quarterly difference of YTD BHCK4079; NIR units USD thousands; origin_model.R divides by 1e6 for USD bn")

csv_rows = [r for r in csv.DictReader(open(ROOT / "research_regimes_20261126/fee_bridge_data/fee_bridge_inputs_quarterly.csv"))
            if r["report_period"] <= CUT]
assert len(csv_rows) == 42 and csv_rows[-1]["quarter"] == "2024 Q2"
csv_by = {r["quarter"]: r for r in csv_rows}
dc = max(abs(c888_q[lab] / 1000 - fnum(csv_by[lab]["fr_y9c_bhckc888_value"]))
         for lab in labels if lab in csv_by)
print(f"1b  Y-9C BHCKC888 de-cumulated / 1000 vs CSV fr_y9c_bhckc888_value (USD mn), 2014Q1-2024Q2: max |diff| = {dc:.3g} mn")
print(f"1c  Y-9C C888 range 2009Q1-2024Q2 (USD mn): min {min(c888_q.values())/1000:.0f}, max {max(c888_q.values())/1000:.0f}; C888 present all 62 quarters")
rest = {lab: (nir_q[lab] - c888_q[lab]) / 1000 for lab in labels}  # USD mn
share = [c888_q[lab] / nir_q[lab] for lab in labels]
print(f"1d  rest-of-NIR = NIR - C888 (USD mn): min {min(rest.values()):.0f}, max {max(rest.values()):.0f}; "
      f"negative quarters {sum(1 for v in rest.values() if v < 0)} of 62")
print(f"1e  C888 / NIR (Y-9C): min {min(share):.3f}, max {max(share):.3f}, median {statistics.median(share):.3f}")
print(f"1f  C / (NIR + NII): not re-estimated here; F's compensation share is taken from origin_model.R (unchanged)")

print("\n=== 2. Coverage, 2014 Q1 - 2024 Q2 (SEC) and 2009 Q1 - 2024 Q2 (Y-9C) ===")
ser = {
    "IS investment banking (SEC IS)": "is_investment_banking_revenue_value",
    "Consolidated SEC investment banking": "consolidated_investment_banking_revenue_value",
    "WM fee-based client assets (USD bn, period end)": "wm_fee_based_client_assets_value",
    "WM asset management revenue": "wm_asset_management_revenue_value",
    "IM asset management and related fees": "im_asset_management_and_related_fees_value",
    "IM AUM (period end)": "im_aum_value",
    "WM reported fee rate (bps, annualized)": "wm_reported_fee_based_asset_fee_rate_value",
}
for name, col in ser.items():
    have = [r["quarter"] for r in csv_rows if r[col] != ""]
    first, last = (have[0], have[-1]) if have else ("-", "-")
    print(f"2   {name:50s} {len(have):2d}/42 quarters, first {first}, last {last}")
print(f"2   Y-9C C888 and NIR: 62/62 quarters (2009 Q1 - 2024 Q2); FR Y-9C is the only source before 2014")

print("\n=== 3. Consolidated vs IS investment-banking lines ===")
isib = {r["quarter"]: fnum(r["is_investment_banking_revenue_value"]) for r in csv_rows}
cons = {r["quarter"]: fnum(r["consolidated_investment_banking_revenue_value"]) for r in csv_rows}
gap = [isib[q] - cons[q] for q in isib]
print(f"3a  IS IB minus consolidated SEC IB (USD mn): min {min(gap):.0f}, max {max(gap):.0f}; "
      f"negative in {sum(1 for g in gap if g < 0)} of 42 quarters (consolidated line is larger)")
print("    -> The CSV residual (c888_less_consolidated_...) uses the consolidated line. The IB part of Sol 1 is the IS line; "
      "D therefore defines residual_IS = C888 - IS IB, which differs from the CSV residual by 66-227 mn per quarter.")

adv = {r["quarter"]: fnum(r["is_advisory_revenue_value"]) for r in csv_rows}
uw = {q: fnum(csv_by[q]["is_equity_underwriting_revenue_value"]) + fnum(csv_by[q]["is_fixed_income_underwriting_revenue_value"]) for q in isib}
sh = [adv[q] / isib[q] for q in isib]
print(f"3b  IS advisory share of IS IB (2014 Q1-2024 Q2): mean {statistics.fmean(sh):.3f}, min {min(sh):.3f}, max {max(sh):.3f}; "
      f"underwriting = IS IB - advisory in all 42 quarters: {all(abs(isib[q]-adv[q]-uw[q])<=1.5 for q in isib)}")
print(f"    -> An advisory-only numerator would leave on average {100*(1-statistics.fmean(sh)):.0f}% of IS IB (underwriting, private placements) inside the residual. Y-9C 5(d)(2) includes underwriting, so the brief's IS IB definition (advisory + underwriting) is kept.")

print("\n=== 4. Residual vs WM asset-management revenue and IM fees ===")
res_is = {q: c888_q[q] / 1000 - isib[q] for q in isib}  # USD mn
rows_both = [q for q in isib if csv_by[q]["wm_asset_management_revenue_value"] and csv_by[q]["im_asset_management_and_related_fees_value"]]
rows_wm = [q for q in isib if csv_by[q]["wm_asset_management_revenue_value"] and q not in rows_both]
r_both = [res_is[q] / (fnum(csv_by[q]["wm_asset_management_revenue_value"]) + fnum(csv_by[q]["im_asset_management_and_related_fees_value"])) for q in rows_both]
print(f"4a  2021 Q1-2024 Q2 (n={len(rows_both)}): residual_IS / (WM AM + IM fees): mean {statistics.fmean(r_both):.3f}, "
      f"min {min(r_both):.3f}, max {max(r_both):.3f}")
lv = [res_is[q] for q in rows_both]
sumv = [fnum(csv_by[q]["wm_asset_management_revenue_value"]) + fnum(csv_by[q]["im_asset_management_and_related_fees_value"]) for q in rows_both]
dl = [math.log(lv[t] / lv[t - 1]) for t in range(1, len(lv))]
ds = [math.log(sumv[t] / sumv[t - 1]) for t in range(1, len(sumv))]
print(f"4b  2021 Q1-2024 Q2: corr(levels) {corr(lv, sumv):.3f}; corr(QoQ log changes, n={len(dl)}) {corr(dl, ds):.3f}")
ex = [res_is[q] - fnum(csv_by[q]["wm_asset_management_revenue_value"]) for q in rows_both]
imv = [fnum(csv_by[q]["im_asset_management_and_related_fees_value"]) for q in rows_both]
ratio_ex = [a / b for a, b in zip(ex, imv)]
print(f"4d  2021 Q1-2024 Q2: (residual_IS - WM AM) / IM fees: mean {statistics.fmean(ratio_ex):.3f}, min {min(ratio_ex):.3f}, max {max(ratio_ex):.3f}; "
      f"residual_IS - WM AM mn: 2021 Q1 {ex[0]:.0f}, 2024 Q2 {ex[-1]:.0f}")
print("    -> Post-EV the residual sits above WM AM by roughly 0.4-0.5 x IM fees. Only part of IM fees appears to be inside C888, and IM fees are not on the WM FBA base.")
ws = [q for q in isib if csv_by[q]["wm_asset_management_revenue_value"] and not csv_by[q]["im_asset_management_and_related_fees_value"]]
r_wm = [res_is[q] / fnum(csv_by[q]["wm_asset_management_revenue_value"]) for q in ws]
print(f"4c  WM-only quarters (n={len(ws)}, pre-EV): residual_IS / WM AM mean {statistics.fmean(r_wm):.3f}, min {min(r_wm):.3f}, max {max(r_wm):.3f}")
print("    -> Residual is an arithmetic remainder. Deal, consulting, underwriting-advisory overlap and non-WM IM items sit inside it; no advisory numerator is identified.")

print("\n=== 5. Fee-based assets and the asset-rate ratio (descriptive; no forecast) ===")
fba = {r["quarter"]: fnum(r["wm_fee_based_client_assets_value"]) for r in csv_rows}
labs = [q for q in isib]  # 2014 Q1 .. 2024 Q2
avg = {}
for q in labs:
    p = qshift(q, -1)
    if fba.get(q) is not None and fba.get(p) is not None:
        avg[q] = (fba[p] + fba[q]) / 2
rate_q = {q: res_is[q] / 1000 / avg[q] for q in avg}          # quarterly rate, USD mn / USD bn -> dimensionless
annual_bps = {q: rate_q[q] * 4 * 1e4 for q in rate_q}
print(f"5a  FBA balances present: {sum(1 for q in labs if fba.get(q) is not None)}/42; averages defined: {len(avg)}")
e_pre, e_post = fba["2020 Q3"], fba["2020 Q4"]
print(f"5b  E*TRADE step: FBA 2020 Q3 {e_pre:.0f} -> 2020 Q4 {e_post:.0f} USD bn ({100*(e_post/e_pre-1):+.1f}%); "
      f"2020 Q4 average is not defined on a single perimeter (opening 2020 Q3 is pre-close)")
im = {r["quarter"]: fnum(r["im_asset_management_and_related_fees_value"]) for r in csv_rows}
print(f"5c  Eaton Vance step: IM fees 2021 Q1 {im['2021 Q1']:.0f} (one month of EV) vs 2021 Q2 {im['2021 Q2']:.0f} USD mn; "
      f"residual_IS 2021 Q1 {res_is['2021 Q1']:.0f} vs 2021 Q2 {res_is['2021 Q2']:.0f}")
print("    -> 2021 Q1 numerator is mixed; 2021 Q1 and 2020 Q4 are excluded from clean rate windows.")
pre = [rate_q[q] for q in avg if qidx(q) <= qidx("2020 Q3")]
post = [rate_q[q] for q in avg if qidx(q) >= qidx("2021 Q2")]
print(f"5d  quarterly rate (annualized bps), pre-E*TRADE 2014 Q3-2020 Q3 (n={len(pre)}): mean {statistics.fmean(pre)*4e4:.1f}, "
      f"sd {statistics.stdev(pre)*4e4:.1f}, CV {statistics.stdev(pre)/statistics.fmean(pre):.3f}")
print(f"5e  post-EV 2021 Q2-2024 Q2 (n={len(post)}): mean {statistics.fmean(post)*4e4:.1f}, "
      f"sd {statistics.stdev(post)*4e4:.1f}, CV {statistics.stdev(post)/statistics.fmean(post):.3f}")
for lab in ["2021 Q2", "2022 Q2", "2023 Q2", "2024 Q2"]:
    print(f"    {lab}: rate {annual_bps[lab]:.1f} bps annualized (reported WM fee rate {csv_by[lab]['wm_reported_fee_based_asset_fee_rate_value']} bps)")
print("    -> post-EV rate drifts down (fee compression visible in the reported bps too); a 4-quarter window lags that drift.")

print("\n=== 6. Clean rate windows and origin eligibility (origins 34-53 = 2017 Q2 - 2022 Q1) ===")
clean = {q: (q not in (ETRADE_QTR, EV_QTR)) for q in labs}
origins = [lab for lab in labels if "2017 Q2" <= lab <= "2022 Q1"]
assert len(origins) == 20
prim, fb = [], []
for o in origins:
    window = [qshift(o, -k) for k in range(3, -1, -1)]  # four quarters ending at the origin
    need_bal = all(q in avg for q in window)
    ok = need_bal and all(clean[q] for q in window)
    (prim if ok else fb).append(o)
print(f"6a  primary asset path (4 clean quarters, 5 balances): {len(prim)} origins: "
      f"{', '.join(o for o in prim if qidx(o) <= qidx('2020 Q3'))} (pre-E*TRADE block, {sum(1 for o in prim if qidx(o) <= qidx('2020 Q3'))}) "
      f"and {', '.join(o for o in prim if qidx(o) > qidx('2020 Q3'))}")
print(f"6b  fallback (window contains 2020 Q4 or 2021 Q1): {len(fb)} origins: {', '.join(fb)}")
print("6c  balances available at 2017 Q2 origin: 13 quarter-ends (2014 Q2-2017 Q2); the 4-quarter rule needs 5 - sparse history is not binding for training origins")

print("\n=== 7. Asset-rate ratio and scaling term, training origins (no outcomes used) ===")
r_o, scale_pct = {}, {}
for o in origins:
    window = [qshift(o, -k) for k in range(3, -1, -1)]
    if not all(q in avg and clean[q] for q in window):
        continue
    sum_res = sum(res_is[q] for q in window) / 1000
    sum_avg = sum(avg[q] for q in window)
    r_o[o] = sum_res / sum_avg                       # quarterly rate, ratio of sums
    mean_res = sum_res / 4
    mean_avg = sum_avg / 4
    cf = statistics.fmean([c888_q[q] / 1e6 for q in window])  # carry-forward level, USD bn (same unit as mean_res)
    scale_pct[o] = 100 * mean_res * (fba[o] / mean_avg - 1) / cf
vals = list(r_o.values())
print(f"7a  rate over primary origins: annualized bps min {min(vals)*4e4:.1f}, max {max(vals)*4e4:.1f}; "
      f"CV across origins {statistics.stdev(vals)/statistics.fmean(vals):.3f}")
sc = list(scale_pct.values())
print(f"7b  asset-scaling term D - carry-forward, as % of carry-forward C888: min {min(sc):+.2f}%, max {max(sc):+.2f}%, "
      f"mean abs {statistics.fmean(abs(x) for x in sc):.2f}% (n={len(sc)} primary origins)")
print("    -> In primary origins D = carry-forward + mean residual x (FBA_o / mean window average - 1). The mechanism is a level rescaling.")
print("7c  per primary origin: origin | rate annualized bps | FBA_o / mean window average - 1 (%) | scaling term as % of carry-forward C888")
for o in scale_pct:
    window = [qshift(o, -k) for k in range(3, -1, -1)]
    mean_avg = sum(avg[q] for q in window) / 4
    print(f"    {o} | {r_o[o]*4e4:6.1f} | {100*(fba[o]/mean_avg-1):+6.2f} | {scale_pct[o]:+6.2f}")

print("\n=== 8. IB part: seasonality and persistence (IS segment IB, USD mn) ===")
full_years = [str(y) for y in range(2014, 2024)]
idx_by_q = {1: [], 2: [], 3: [], 4: []}
for y in full_years:
    vals_y = [isib[f"{y} Q{k}"] for k in range(1, 5)]
    m = statistics.fmean(vals_y)
    for k in range(1, 5):
        idx_by_q[k].append(isib[f"{y} Q{k}"] / m)
seas = {k: statistics.fmean(v) for k, v in idx_by_q.items()}
print("8a  seasonal index by quarter-of-year (mean of IB_q / annual mean, 2014-2023): " +
      ", ".join(f"Q{k} {seas[k]:.3f}" for k in range(1, 5)) + f"; max deviation from 1 = {max(abs(v-1) for v in seas.values()):.3f}")
series = [isib[q] for q in labs]
print("8b  autocorrelation of IB level, 2014 Q1-2024 Q2: " + ", ".join(f"lag{l} {acf(series, l):.2f}" for l in range(1, 5)))
print("    -> Trailing 4-quarter mean contains each quarter-of-year once, so it is seasonally neutral; a same-quarter mean would need 4-year history per target quarter.")

print("\n=== 9. SEC filing lags (filing_date minus report_period, calendar days) ===")
lags = []
for r in csv_rows:
    if r["filing_date"] and r["report_period"]:
        lags.append((r["quarter"], (date.fromisoformat(r["filing_date"]) - date.fromisoformat(r["report_period"])).days))
q4 = [d for q, d in lags if q.endswith("Q4")]
non4 = [d for q, d in lags if not q.endswith("Q4")]
print(f"9a  Q1-Q3 10-Q (n={len(non4)}): median {statistics.median(non4)}, max {max(non4)}")
print(f"9b  Q4 10-K (n={len(q4)}): median {statistics.median(q4)}, max {max(q4)}")
print("    -> Origin-quarter SEC values (incl. Q4 derived from 10-K) can be filed up to ~2 months after the quarter end; the replay convention must be stated.")

table = []
for q in labs:
    table.append({"quarter": q, "NIR_USD_mn": round(nir_q[q] / 1000, 3), "C888_USD_mn": round(c888_q[q] / 1000, 3),
                  "IS_IB_USD_mn": isib[q], "residual_IS_USD_mn": res_is[q],
                  "rest_of_NIR_USD_mn": round(rest[q], 3), "WM_FBA_USD_bn": fba[q],
                  "avg_FBA_USD_bn": avg.get(q, ""),
                  "annual_bps_residual_over_avgFBA": round(annual_bps[q], 3) if q in annual_bps else "",
                  "WM_AM_USD_mn": csv_by[q]["wm_asset_management_revenue_value"],
                  "IM_fees_USD_mn": csv_by[q]["im_asset_management_and_related_fees_value"],
                  "clean_rate_quarter": clean[q]})
with open(OUT / "descriptive_quarterly_table.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(table[0].keys()))
    w.writeheader()
    w.writerows(table)
print(f"\nWrote {OUT / 'descriptive_quarterly_table.csv'} ({len(table)} training quarters, 2014 Q1-2024 Q2)")
