"""Score once (test_scoring_v2). Descriptive. Label: descriptive — test period previously used for F; no promotion possible.

Run: python3 -I score_test_v2.py   (standard library only)

Order of operations (enforced in code):
  1. Verify every v2 forecast/ledger file against prediction_manifest_v2.json (frozen before any outcome read).
  2. Verify the outcome file's sha256 against the value recorded in run 1 (hash only, before opening).
  3. Read the outcome file once; read MS SEC IS IB actuals from fee_bridge_inputs_quarterly.csv (2024 Q3..2026 Q3).
  4. Join by typed target-quarter keys, assert uniqueness, origin/lead, forecast hash; compute errors.
Errors are forecast minus actual (USD bn). MAPE uses exact nonzero denominators only.
"""
import csv
import datetime as dt
import hashlib
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CENTRAL = HERE.parent
MH = CENTRAL.parent
RR = MH.parent
MROOT = RR.parent

LABEL = "descriptive — test period previously used for F; no promotion possible"
TITLE = "Previously used historical test, 2024 Q3–2026 Q3 (descriptive)"
OUTCOME = MROOT / "handoff/final_evaluation/test_y9c_outcomes_2024Q3_2026Q3.csv"
OUTCOME_SHA_RUN1 = "83ecbe70d8616baca5a117dc4cddece769bcedd8f744e4814d969be7c1159be8"
FEE = RR / "fee_bridge_data/fee_bridge_inputs_quarterly.csv"
TARGETS = ["2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4", "2026 Q1", "2026 Q2", "2026 Q3"]
TARGET_DATES = ["2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31",
                "2026-03-31", "2026-06-30", "2026-09-30"]
FORBIDDEN_FOR_FREEZE = ()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def qkey(s):
    m = re.match(r"^\s*\"?(\d{4})\s*-?\s*Q?([1-4])?", s)
    return m


# ------------------------------------------------------------------ 1. verify frozen forecasts
MAN = json.load(open(HERE / "prediction_manifest_v2.json"))
assert MAN["outcome_file_opened"] is False
for name, digest in MAN["outputs_sha256"].items():
    assert sha256(HERE / name) == digest, ("forecast changed after freeze", name)
assert sha256(HERE / MAN["adapter"].split("/")[-1]) == MAN["adapter_code_sha256"]
FREEZE_UTC = MAN["prediction_freeze_utc"]

# ------------------------------------------------------------------ 2. outcome file hash (before opening)
assert sha256(OUTCOME) == OUTCOME_SHA_RUN1, "outcome file hash differs from run 1"
OUTCOME_READ_UTC = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

# ------------------------------------------------------------------ 3. read outcomes and IS IB actuals (once)
out_rows = read_csv(OUTCOME)
assert list(out_rows[0].keys()) == ["Date", "Total interest income", "Total interest expense",
                                    "Total noninterest income", "Total noninterest expense",
                                    "Net interest income", "PPNR"]
ACT_NII, ACT_PPNR = {}, {}
for r in out_rows:
    q = TARGETS[TARGET_DATES.index(r["Date"])] if r["Date"] in TARGET_DATES else None
    if q is None:
        continue
    assert q not in ACT_NII, ("duplicate target", q)
    ACT_NII[q] = float(r["Net interest income"]) / 1e6
    ACT_PPNR[q] = float(r["PPNR"]) / 1e6
    assert abs(float(r["Total interest income"]) - float(r["Total interest expense"]) - float(r["Net interest income"])) < 1.0
assert set(ACT_NII) == set(TARGETS)

