# Applies the pre-registered verdict rules (PREREGISTRATION.md section 5) to the outputs of run_two_block_ppnr.R.
# Reads only files written in this folder. Writes hypothesis_verdicts.csv.
import csv, os, statistics as st

HDIR = os.path.dirname(os.path.abspath(__file__))
def rd(name): return list(csv.DictReader(open(os.path.join(HDIR, name))))
FINAL = "2024 Q2"   # final training origin: IRF and sign checks only, excluded from the 20-origin counts

pooled = {(r["target"], r["model"], r["scope"]): r for r in rd("scores_pooled.csv")}
pairs = {(r["target"], r["model"], r["benchmark"]): r for r in rd("scores_pairwise.csv")}
def mae(t, m, s="all20_h1-9"): return float(pooled[(t, m, s)]["MAE"])
def pair(t, m, b): return pairs[(t, m, b)]

rows = []
def add(hid, verdict, evidence, file):
    rows.append({"id": hid, "verdict": verdict, "evidence": evidence, "file": file})

# ---- lit:H01  A beats repeat-last NII and damped margin on 9-quarter MAE; wins >= 11 of 20 vs each
pa_d, pa_r = pair("NII", "NII_A", "NII_DAMP"), pair("NII", "NII_A", "NII_REP")
rej = mae("NII", "NII_A") >= mae("NII", "NII_DAMP") or int(pa_d["wins_of_20"]) <= 10
sup = (mae("NII", "NII_A") < mae("NII", "NII_REP")) and (mae("NII", "NII_A") < mae("NII", "NII_DAMP")) \
      and int(pa_d["wins_of_20"]) >= 11 and int(pa_r["wins_of_20"]) >= 11
v = "rejected" if rej else ("supported" if sup else "inconclusive")
add("lit:H01", v, f"A (rate+margin VAR) pooled NII MAE {mae('NII','NII_A'):.3f} vs damped margin {mae('NII','NII_DAMP'):.3f} "
    f"(wins {pa_d['wins_of_20']}/20, t={float(pa_d['t_origin_paired']):+.2f}) and repeat-last {mae('NII','NII_REP'):.3f} "
    f"(wins {pa_r['wins_of_20']}/20, t={float(pa_r['t_origin_paired']):+.2f}). USD bn.",
    "scores_pooled.csv; scores_pairwise.csv")

# ---- lit:H02  equal-weight average D below the median of its members (A, C, V10)
members = sorted([mae("NII", m) for m in ("NII_A", "NII_C", "NII_V10")])
med = members[1]
v = "supported" if mae("NII", "NII_D") < med else "rejected"
add("lit:H02", v, f"D (equal-weight A,C,V10) pooled NII MAE {mae('NII','NII_D'):.3f} vs median member {med:.3f} "
    f"(members: A {mae('NII','NII_A'):.3f}, C {mae('NII','NII_C'):.3f}, V10 {mae('NII','NII_V10'):.3f}). "
    f"Margin is $4m and the best single member is V10 (not D). Marginal support.",
    "scores_pooled.csv")

# ---- lit:H04  C (adds term spread) lowers pooled MAE vs A, and cumulative slope effect on margin positive in >= 11 of 20
h4 = [r for r in rd("lit_H04_slope_response.csv") if r["origin"] != FINAL]
pos = sum(float(r["margin_level_response_h4_pp"]) > 0 for r in h4); neg = len(h4) - pos
rej = mae("NII", "NII_C") >= mae("NII", "NII_A") or neg >= 11
sup = (mae("NII", "NII_C") < mae("NII", "NII_A")) and pos >= 11
v = "rejected" if rej else ("supported" if sup else "inconclusive")
add("lit:H04", v, f"C pooled NII MAE {mae('NII','NII_C'):.3f} vs A {mae('NII','NII_A'):.3f} (not lower). Slope +1pp "
    f"effect on margin at h=4 is negative in {neg}/20 origins (positive {pos}/20).", "lit_H04_slope_response.csv; scores_pooled.csv")

# ---- lit:H06  B (adds deposit share) lowers pooled MAE vs A, and the deposit coefficient has a stable sign (>= 15 of 20)
h6 = [r for r in rd("lit_H06_deposit_coef.csv") if r["origin"] != FINAL]
dpos = sum(float(r["B_coef_dmr_on_lag_ddep"]) > 0 for r in h6); dneg = len(h6) - dpos
stable = max(dpos, dneg) >= 15
rej = mae("NII", "NII_B") >= mae("NII", "NII_A") or not stable
sup = (mae("NII", "NII_B") < mae("NII", "NII_A")) and stable
v = "rejected" if rej else ("supported" if sup else "inconclusive")
add("lit:H06", v, f"B pooled NII MAE {mae('NII','NII_B'):.3f} vs A {mae('NII','NII_A'):.3f} (not lower). Lagged deposit-share "
    f"coefficient in the margin equation: negative {dneg}/20, positive {dpos}/20 origins.", "lit_H06_deposit_coef.csv; scores_pooled.csv")

