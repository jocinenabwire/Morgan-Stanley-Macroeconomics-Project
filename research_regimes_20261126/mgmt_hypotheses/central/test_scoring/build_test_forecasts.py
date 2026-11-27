"""Prediction-only adapter for the descriptive 2024 Q3-2026 Q3 test (brief_test_scoring.md, sections 1-2).

Writes only inside central/test_scoring/. It never opens the test outcome file or any
handoff/final_evaluation or data_splits outcome file. Run with: python3 -I build_test_forecasts.py

Families:
  H-COMP path  -> copies the nine forecast-only rows of the hashed FROZEN_REPLAY.json (no new inputs).
  H-NII h4     -> four frozen origins; the rate-vintage admission is unproved, so B is used for both
                  fits (brief fallback). Five later origins are missing (no admitted Y-9C NII/balances).
  H-IB EVE     -> frozen June-30 fit applied to nine EVE clocks from the 8-K register. MS IS IB is admitted
                  only where the training perimeter and filing-date bound exist (through 2024 Q2).
"""
import calendar
import csv
import datetime as dt
import hashlib
import json
import math
import platform
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CENTRAL = HERE.parent
MH = CENTRAL.parent                      # .../research_regimes_20261126/mgmt_hypotheses
RR = MH.parent                           # .../research_regimes_20261126

FROZEN = CENTRAL / "FROZEN_REPLAY.json"
MS_SEC = MH / "data/ms/ms_sec_training.csv"
MS_CLOCK = MH / "data/ms/ms_clock.csv"
Y9C_TR = MH / "data/ms/ms_y9c_training.csv"
F_PATH = MH / "data/ms/f_path_2024q2.csv"
PEER_TR = MH / "data/peers/peer_capital_markets_training.csv"
EXCL = MH / "data/peers/exclusion_register.csv"
PANEL = RR / "peer_release_panel/peer_release_panel.csv"
REG = RR / "peer_release_panel/release_register.csv"
HIB_FC = MH / "runs/H-IB/forecasts.csv"
OUT = HERE

# Guard: none of the opened paths may be a test-outcome file.
FORBIDDEN = ("test_y9c_outcomes", "final_evaluation", "data_splits")
for _p in (FROZEN, MS_SEC, MS_CLOCK, Y9C_TR, F_PATH, PEER_TR, EXCL, PANEL, REG, HIB_FC):
    assert not any(tok in str(_p) for tok in FORBIDDEN), _p

BANKS = ["GS", "JPM", "BAC", "C"]
CUT = (2024, 2)
TEST_TARGETS = [(2024, 3), (2024, 4), (2025, 1), (2025, 2), (2025, 3), (2025, 4), (2026, 1), (2026, 2), (2026, 3)]
START_IS = None


def N(y, q):
    return y * 4 + (q - 1)