ACT_IS, ACT_LEDGER = {}, []
for r in read_csv(FEE):
    q = r["quarter"].strip()
    if q not in TARGETS:
        continue
    assert r["after_2024Q2"] == "TRUE"
    ib = float(r["is_investment_banking_revenue_value"]) / 1000.0
    comp = (float(r["is_advisory_revenue_value"]) + float(r["is_equity_underwriting_revenue_value"])
            + float(r["is_fixed_income_underwriting_revenue_value"])) / 1000.0
    assert abs(comp - ib) < 1e-9
    ACT_IS[q] = ib
    ACT_LEDGER.append(dict(quarter=q, actual_IS_IB_bn=ib, filing_date=r["filing_date"],
                           accession=r["filing_accession"], document=r["is_investment_banking_revenue_document_type"],
                           source_url=r["is_investment_banking_revenue_source_url"],
                           label=LABEL))
assert set(ACT_IS) == set(TARGETS), sorted(set(TARGETS) - set(ACT_IS))
ACT_LEDGER.sort(key=lambda d: TARGETS.index(d["quarter"]))
with open(HERE / "input_ledger_ms_is_ib_actuals_v2.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(ACT_LEDGER[0].keys()))
    w.writeheader()
    for d in ACT_LEDGER:
        w.writerow(d)


# ------------------------------------------------------------------ helpers
def fmt(x, nd=3):
    return "" if x is None else ("%.*f" % (nd, x))


def mae(errs):
    return sum(abs(e) for e in errs) / len(errs)


def mape(pairs):
    """pairs: (err, actual). Exact nonzero denominators only. Returns (value_pct or None, count)."""
    vals = [abs(e) / abs(a) for e, a in pairs if a != 0]
    return (100.0 * sum(vals) / len(vals) if vals else None), len(vals)


def sse(errs):
    return sum(e * e for e in errs)


def r2_vs(cand_errs, ref_errs):
    """R^2 = 1 - SSE(candidate) / SSE(reference). Undefined if the reference SSE is zero."""
    s_ref = sse(ref_errs)
    if s_ref == 0:
        return None
    return 1.0 - sse(cand_errs) / s_ref


def summarise(name, rows, cand_key, rl_key="RL"):
    """rows: list of dicts with 'actual' and series keys. Returns a dict summary for one series on the shared intersection."""
    errs = [r[cand_key] - r["actual"] for r in rows]
    m, nden = mape([(r[cand_key] - r["actual"], r["actual"]) for r in rows])
    return dict(series=name, n=len(rows), MAE_bn=mae(errs), MAPE_pct=m, MAPE_nonzero_denoms=nden,
                bias_bn=sum(errs) / len(errs), SSE=sse(errs))


def paired(rows, cand, ref):
    ce = [r[cand] - r["actual"] for r in rows]
    re_ = [r[ref] - r["actual"] for r in rows]
    closer = sum(1 for a, b in zip(ce, re_) if abs(a) < abs(b))
    farther = sum(1 for a, b in zip(ce, re_) if abs(a) > abs(b))
    return dict(candidate=cand, comparator=ref, n=len(rows), dMAE_bn=mae(ce) - mae(re_),
                R2_candidate_vs_comparator=r2_vs(ce, re_), candidate_closer=closer, comparator_closer=farther,
                ties=len(rows) - closer - farther)


# ------------------------------------------------------------------ 4a. H-IB EVE (9 targets)
hib = read_csv(HERE / "forecast_hib_eve_v2.csv")
assert [r["target"] for r in hib] == TARGETS
hib_rows = []
for r in hib:
    t = r["target"]
    act = ACT_IS[t]
    status = r["status"]
    B = float(r["RL_IS"]) if r["RL_IS"] else None
    cand = float(r["candidate_IS"]) if r["candidate_IS"] else None
    nc = float(r["noclaim_IS"]) if r["noclaim_IS"] else None
    assert status in ("forecast", "forecast_fallback_B", "missing")
    hib_rows.append(dict(target=t, status=status, reason=r["reason"], eve_cutoff_NY=r["eve_cutoff_ny"],
                         MS_results_ET=r["MS_results_ET"], B_quarter=r["B_quarter"], SR_quarter=r["SR_quarter"],
                         factor=r["factor"], dA=r["dA"], banks_used=r["banks_used"],
                         actual=act, candidate=cand, twin=nc, RL=B, SR=float(r["SR_IS"]) if r["SR_IS"] else None,
                         F="unavailable (scope gap)"))
claim_hib = [r for r in hib_rows if r["status"] == "forecast"]
assert all(r["candidate"] is not None for r in hib_rows if r["status"] != "missing")

# ------------------------------------------------------------------ 4b. H-NII h4 NII (9 origins) and PPNR key
nii = read_csv(HERE / "forecast_hnii_h4_v2.csv")
assert [r["target"] for r in nii] == TARGETS
nii_rows, ppnr_rows = [], []
for r in nii:
    t = r["target"]
    act = ACT_NII[t]
    row = dict(origin=r["origin"], target=t, status=r["status"], fit_source=r["fit_source"],
               actual=act, candidate=float(r["candidate_NII"]), twin=float(r["noclaim_NII"]),
               RL=float(r["RL_NII"]), SR=float(r["SR_NII"]),
               F=(float(r["F_NII"]) if r["F_NII"] else None),
               d_revision=float(r["twin_revision_NII"]))
    nii_rows.append(row)
    if r["F_PPNR"]:
        ppnr_rows.append(dict(origin=r["origin"], target=t, h=4, actual_PPNR=ACT_PPNR[t],
                              F_PPNR=float(r["F_PPNR"]), candidate_PPNR=float(r["candidate_PPNR"]),
                              noclaim_PPNR=float(r["noclaim_PPNR"]), RL_PPNR=float(r["RL_PPNR"]),
                              SR_PPNR=float(r["SR_PPNR"])))
assert len(ppnr_rows) == 1 and ppnr_rows[0]["origin"] == "2024 Q2" and ppnr_rows[0]["target"] == "2025 Q2"
claim_nonzero = sum(1 for r in nii_rows if abs(r["d_revision"]) > 1e-12)
fallback_nii = sum(1 for r in nii if r["fallback"] != "no")

# ------------------------------------------------------------------ 4c. H-COMP path (carry-forward, unchanged)
hc = read_csv(HERE / "forecast_hcomp_path_v2.csv")
hc_rows = []
for r in hc:
    t = r["target"]
    hc_rows.append(dict(target=t, lead=int(r["lead"]), actual=ACT_PPNR[t], candidate=float(r["candidate_PPNR"]),
                        twin=float(r["noclaim_PPNR"]), F=float(r["F_PPNR"]), RL=float(r["RL_PPNR"]),
                        SR=float(r["SR_PPNR"])))
assert [r["target"] for r in hc_rows] == TARGETS

# ------------------------------------------------------------------ 5. scores
def slot_summary(label, rows, series):
    out = []
    for s in series:
        errs = [r[s] - r["actual"] for r in rows]
        m, nd = mape([(r[s] - r["actual"], r["actual"]) for r in rows])
        out.append(dict(slot=label, series=s, n=len(rows), MAE_bn=mae(errs), MAPE_pct=m, MAPE_nonzero_denoms=nd,
                        bias_bn=sum(errs) / len(errs), R2_vs_RL=r2_vs(errs, [r["RL"] - r["actual"] for r in rows]),
                        label=LABEL))
    return out


SUMMARY = []
SUMMARY += slot_summary("H-IB EVE, all 9 targets", hib_rows, ["candidate", "twin", "RL", "SR"])
SUMMARY += slot_summary("H-IB EVE, claim-active subset (7)", claim_hib, ["candidate", "twin", "RL", "SR"])
SUMMARY += slot_summary("H-NII h4 NII, 9 targets", nii_rows, ["candidate", "twin", "RL", "SR"])
SUMMARY += slot_summary("H-COMP path PPNR, carry-forward", hc_rows, ["candidate", "twin", "F", "RL", "SR"])
ppk = ppnr_rows[0]
PPNR_KEY_SUMMARY = [dict(key="2024 Q2 -> 2025 Q2 (h=4), N=1", series=s, error_bn=(ppk[s] - ppk["actual_PPNR"]),
                         actual_PPNR=ppk["actual_PPNR"], label=LABEL)
                    for s in ("candidate_PPNR", "noclaim_PPNR", "F_PPNR", "RL_PPNR", "SR_PPNR")]
NII_KEY_F = [dict(key="2024 Q2 -> 2025 Q2 (h=4), N=1", series=s, error_bn=(x - ACT_NII["2025 Q2"]),
                  label=LABEL)
             for s, x in (("candidate_NII", [r for r in nii_rows if r["target"] == "2025 Q2"][0]["candidate"]),
                          ("F_NII", [r for r in nii_rows if r["target"] == "2025 Q2"][0]["F"]),
                          ("RL_NII", [r for r in nii_rows if r["target"] == "2025 Q2"][0]["RL"]))]

PAIRED = []
for lab_, rows in (("H-IB EVE, all 9 (fallbacks tie)", hib_rows), ("H-IB EVE, claim-active 7", claim_hib),
                   ("H-NII h4 NII, 9", nii_rows), ("H-COMP path PPNR, 9", hc_rows)):
    for cand, ref in (("candidate", "twin"), ("candidate", "RL"), ("candidate", "SR")) + \
                     ((("candidate", "F"),) if "F" in rows[0] and lab_.startswith("H-COMP") else ()):
        d = paired(rows, cand, ref)
        d["slot"] = lab_
        d["label"] = LABEL
        PAIRED.append(d)

# claim-model verdicts
def verdict(rows, slot):
    c = [r["candidate"] - r["actual"] for r in rows]
    tw = [r["twin"] - r["actual"] for r in rows]
    rl = [r["RL"] - r["actual"] for r in rows]
    beat_twin = mae(c) < mae(tw)
    beat_rl = mae(c) < mae(rl) and sse(c) < sse(rl)
    return dict(slot=slot, MAE_candidate=mae(c), MAE_twin=mae(tw), MAE_RL=mae(rl),
                candidate_beats_twin_MAE=beat_twin, candidate_beats_RL_MAE_and_SSE=beat_rl,
                candidate_beats_RL_on_quarters=sum(1 for a, b in zip(c, rl) if abs(a) < abs(b)),
                label=LABEL)


VERDICTS = [verdict(hib_rows, "H-IB EVE (9)"), verdict(claim_hib, "H-IB EVE claim-active (7)"),
            verdict(nii_rows, "H-NII h4 NII (9)"), verdict(hc_rows, "H-COMP path PPNR (9, carry-forward)")]

# ------------------------------------------------------------------ exports
def write(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in keys})