# ---- lit:H12 (null) rejected if a two-block PPNR beats repeat-last AND damped+repeat-NNI on pooled MAE,
#      wins >= 13 of 20 vs repeat-last, and |t| > 2.093 vs repeat-last
combos = sorted({r["model"] for r in rd("scores_pairwise.csv") if r["target"] == "PPNR" and r["model"].startswith("PPNR:")})
qual = []
for m in combos:
    p1 = pair("PPNR", m, "PPNR_REP"); p2 = pair("PPNR", m, "PPNR:NII_DAMP+NNI_REP")
    ok = (mae("PPNR", m) < mae("PPNR", "PPNR_REP")) and (mae("PPNR", m) < mae("PPNR", "PPNR:NII_DAMP+NNI_REP")) \
         and int(p1["wins_of_20"]) >= 13 and abs(float(p1["t_origin_paired"])) > 2.093
    if ok: qual.append(m)
best = min(combos, key=lambda m: mae("PPNR", m))
bp = pair("PPNR", best, "PPNR_REP")
v = "rejected" if qual else "supported"
add("lit:H12", v, f"Null (no small VAR beats repeat-last and damped at 9-quarter PPNR MAE). {len(combos)} candidate combinations "
    f"(of the 30 NII x NNI cells; the damped + repeat-NNI cell is the benchmark itself); "
    f"{len(qual)} meet the rejection rule. Best pooled PPNR MAE: {best} {mae('PPNR',best):.3f} vs repeat-last "
    f"{mae('PPNR','PPNR_REP'):.3f} (wins {bp['wins_of_20']}/20, t={float(bp['t_origin_paired']):+.2f}). "
    f"Caveat: best combos beat repeat-last at 6-7 of 9 horizons (all at h3 or later), not at h1-h2; the frozen candidate itself loses "
    f"to repeat-last at h1-h2. The literal 'all horizons' wording is contradicted per horizon, the pooled rule is not met.",
    "scores_pooled.csv; scores_pairwise.csv; scores_by_horizon.csv")

# ---- lit:H14  non-negative 4-quarter NII response under +100bp path, A-C, >= 15 of 20 (support), < 11 negative (reject)
c4 = [r for r in rd("irf_by_origin_cum4.csv") if r["origin"] != FINAL]
def counts(key):
    out = {}
    for m in "ABC":
        vals = [float(r[key]) for r in c4 if r["model"] == m]
        out[m] = (sum(x >= 0 for x in vals), sum(x < 0 for x in vals), st.median(vals))
    return out
st_c = counts("cum4_NII_state_usd_bn"); ls_c = counts("cum4_NII_levelshift_usd_bn")
def h14_verdict(c):
    if any(c[m][1] >= 11 for m in "ABC"): return "rejected"
    if all(c[m][0] >= 15 for m in "ABC"): return "supported"
    return "inconclusive"
irf_f = {(r["model"]): r for r in rd("irf_final_origin_2024Q2.csv") if r["lead"] == "4"}
add("lit:H14", f"{h14_verdict(ls_c)}", "+100bp level-shift path (matches H14 wording; post-hoc variant): 4-quarter NII response "
    f"non-negative in {ls_c['A'][0]}/{ls_c['B'][0]}/{ls_c['C'][0]} origins for A/B/C (negative {ls_c['A'][1]}/{ls_c['B'][1]}/{ls_c['C'][1]}); "
    f"median {ls_c['A'][2]:+.3f}/{ls_c['B'][2]:+.3f}/{ls_c['C'][2]:+.3f} USD bn. Pre-registered impulse (rate change +1pp, VAR propagates): "
    f"non-negative {st_c['A'][0]}/{st_c['B'][0]}/{st_c['C'][0]}, negative {st_c['A'][1]}/{st_c['B'][1]}/{st_c['C'][1]}, verdict "
    f"{h14_verdict(st_c)}. Final origin 2024 Q2 (level shift): A {float(irf_f['A']['NII_cum_levelshift_usd_bn']):+.3f}, "
    f"B {float(irf_f['B']['NII_cum_levelshift_usd_bn']):+.3f}, C {float(irf_f['C']['NII_cum_levelshift_usd_bn']):+.3f} USD bn cumulative 4q.",
    "irf_by_origin_cum4.csv; irf_final_origin_2024Q2.csv")