def K(n):
    return (n // 4, n % 4 + 1)


def lab(n):
    y, q = K(n)
    return "%d Q%d" % (y, q)


def parse_q(s):
    m = re.match(r"^\s*(\d{4})\s*Q([1-4])\s*$", s)
    if not m:
        raise ValueError("unparseable quarter %r" % s)
    return N(int(m.group(1)), int(m.group(2)))


def qoy(n):
    return n % 4 + 1


def qend(n):
    y, q = K(n)
    m = 3 * q
    return dt.date(y, m, calendar.monthrange(y, m)[1])


CUT_N = N(*CUT)


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def ny_dt(s):
    return dt.datetime.strptime(s.strip()[:19], "%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- frozen inputs
FZ = json.load(open(FROZEN))
EXPECTED_FROZEN_SHA = None
for line in open(CENTRAL / "sha256.txt"):
    digest, name = line.split(None, 1)
    if name.strip() == "FROZEN_REPLAY.json":
        EXPECTED_FROZEN_SHA = digest
assert sha256(FROZEN) == EXPECTED_FROZEN_SHA, "FROZEN_REPLAY.json hash mismatch"

# ---------------------------------------------------------------- H-COMP path (copy of nine frozen rows)
HCOMP = FZ["H-COMP_Q_path"]
assert [r["lead"] for r in HCOMP] == list(range(1, 10))
assert all(r["origin"] == "2024 Q2" for r in HCOMP)
hcomp_rows = []
for r in HCOMP:
    f = r["F_components"]
    identity = f["II"] - f["IE"] + f["NIR"] - f["NIE"] - f["PPNR_F"]
    assert abs(identity) < 1e-9, ("F identity", r["lead"], identity)
    if r["lead"] in (4, 8):
        assert r["comp_candidate"] == r["comp_no_claim"], ("claim revision at h%d" % r["lead"])
    hcomp_rows.append(dict(
        family="H-COMP_path", origin=r["origin"], target=r["target"], lead=r["lead"],
        candidate_PPNR=r["candidate_PPNR"], noclaim_PPNR=r["no_claim_PPNR"], F_PPNR=r["F_PPNR"],
        RL_PPNR=r["RL_PPNR"], SR_PPNR=r["SR_PPNR"], SR_quarter=r["SR_quarter"],
        candidate_minus_noclaim_PPNR=r["candidate_PPNR"] - r["no_claim_PPNR"],
        candidate_NIE=r["candidate_NIE"], claim_feature=r["claim_feature"],
        status="forecast", reason="",
        source="FROZEN_REPLAY.json H-COMP_Q_path (copied, no new inputs)"))
# target labels for the path come from the frozen rows; check the spine
assert [r["target"] for r in HCOMP] == ["2024 Q3", "2024 Q4", "2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4",
                                         "2026 Q1", "2026 Q2", "2026 Q3"]

# ---------------------------------------------------------------- H-NII h4
NII = FZ["H-NII_Q_h4"]
y9c = {parse_q(r["quarter"]): r for r in read_csv(Y9C_TR)}
nii_rows = []
for r in NII:
    o = parse_q(r["origin"])
    B_check = float(y9c[o]["NII"])
    assert abs(B_check - r["RL_NII"]) < 1e-9, ("B mismatch", r["origin"], B_check, r["RL_NII"])
    fallback = "rate-vintage admission unproved (DGS3MO archive not supplied; no proof by issue)"
    row = dict(family="H-NII_h4", origin=r["origin"], target=r["target"], lead=4,
               B_NII=r["RL_NII"], candidate_NII_admitted=r["RL_NII"], noclaim_NII_admitted=r["RL_NII"],
               SR_NII=r["SR_NII"], candidate_NII_asrun_custody=r["candidate_NII"],
               asrun_minus_B_NII=r["candidate_NII"] - r["RL_NII"],
               status="forecast_fallback_B", reason=fallback)
    if r["origin"] == "2024 Q2" and r["F_PPNR"] is not None:
        row.update(F_PPNR=r["F_PPNR"], candidate_PPNR_admitted=r["F_PPNR"], noclaim_PPNR=r["F_PPNR"],
                   RL_PPNR=r["RL_PPNR"], SR_PPNR=r["SR_PPNR"],
                   ppnr_note="F matched on exact origin, target and h=4; revision 0 under B fallback")
    else:
        row.update(F_PPNR="", candidate_PPNR_admitted="", noclaim_PPNR="", RL_PPNR=r["RL_PPNR"], SR_PPNR=r["SR_PPNR"],
                   ppnr_note="no matching saved F key (F path is origin 2024 Q2 only)")
    nii_rows.append(row)
# later origins 2024Q3-2025Q3 -> targets 2025Q3..2026Q3
for o_lab, t_lab in [("2024 Q3", "2025 Q3"), ("2024 Q4", "2025 Q4"), ("2025 Q1", "2026 Q1"),
                     ("2025 Q2", "2026 Q2"), ("2025 Q3", "2026 Q3")]:
    nii_rows.append(dict(family="H-NII_h4", origin=o_lab, target=t_lab, lead=4, B_NII="", candidate_NII_admitted="",
                         noclaim_NII_admitted="", SR_NII="", candidate_NII_asrun_custody="",
                         asrun_minus_B_NII="", status="missing",
                         reason=("B needs report-quarter Y-9C NII/balances for %s and %s, which are not admitted "
                                 "(no custodian lagged extract; the 'test-period' Y-9C is not supplied to this "
                                 "build); rate-vintage also unproved" % (o_lab, lab(parse_q(o_lab) - 1))),
                         F_PPNR="", candidate_PPNR_admitted="", noclaim_PPNR="", RL_PPNR="", SR_PPNR="",
                         ppnr_note="no matching saved F key"))

# ---------------------------------------------------------------- H-IB EVE inputs
# MS IS IB, training perimeter, filing-date public-by bounds (pre-cutoff only)
IS, PUB, IS_SRC = {}, {}, {}
for r in read_csv(MS_SEC):
    if r["metric"] != "IS_IB_revenue":
        continue
    n = parse_q(r["quarter"])
    assert r["public_by_bound"] == r["filing_date"]
    IS[n] = float(r["amount_usd_bn"])
    PUB[n] = dt.date.fromisoformat(r["public_by_bound"])
    IS_SRC[n] = (r["accession"], r["document_type"], r["filing_date"])
assert len(IS) == 42 and min(IS) == N(2014, 1) and max(IS) == CUT_N
START_IS = min(IS)

# EVE clocks: pre-cutoff from ms_clock; test targets from the 8-K register (MS accepted date, ET)
EVE_CUT = {}
for r in read_csv(MS_CLOCK):
    if r["eve_cutoff_ny"]:
        n = parse_q(r["target_quarter"])
        EVE_CUT[n] = ny_dt(r["eve_cutoff_ny"])
reg_ms = {}
for r in read_csv(REG):
    if r["bank"] == "MS" and r["filing_status"] == "located":
        reg_ms[parse_q(r["fiscal_quarter"])] = r["accepted_timestamp_et"]
for (y, q) in TEST_TARGETS:
    n = N(y, q)
    d = ny_dt(reg_ms[n]).date() - dt.timedelta(days=1)
    EVE_CUT[n] = dt.datetime.combine(d, dt.time(23, 59, 59))
clock_ok = all(EVE_CUT[N(*k)].hour == 23 for k in [(2024, 2)])
assert clock_ok

# Peer IB operands (training perimeter <= 2024Q2; release panel for test-period issues)
EXC = set()
for r in read_csv(EXCL):
    if r["metric"] == "ib":
        EXC.add((r["bank"], parse_q(r["fiscal_quarter"])))

OPS = {}   # (bank, n) -> dict
for r in read_csv(PEER_TR):
    if r["metric"] != "ib" or r["bank"] not in BANKS:
        continue
    n = parse_q(r["fiscal_quarter"])
    val = float(r["amount_usd_bn"]) if r["amount_usd_bn"].strip() else None
    acc = ny_dt(r["accepted_timestamp_et"]) if r["accepted_timestamp_et"].strip() else None
    OPS[(r["bank"], n)] = dict(val=val, acc=acc, src="training_panel", status=r["status"],
                               accession=r["accession"], url=r["evidence_url"], label=r["source_label"])
n_release = 0
for r in read_csv(PANEL):
    if r["series"] != "investment_banking_fees" or r["bank"] not in BANKS:
        continue
    n = parse_q(r["fiscal_quarter"])
    if n <= CUT_N:
        continue   # pre-cutoff operands come from the training panel (verified equal on overlap)
    n_release += 1
    unit_ok = r["unit"].startswith("USD millions")
    val = float(r["reported_value"]) / 1000.0 if (r["reported_value"].strip() and unit_ok) else None
    acc = ny_dt(r["accepted_timestamp_et"]) if r["accepted_timestamp_et"].strip() else None
    OPS[(r["bank"], n)] = dict(val=val, acc=acc, src="release_panel", status=r["value_status"],
                               accession=r["accession"], url=r["evidence_url"], label=r["row_label"])

# concordance of release panel with training on overlap (pre-cutoff, for the ledger only)
overlap = []
rp_pre = {}
for r in read_csv(PANEL):
    if r["series"] == "investment_banking_fees" and r["bank"] in BANKS and parse_q(r["fiscal_quarter"]) <= CUT_N:
        rp_pre[(r["bank"], parse_q(r["fiscal_quarter"]))] = r
for k, v in OPS.items():
    if v["src"] == "training_panel" and k in rp_pre and v["val"] and rp_pre[k]["reported_value"].strip():
        overlap.append(abs(float(rp_pre[k]["reported_value"]) / 1000.0 - v["val"]) / v["val"])
concord = dict(pairs=len(overlap), max_abs_rel_diff=max(overlap) if overlap else None,
               within_1pct=sum(1 for x in overlap if x <= 0.01))


def _fname_date_mismatch(url, acc):
    """Return a reason if an 8-digit date in the exhibit filename is > 45 days from the acceptance date."""
    fn = url.rsplit("/", 1)[-1]
    m = re.search(r"(20\d{2})(\d{2})(\d{2})", fn)
    if not m:
        return None
    d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    if abs((acc.date() - d).days) > 45:
        return "exhibit filename date %s inconsistent with acceptance %s" % (d.isoformat(), acc.date().isoformat())
    return None


def _accession_mismatch(url, accession):
    if not accession or not url:
        return None
    if accession.replace("-", "") not in url.replace("-", ""):
        return "accession %s not in evidence URL" % accession
    return None


def operand(bank, n, cut, apply_rule):
    """Return (value_bn, reason) for one operand as admitted at issue 'cut'."""
    key = (bank, n)
    if key not in OPS:
        return None, "no operand row"
    v = OPS[key]
    if v["val"] is None or v["val"] <= 0:
        return None, "missing or nonpositive (%s)" % v["status"]
    if key in EXC:
        return None, "excluded by exclusion register"
    if v["acc"] is None:
        return None, "no acceptance timestamp"
    if v["acc"] > cut:
        return None, "accepted %s after issue cut %s" % (v["acc"], cut)
    if apply_rule:
        for reason in (_fname_date_mismatch(v["url"], v["acc"]), _accession_mismatch(v["url"], v["accession"])):
            if reason:
                return None, "unverifiable operand: " + reason
    return v["val"], "admitted"


def factor(T, cut, apply_rule):
    lg, why = {}, {}
    for b in BANKS:
        a, ra = operand(b, T, cut, apply_rule)
        p, rp = operand(b, T - 4, cut, apply_rule)
        why[b] = (ra, rp)
        if a is None or p is None:
            continue
        lg[b] = math.log(a / p)
    if len(lg) < 2:
        return None, lg, why
    return sum(lg.values()) / len(lg), lg, why


def latest_public(cut_date, max_index, qoy_target=None):
    """(index, status). status 'UNAVAILABLE' if a relevant post-cutoff quarter is not admitted.
    A post-cutoff quarter whose quarter-of-year does not match qoy_target is skipped, not required."""
    m = max_index
    while m >= START_IS:
        if qoy_target is not None and qoy(m) != qoy_target:
            m -= 1
            continue
        if m > CUT_N:
            return None, "UNAVAILABLE"          # post-cutoff IS IB not admitted: cannot skip it
        if m in IS and PUB[m] <= cut_date:
            return m, "ok"
        m -= 1
    return None, "none"


def base_and_change(cut_date, max_index):
    B, st = latest_public(cut_date, max_index)
    if st != "ok":
        return None, None, st
    m = B
    while m - 1 >= START_IS:
        if m > CUT_N:
            return B, None, "UNAVAILABLE"
        if PUB[m] <= cut_date and PUB[m - 1] <= cut_date and m in IS and (m - 1) in IS:
            return B, IS[m] - IS[m - 1], "ok"
        m -= 1
    return B, None, "ok"


# frozen June-30 EVE fit (calibrated on targets <= 2024 Q1, labels public by 2024-06-30)
EVE_FIT = FZ["H-IB_EVE"]
assert EVE_FIT["label_cutoff"] == "2024-06-30"
FIT_A, FIT_N = EVE_FIT["augmented_fit"], EVE_FIT["no_claim_fit"]


def predict(fit, vals, qy):
    b = fit["coefficients"]
    val = b[0] + (b[1] if qy == 2 else 0.0) + (b[2] if qy == 3 else 0.0) + (b[3] if qy == 4 else 0.0)
    for j, nm in enumerate(fit["active_continuous"]):
        mu, sd = fit["scale_mean_sd"][nm]
        val += b[4 + j] * (vals[nm] - mu) / sd
    return val


# ---- in-period reproduction on a supported training row (T = 2024 Q2, origin 2024 Q1)
def eve_forecast(T, apply_rule):
    cut = EVE_CUT[T]
    B, dA, st_b = base_and_change(cut.date(), T - 1)
    SR, st_s = latest_public(cut.date(), T - 1, qoy_target=qoy(T))
    f, lg, why = factor(T, cut, apply_rule)
    return dict(T=T, cut=cut, B=B, dA=dA, st_b=st_b, SR=SR, st_s=st_s, f=f, logs=lg, why=why)


rep = eve_forecast(N(2024, 2), apply_rule=False)
assert rep["B"] == N(2024, 1) and abs(rep["dA"] - 0.129) < 1e-9, (rep["B"], rep["dA"])
aug_rep = rep["B"] and IS[rep["B"]] + predict(FIT_A, dict(dA=rep["dA"], f=rep["f"]), qoy(N(2024, 2)))
nc_rep = IS[rep["B"]] + predict(FIT_N, dict(dA=rep["dA"]), qoy(N(2024, 2)))
TRAIN_ROW = [r for r in read_csv(HIB_FC) if r["scenario"] == "primary" and r["grid"] == "EVE"
             and r["target"] == "2024 Q2"][0]
rep_check = dict(
    training_candidate_IS=float(TRAIN_ROW["candidate_IS"]), adapter_candidate_IS=aug_rep,
    training_noclaim_IS=float(TRAIN_ROW["noclaim_IS"]), adapter_noclaim_IS=nc_rep,
    training_factor=float(TRAIN_ROW["factor"]), adapter_factor=rep["f"],
    training_banks=TRAIN_ROW["banks_used"], adapter_banks=";".join(sorted(rep["logs"])),
    training_dA=float(TRAIN_ROW["dA_origin"]), adapter_dA=rep["dA"])
assert abs(rep_check["training_candidate_IS"] - aug_rep) < 1e-9, rep_check
assert abs(rep_check["training_noclaim_IS"] - nc_rep) < 1e-9, rep_check
assert abs(rep_check["training_factor"] - rep["f"]) < 1e-9, rep_check

# ---- test-period EVE forecasts (rule applied to all operands used at test time)
hib_rows = []
for (y, q) in TEST_TARGETS:
    T = N(y, q)
    cut = EVE_CUT[T]
    e = eve_forecast(T, apply_rule=True)
    base = dict(family="H-IB_EVE", target=lab(T), eve_cutoff_ny=cut.strftime("%Y-%m-%d %H:%M:%S") + " America/New_York",
                MS_results_ET=reg_ms[T], B_quarter=(lab(e["B"]) if e["B"] is not None else ""),
                B_IS=(IS[e["B"]] if (e["B"] is not None and e["B"] in IS) else ""),
                SR_quarter=(lab(e["SR"]) if e["SR"] is not None else ""),
                SR_IS=(IS[e["SR"]] if (e["SR"] is not None and e["SR"] in IS) else ""),
                dA=(e["dA"] if e["dA"] is not None else ""), factor=(e["f"] if e["f"] is not None else ""),
                banks_used=";".join(sorted(e["logs"])),
                operand_status="; ".join("%s t:%s | t-4:%s" % (b, e["why"][b][0], e["why"][b][1]) for b in BANKS))
    if e["B"] is None:
        hib_rows.append(dict(base, candidate_IS="", noclaim_IS="", RL_IS="", status="missing",
                             reason="B unavailable: %s (MS SEC IS IB for quarters after 2024 Q2 is not admitted "
                                    "in the training perimeter)" % e["st_b"]))
        continue
    if e["dA"] is None or e["f"] is None:
        why = "factor unavailable (<2 admitted banks)" if e["f"] is None else "dA unavailable"
        hib_rows.append(dict(base, candidate_IS=e["B"] and IS[e["B"]], noclaim_IS=IS[e["B"]], RL_IS=IS[e["B"]],
                             status="forecast_fallback_B", reason=why))
        continue
    vals = dict(dA=e["dA"], f=e["f"])
    B = IS[e["B"]]
    aug = B + predict(FIT_A, vals, qoy(T))
    nc = B + predict(FIT_N, dict(dA=e["dA"]), qoy(T))
    hib_rows.append(dict(base, candidate_IS=aug, noclaim_IS=nc, RL_IS=B, status="forecast", reason=""))

# ---------------------------------------------------------------- write exports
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
            w.writerow(r)


write(OUT / "forecast_hcomp_path.csv", hcomp_rows)
write(OUT / "forecast_hnii_h4.csv", nii_rows)
write(OUT / "forecast_hib_eve.csv", hib_rows)

ledger = []
for (b, n), v in sorted(OPS.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    if n < N(2023, 3) or n > N(2025, 3):
        continue
    ledger.append(dict(bank=b, quarter=lab(n), series="investment_banking_fees (EVE peer IB)",
                       value_bn=v["val"] if v["val"] is not None else "", source=v["src"],
                       accession=v["accession"], evidence_url=v["url"], accepted_ET=(v["acc"] or ""),
                       release_status=v["status"], row_label=v["label"],
                       unit="USD bn (source USD mn /1000 for release panel)"))
with open(OUT / "input_ledger_peer_ib.csv", "w", newline="", encoding="utf-8") as f:
    keys = list(ledger[0].keys())
    w = csv.DictWriter(f, fieldnames=keys)
    w.writeheader()
    for r in ledger:
        w.writerow(r)

ms_ledger = []
for n in sorted(IS):
    if n >= N(2023, 1):
        ms_ledger.append(dict(quarter=lab(n), MS_IS_IB_bn=IS[n], filing_date=IS_SRC[n][2], accession=IS_SRC[n][0],
                              public_by=PUB[n].isoformat(), document=IS_SRC[n][1], admitted="yes (training perimeter)"))
for n in range(N(2024, 3), N(2026, 3) + 1):
    ms_ledger.append(dict(quarter=lab(n), MS_IS_IB_bn="", filing_date="", accession="", public_by="", document="",
                          admitted=("no: post-cutoff MS IS IB not in the training perimeter; companyfacts "
                                    "InvestmentBankingRevenue differs from IS_IB_revenue (not admitted); "
                                    "SEC archive pages returned HTTP 403 from this environment")))
write(OUT / "input_ledger_ms_is_ib.csv", ms_ledger)

settings = dict(
    family_settings=dict(H_IB=dict(fit="frozen June-30 EVE fit, label_cutoff 2024-06-30, calibration n=24",
                                    scales="frozen mean/SD, population SD", lambda_=1.0,
                                    active_claim_features=FIT_A["active_continuous"]),
                         H_NII=dict(fallback="B for both fits (rate vintage unproved)"),
                         H_COMP=dict(source="FROZEN_REPLAY.json H-COMP_Q_path")),
    eve_rule=dict(peer_operand_admission=["value>0", "not in exclusion register", "accepted <= EVE cut (NY 23:59:59)",
                                          "exhibit filename date within 45 days of acceptance",
                                          "accession present in evidence URL"]),
    ms_is_perimeter="IS_IB_revenue from ms_sec_training.csv, filing-date bound; post-2024Q2 not admitted",
)
manifest = dict(
    prediction_freeze_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    adapter_code_sha256=sha256(HERE / "build_test_forecasts.py"),
    python=platform.python_version(),
    inputs_sha256={str(p.relative_to(RR)): sha256(p) for p in
                   (FROZEN, CENTRAL / "sha256.txt", MS_SEC, MS_CLOCK, Y9C_TR, F_PATH, PEER_TR, EXCL, PANEL, REG,
                    HIB_FC)},
    forecasts_sha256={p.name: sha256(p) for p in (OUT / "forecast_hcomp_path.csv", OUT / "forecast_hnii_h4.csv",
                                                  OUT / "forecast_hib_eve.csv", OUT / "input_ledger_peer_ib.csv",
                                                  OUT / "input_ledger_ms_is_ib.csv")},
    settings=settings,
    in_period_reproduction_H_IB_2024Q2=rep_check,
    release_panel_concordance_pre_cutoff=concord,
    release_panel_post_cutoff_IB_rows_read=n_release,
    outcome_file_opened=False,
)
json.dump(manifest, open(OUT / "prediction_manifest.json", "w"), indent=2, default=str)
print(json.dumps(dict(freeze=manifest["prediction_freeze_utc"], repro=rep_check, concord=concord), indent=2, default=str))
for r in hib_rows:
    print("HIB", r["target"], r["status"], r.get("candidate_IS"), r.get("noclaim_IS"), r["reason"][:120])
for r in nii_rows:
    print("NII", r["origin"], "->", r["target"], r["status"], r["candidate_NII_admitted"], r["reason"][:60])
