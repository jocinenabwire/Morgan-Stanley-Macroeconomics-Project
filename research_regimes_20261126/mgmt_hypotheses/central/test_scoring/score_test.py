"""Scoring step (brief section 3). Run ONLY after build_test_forecasts.py wrote prediction_manifest.json.

Verifies every forecast export hash and the adapter code hash against the sealed manifest before the
outcome join, then joins once by target-quarter key. Writes only inside central/test_scoring/.
Label on every export: descriptive - test period previously used for F; no promotion possible.
"""
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path("/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project")
OUTCOME = REPO / "data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv"
LABEL = "descriptive — test period previously used for F; no promotion possible"
TITLE = "Previously used historical test, 2024 Q3–2026 Q3 (descriptive)"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- 1. verify sealed forecasts before outcome join
MAN = json.load(open(HERE / "prediction_manifest.json"))
for name, digest in MAN["forecasts_sha256"].items():
    assert sha256(HERE / name) == digest, ("forecast hash changed after sealing", name)
assert sha256(HERE / "build_test_forecasts.py") == MAN["adapter_code_sha256"], "adapter code changed"
assert MAN["outcome_file_opened"] is False

# ---------------------------------------------------------------- 2. the single outcome join
OUT_SHA = sha256(OUTCOME)
OUT_READ_UTC = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
raw = read_csv(OUTCOME)
DATE_TO_LABEL = {"2024-09-30": "2024 Q3", "2024-12-31": "2024 Q4", "2025-03-31": "2025 Q1", "2025-06-30": "2025 Q2",
                 "2025-09-30": "2025 Q3", "2025-12-31": "2025 Q4", "2026-03-31": "2026 Q1", "2026-06-30": "2026 Q2",
                 "2026-09-30": "2026 Q3"}
ACT = {}
for r in raw:
    lab = DATE_TO_LABEL[r["Date"]]
    assert lab not in ACT, "duplicate target key"
    ii = float(r["Total interest income"]) / 1e6
    ie = float(r["Total interest expense"]) / 1e6
    nir = float(r["Total noninterest income"]) / 1e6
    nie = float(r["Total noninterest expense"]) / 1e6
    nii = ii - ie
    ppnr = nii + nir - nie
    assert abs(nii - float(r["Net interest income"]) / 1e6) < 1e-9
    assert abs(ppnr - float(r["PPNR"]) / 1e6) < 1e-9, ("PPNR identity", lab)
    ACT[lab] = dict(II=ii, IE=ie, NIR=nir, NIE=nie, NII=nii, PPNR=ppnr)
TARGETS = ["2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4", "2026 Q1", "2026 Q2", "2026 Q3"]
assert sorted(ACT, key=TARGETS.index) == TARGETS

FC_H = {r["target"]: r for r in read_csv(HERE / "forecast_hcomp_path.csv")}
FC_N = {r["target"]: r for r in read_csv(HERE / "forecast_hnii_h4.csv")}
FC_I = {r["target"]: r for r in read_csv(HERE / "forecast_hib_eve.csv")}


def f(x):
    return float(x) if x not in ("", None) else None


def stats(pairs):
    """pairs: list of (forecast, actual). Equal target weight. Errors are forecast minus actual."""
    n = len(pairs)
    err = [p - a for p, a in pairs]
    ape = [abs(p - a) / abs(a) for p, a in pairs if a != 0]
    return dict(n=n, MAE=sum(abs(e) for e in err) / n, bias=sum(err) / n, SSE=sum(e * e for e in err),
                MAPE_pct=(100 * sum(ape) / len(ape)) if ape else None, MAPE_nonzero_denominators=len(ape))


def r2_vs(sse_cand, sse_ref):
    if sse_ref == 0:
        return None
    return 1 - sse_cand / sse_ref


# ---------------------------------------------------------------- 3. H-COMP Q path (nine targets)
rows_path, summary_path = [], []
cum_f = cum_a = cum_F = cum_RL = cum_SR = 0.0
for lead, t in enumerate(TARGETS, start=1):
    fc = FC_H[t]
    a = ACT[t]["PPNR"]
    cand, F, RL, SR = f(fc["candidate_PPNR"]), f(fc["noclaim_PPNR"]), f(fc["RL_PPNR"]), f(fc["SR_PPNR"])
    cum_f += cand; cum_a += a; cum_F += F; cum_RL += RL; cum_SR += SR
    rows_path.append(dict(
        label=LABEL, lead=lead, target=t, actual_PPNR_bn=a, candidate_PPNR_bn=cand, noclaim_twin_F_PPNR_bn=F,
        RL_PPNR_bn=RL, SR_PPNR_bn=SR, SR_quarter=fc["SR_quarter"],
        err_candidate=cand - a, err_twin_F=F - a, err_RL=RL - a, err_SR=SR - a,
        abs_err_candidate=abs(cand - a), abs_err_twin_F=abs(F - a), abs_err_RL=abs(RL - a), abs_err_SR=abs(SR - a),
        APE_candidate_pct=100 * abs(cand - a) / abs(a), APE_twin_F_pct=100 * abs(F - a) / abs(a),
        APE_RL_pct=100 * abs(RL - a) / abs(a), APE_SR_pct=100 * abs(SR - a) / abs(a),
        cum_actual_PPNR_bn=cum_a, cum_candidate_PPNR_bn=cum_f, cum_error_candidate=cum_f - cum_a,
        cum_error_twin_F=cum_F - cum_a, cum_error_RL=cum_RL - cum_a, cum_error_SR=cum_SR - cum_a,
        candidate_minus_twin_PPNR_bn=cand - F, claim_revision_zero=abs(cand - F) < 1e-12))