for rows in (hib_rows, nii_rows, hc_rows):
    for r in rows:
        r["label"] = LABEL
        if "candidate" in r and r.get("candidate") is not None and r.get("actual") is not None:
            r["err_candidate_bn"] = r["candidate"] - r["actual"]
        if "twin" in r and r.get("twin") is not None:
            r["err_twin_bn"] = r["twin"] - r["actual"]
        if "RL" in r and r.get("RL") is not None:
            r["err_RL_bn"] = r["RL"] - r["actual"]
        if "SR" in r and r.get("SR") is not None:
            r["err_SR_bn"] = r["SR"] - r["actual"]
        if "F" in r and isinstance(r.get("F"), float):
            r["err_F_bn"] = r["F"] - r["actual"]
        if r.get("actual"):
            r["APE_candidate_pct"] = 100.0 * abs(r["candidate"] - r["actual"]) / abs(r["actual"]) \
                if r.get("candidate") is not None else None

write(HERE / "score_hib_eve_v2_per_target.csv", hib_rows)
write(HERE / "score_hnii_h4_v2_per_target.csv", nii_rows)
write(HERE / "score_hnii_h4_v2_ppnr_key.csv", [dict(r, label=LABEL, err_candidate_bn=r["candidate_PPNR"] - r["actual_PPNR"],
                                                     err_F_bn=r["F_PPNR"] - r["actual_PPNR"],
                                                     err_RL_bn=r["RL_PPNR"] - r["actual_PPNR"],
                                                     err_SR_bn=r["SR_PPNR"] - r["actual_PPNR"],
                                                     err_noclaim_bn=r["noclaim_PPNR"] - r["actual_PPNR"],
                                                     matched_N=1) for r in ppnr_rows])