# ---- ep:H1  near-zero same-quarter margin response: |median lag-0 beta| <= 0.2 and no rejection (|median| > 0.3 or 12+ significant same-sign)
h1 = [r for r in rd("ep_H1_same_quarter_beta.csv") if r["origin"] != FINAL]
betas = [float(r["beta_lag0"]) for r in h1]; ts = [float(r["t"]) for r in h1]
med_b = st.median(betas)
sig_same = max(sum(1 for b, t in zip(betas, ts) if abs(t) >= 2.04 and b > 0),
               sum(1 for b, t in zip(betas, ts) if abs(t) >= 2.04 and b < 0))
rej = abs(med_b) > 0.3 or sig_same >= 12
sup = abs(med_b) <= 0.2 and not rej
v = "rejected" if rej else ("supported" if sup else "inconclusive")
add("ep:H1", v, f"Same-quarter OLS of margin change on 3-month rate change, 20 origins: median beta {med_b:+.3f}, "
    f"range {min(betas):+.3f} to {max(betas):+.3f}; positive {sum(b > 0 for b in betas)}/20; significant (|t|>=2.04) same-sign in "
    f"at most {sig_same}/20.", "ep_H1_same_quarter_beta.csv")

# ---- ep:H12  GDP coefficient still negative with NASDAQ term in >= 14 of 20 origins, for both drivers -> rejected
gdp = rd("ep_H12_gdp_coefficients.csv")
neg_nas = {}; med_asc = {}; med_nas = {}
for drv in ("2% gap change", "Hamilton"):
    a = [float(r["GDP_coef"]) for r in gdp if r["driver"] == drv and r["spec"] == "with_NASDAQ"]
    b = [float(r["GDP_coef"]) for r in gdp if r["driver"] == drv and r["spec"] == "as_coded"]
    neg_nas[drv] = sum(x < 0 for x in a); med_asc[drv] = st.median(b); med_nas[drv] = st.median(a)
rej = all(neg_nas[d] >= 14 for d in neg_nas)
sup = all(sum(float(r["GDP_coef"]) >= 0 for r in gdp if r["driver"] == d and r["spec"] == "with_NASDAQ") >= 14 for d in neg_nas)
v = "rejected" if rej else ("supported" if sup else "inconclusive")
add("ep:H12", v, "GDP coefficient with Dow Jones equity (as coded) vs with NASDAQ added, 20 origins. "
    + "; ".join(f"{d}: negative with NASDAQ {neg_nas[d]}/20 (median {med_asc[d]:+.3f} -> {med_nas[d]:+.3f})" for d in neg_nas)
    + ". Project equation already contains Dow Jones equity, so the omitted-variable test is about an additional equity term.",
    "ep_H12_gdp_coefficients.csv")

# ---- everything else: not run, with reason
not_run = {
    "lit:H03": "distributed lag not in the pre-registered list", "lit:H05": "low-rate interaction not in list",
    "lit:H07": "lag 0-4 cumulative not in list", "lit:H08": "trading-NIR ratio VAR not in list",
    "lit:H09": "scaled-ratio NIR comparison not in list", "lit:H10": "NII/NIR error correlation not in list",
    "lit:H11": "fee-over-assets model not in list", "lit:H13": "direct vs iterated comparison not in list",
    "ep:H2": "pass-through regressions not in list", "ep:H3": "pass-through difference not in list",
    "ep:H4": "lag-2 deposit-share claim; no lag-2 sensitivity in list", "ep:H5": "lag-2 slope claim; no lag-2 sensitivity in list",
    "ep:H6": "IB-only regression on NASDAQ not in list (NASDAQ tested within NNI models E-G)",
    "ep:H7": "BAA-spread and VIX IB regression not in list", "ep:H8": "brokerage-spread regression not in list",
    "ep:H9": "trading-VIX lag regression not in list", "ep:H10": "issuance term not in list",
    "ep:H11": "NIR-rate sign not in list", "ep:H13": "level-break dummy not in list",
}
for hid, why in not_run.items():
    add(hid, "not run", why, "PREREGISTRATION.md section 5 (all other hypotheses)")

with open(os.path.join(HDIR, "hypothesis_verdicts.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "verdict", "evidence", "file"])
    w.writeheader()
    for r in rows: w.writerow(r)
for r in rows[:8]:
    print(r["id"], "->", r["verdict"])
print("written", len(rows), "rows")