act =[r["actual_PPNR_bn"] for r in rows_path]
series = dict(candidate=[r["candidate_PPNR_bn"] for r in rows_path],
              twin_F=[r["noclaim_twin_F_PPNR_bn"] for r in rows_path],
              RL=[r["RL_PPNR_bn"] for r in rows_path],
              SR=[r["SR_PPNR_bn"] for r in rows_path])
ST = {k: stats(list(zip(v, act))) for k, v in series.items()}
SSE_RL = ST["RL"]["SSE"]
for k in series:
    summary_path.append(dict(label=LABEL, class_="H-COMP Q path PPNR (9 targets)", series=k, **{
        kk: vv for kk, vv in ST[k].items() if kk != "SSE"}, SSE=ST[k]["SSE"],
        R2_vs_RL=r2_vs(ST[k]["SSE"], SSE_RL)))
# paired comparisons on the same nine targets
paired_path = []
for comp in ("twin_F", "SR", "RL"):
    d_mae = ST["candidate"]["MAE"] - ST[comp]["MAE"]
    wins = sum(1 for c, b, a in zip(series["candidate"], series[comp], act) if abs(c - a) < abs(b - a))
    paired_path.append(dict(label=LABEL, comparison=f"candidate vs {comp}", n=9,
                            MAE_difference_candidate_minus_comparator=d_mae, R2_candidate_vs_comparator=r2_vs(
                                ST["candidate"]["SSE"], ST[comp]["SSE"]),
                            candidate_closer_quarters=wins, comparator_closer_quarters=sum(
                                1 for c, b, a in zip(series["candidate"], series[comp], act) if abs(b - a) < abs(c - a)),
                            ties=sum(1 for c, b, a in zip(series["candidate"], series[comp], act) if abs(b - a) == abs(c - a))))
small = [t for t in TARGETS if abs(ACT[t]["PPNR"]) < 0.5]
sens = dict(cases_abs_PPNR_below_0_5bn=len(small), MAPE_all_pct=ST["candidate"]["MAPE_pct"],
            MAPE_without_small_cases_pct=ST["candidate"]["MAPE_pct"] if not small else None)
cum_summary = dict(actual_cum_9q_bn=sum(act), candidate_cum_9q_bn=sum(series["candidate"]),
                   twin_F_cum_9q_bn=sum(series["twin_F"]), RL_cum_9q_bn=sum(series["RL"]),
                   SR_cum_9q_bn=sum(series["SR"]))

# ---------------------------------------------------------------- 4. H-NII h4 (NII on four scheduled targets)
nii_rows = []
nii_pairs = {"admitted_candidate_B": [], "RL": [], "SR": [], "twin_noclaim_B": []}
nii_missing = []
for t, fc in FC_N.items():
    a = ACT[t]["NII"]
    if fc["status"].startswith("forecast"):
        cand = f(fc["candidate_NII_admitted"]); nc = f(fc["noclaim_NII_admitted"])
        RL = f(fc["B_NII"]); SR = f(fc["SR_NII"])
        nii_pairs["admitted_candidate_B"].append((cand, a)); nii_pairs["RL"].append((RL, a))
        nii_pairs["SR"].append((SR, a)); nii_pairs["twin_noclaim_B"].append((nc, a))
        asrun = f(fc["candidate_NII_asrun_custody"])
    else:
        cand = nc = RL = SR = asrun = None
        nii_missing.append(t)
    nii_rows.append(dict(label=LABEL, target=t, origin=fc["origin"], status=fc["status"], actual_NII_bn=a,
                         admitted_candidate_NII_bn=cand, twin_NII_bn=nc, RL_NII_bn=RL, SR_NII_bn=SR,
                         err_candidate=(cand - a) if cand is not None else "",
                         err_RL=(RL - a) if RL is not None else "",
                         asrun_custody_NII_bn_NOT_ADMITTED=asrun if asrun is not None else "",
                         asrun_custody_err_NOT_ADMITTED=(asrun - a) if asrun is not None else "",
                         reason=fc["reason"]))
nii_summary = []
for k, pr in nii_pairs.items():
    if not pr:
        continue
    s = stats(pr)
    nii_summary.append(dict(label=LABEL, class_="H-NII h4 NII (4 of 9 scheduled targets scored)", series=k,
                            n=s["n"], MAE=s["MAE"], MAPE_pct=s["MAPE_pct"],
                            MAPE_nonzero_denominators=s["MAPE_nonzero_denominators"], bias=s["bias"],
                            R2_vs_RL=r2_vs(s["SSE"], stats(nii_pairs["RL"])["SSE"])))