write(HERE / "score_hcomp_path_v2_per_lead.csv", hc_rows)
write(HERE / "score_v2_summary.csv", SUMMARY + PPNR_KEY_SUMMARY + NII_KEY_F)
write(HERE / "score_v2_paired.csv", PAIRED)
write(HERE / "score_v2_verdicts.csv", VERDICTS)

EV = dict(label=LABEL, title=TITLE, outcome_file="handoff/final_evaluation/test_y9c_outcomes_2024Q3_2026Q3.csv",
          outcome_sha256=OUTCOME_SHA_RUN1, outcome_read_utc=OUTCOME_READ_UTC, prediction_freeze_utc=FREEZE_UTC,
          forecast_hashes_verified=MAN["outputs_sha256"], adapter_code_sha256=MAN["adapter_code_sha256"],
          outcome_units="thousands USD in file; scored in USD bn (/1e6); IS IB actuals from fee bridge (USD mn /1000)",
          hib_scored=len(hib_rows), hib_claim_active=len(claim_hib),
          hnii_nii_scored=len(nii_rows), hnii_claim_revision_nonzero=claim_nonzero,
          hnii_fallback_rows=fallback_nii, hnii_ppnr_matched_keys=len(ppnr_rows),
          hcomp_scored=len(hc_rows))
json.dump(EV, open(HERE / "score_outcome_evidence_manifest_v2.json", "w"), indent=2, default=str)

# ------------------------------------------------------------------ print for the report
print(json.dumps(dict(freeze=FREEZE_UTC, read=OUTCOME_READ_UTC, counts=dict(hib=len(hib_rows), claim_hib=len(claim_hib),
                                                                         nii=len(nii_rows), claim_rev=claim_nonzero,
                                                                         ppnr_key=len(ppnr_rows))), indent=1))
for s in SUMMARY:
    print(s["slot"], s["series"], "n=%d MAE=%.3f MAPE=%s (n=%d) bias=%.3f R2=%s" % (
        s["n"], s["MAE_bn"], fmt(s["MAPE_pct"], 2), s["MAPE_nonzero_denoms"], s["bias_bn"],
        fmt(s["R2_vs_RL"], 3) if s["R2_vs_RL"] is not None else "undefined"))
for p in PAIRED:
    print("PAIRED", p["slot"], p["candidate"], "vs", p["comparator"], "dMAE=%.3f" % p["dMAE_bn"],
          "R2=%s" % (fmt(p["R2_candidate_vs_comparator"], 3) if p["R2_candidate_vs_comparator"] is not None else "undef"),
          "closer=%d/%d" % (p["candidate_closer"], p["comparator_closer"]))
for v in VERDICTS:
    print("VERDICT", v)
for r in hib_rows:
    print("HIBROW", r["target"], r["status"], r["actual"], r["candidate"], r["twin"], r["RL"])
for r in nii_rows:
    print("NIIROW", r["target"], round(r["actual"], 3), round(r["candidate"], 3), round(r["twin"], 3), round(r["RL"], 3))
for r in hc_rows:
    print("HCROW", r["target"], round(r["actual"], 3), round(r["candidate"], 3), round(r["twin"], 3), round(r["RL"], 3))
print("PPNR key", ppk)