nii_ident = all(abs(c - r) < 1e-12 for (c, _), (r, _) in zip(nii_pairs["admitted_candidate_B"], nii_pairs["RL"]))
# PPNR: only one matched F key (origin 2024 Q2, target 2025 Q2)
fc_p = FC_N["2025 Q2"]
ppnr_one = dict(label=LABEL, target="2025 Q2", n=1, actual_PPNR_bn=ACT["2025 Q2"]["PPNR"],
                candidate_F_PPNR_bn=f(fc_p["candidate_PPNR_admitted"]), twin_F_PPNR_bn=f(fc_p["noclaim_PPNR"]),
                RL_PPNR_bn=f(fc_p["RL_PPNR"]), SR_PPNR_bn=f(fc_p["SR_PPNR"]),
                err_candidate=f(fc_p["candidate_PPNR_admitted"]) - ACT["2025 Q2"]["PPNR"],
                err_RL=f(fc_p["RL_PPNR"]) - ACT["2025 Q2"]["PPNR"],
                note="single matched key; point comparison only, no conclusion drawn")

# ---------------------------------------------------------------- 5. H-IB EVE (no admitted actual)
ib_rows = []
for t in ["2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4", "2026 Q1", "2026 Q2", "2026 Q3"]:
    fc = FC_I[t]
    ib_rows.append(dict(label=LABEL, target=t, status=fc["status"], candidate_IS_bn=f(fc["candidate_IS"]) if fc["candidate_IS"] else "",
                        noclaim_IS_bn=f(fc["noclaim_IS"]) if fc["noclaim_IS"] else "",
                        RL_IS_bn=f(fc["RL_IS"]) if fc["RL_IS"] else "", SR_IS_bn=f(fc["SR_IS"]) if fc.get("SR_IS") else "",
                        actual_IS_IB_bn="NOT SUPPLIED", scored="no",
                        reason=("no SEC IS IB actual in the outcome file (it contains Y-9C components only) and no "
                                "custodian SEC actual was supplied" if fc["status"] == "forecast" else fc["reason"])))

# ---------------------------------------------------------------- 6. write exports
def write(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(r)


write(HERE / "score_hcomp_path_per_lead.csv", rows_path)
write(HERE / "score_hcomp_path_summary.csv", summary_path)
write(HERE / "score_hcomp_path_paired.csv", paired_path)
write(HERE / "score_hnii_h4_per_target.csv", nii_rows)
write(HERE / "score_hnii_h4_summary.csv", nii_summary)
write(HERE / "score_hnii_h4_ppnr_single_key.csv", [ppnr_one])
write(HERE / "score_hib_eve_per_target.csv", ib_rows)
json.dump(dict(label=LABEL, outcome_file=str(OUTCOME.relative_to(REPO)), outcome_sha256=OUT_SHA,
               outcome_read_utc=OUT_READ_UTC, outcome_columns=list(raw[0].keys()),
               outcome_units="file in USD thousands; scored in USD bn (/1e6)",
               forecast_manifest_freeze_utc=MAN["prediction_freeze_utc"],
               forecast_hashes_verified=MAN["forecasts_sha256"], adapter_code_sha256=MAN["adapter_code_sha256"],
               hcomp_cumulative=cum_summary, hcomp_small_PPNR_sensitivity=sens,
               hnii_missing_targets=nii_missing, hnii_admitted_equals_RL=nii_ident,
               hib_scored_cells=0, hib_forecast_cells=sum(1 for r in ib_rows if r["status"] == "forecast")),
          open(HERE / "score_outcome_evidence_manifest.json", "w"), indent=2, default=str)

# compact printout for the report writer
print(json.dumps(dict(path_summary={k: {kk: (round(vv, 6) if isinstance(vv, float) else vv) for kk, vv in ST[k].items()}
                                    for k in ST}, R2_vs_RL={r["series"]: (None if r["R2_vs_RL"] is None else round(r["R2_vs_RL"], 6))
                                                           for r in summary_path}, paired=paired_path,
                      sens=sens, cum=cum_summary, nii=nii_summary, nii_ident=nii_ident, ppnr_one=ppnr_one),
                 indent=1, default=str))
for r in rows_path:
    print(r["lead"], r["target"], "act=%.3f cand=%.3f F=%.3f RL=%.3f SR=%.3f | err cand=%+.3f F=%+.3f RL=%+.3f SR=%+.3f | APE cand=%.1f%%"
          % (r["actual_PPNR_bn"], r["candidate_PPNR_bn"], r["noclaim_twin_F_PPNR_bn"], r["RL_PPNR_bn"], r["SR_PPNR_bn"],
             r["err_candidate"], r["err_twin_F"], r["err_RL"], r["err_SR"], r["APE_candidate_pct"]))
for r in nii_rows:
    print("NII", r["target"], r["status"], "act=%.3f" % r["actual_NII_bn"], "cand=", r["admitted_candidate_NII_bn"],
          "asrun(not admitted)=", r["asrun_custody_NII_bn_NOT_ADMITTED"])
