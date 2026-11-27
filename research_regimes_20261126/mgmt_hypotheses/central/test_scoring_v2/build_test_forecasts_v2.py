"""Prediction-only adapter, v2 (central/test_scoring_v2). Lead decisions of 2026-11-27 applied.

Run: python3 -I build_test_forecasts_v2.py   (standard library only; writes only inside test_scoring_v2/)

Never opens the test outcome file (handoff/final_evaluation, data_splits). Gated reads drop post-cutoff rows
before parsing where a target value is not needed as an input.

Families
  H-COMP path : copy of the nine forecast-only rows of FROZEN_REPLAY.json (unchanged from run 1).
  H-IB EVE    : frozen June-30 augmented and no-claim fits applied to nine EVE clocks. MS SEC IS IB for quarters
                after 2024 Q2 is admitted from fee_bridge_inputs_quarterly.csv at its 10-Q/10-K filing date
                (Q4 = 10-K filing date). Peer operands as in run 1 (same admission rule).
  H-NII h4    : claim model for origins 2023 Q3 .. 2025 Q3. Origins 2023 Q3..2024 Q2 use their frozen fits; later
                origins use the frozen 2024 Q2 h4 fit unchanged. Rate vintage assumption: DGS3MO daily values are
                market data that are not revised and are public on the next business day
                (label assumption_market_data_unrevised). Balances and NII at the origin are public at the origin's
                Y-9C deadline (quarter-end + 45 days for Q4, + 40 days otherwise, 23:59:59 New York).
"""
import calendar
import csv
import datetime as dt
import hashlib
import json
import math
import platform
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CENTRAL = HERE.parent
MH = CENTRAL.parent                  # .../research_regimes_20261126/mgmt_hypotheses
RR = MH.parent                       # .../research_regimes_20261126
MROOT = RR.parent                    # .../Morgan-Stanley-Macroeconomics-Project

FROZEN = CENTRAL / "FROZEN_REPLAY.json"
SHA_LIST = CENTRAL / "sha256.txt"
MS_SEC = MH / "data/ms/ms_sec_training.csv"
MS_CLOCK = MH / "data/ms/ms_clock.csv"
Y9C_TR = MH / "data/ms/ms_y9c_training.csv"
F_PATH = MH / "data/ms/f_path_2024q2.csv"
PEER_TR = MH / "data/peers/peer_capital_markets_training.csv"
EXCL = MH / "data/peers/exclusion_register.csv"
PANEL = RR / "peer_release_panel/peer_release_panel.csv"
REG = RR / "peer_release_panel/release_register.csv"
HIB_FC = MH / "runs/H-IB/forecasts.csv"
MACRO_TR = MH / "data/drivers/macro_activity_training.csv"
BAL_TR = MH / "data/drivers/balance_training.csv"
FEE = RR / "fee_bridge_data/fee_bridge_inputs_quarterly.csv"
LINES = MROOT / "research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv"
BAL_FULL = MROOT / "Morgan_Stanley_Balance_Sheet.csv"
DGS_LOCAL = RR / "driver_database/raw/DGS3MO.csv"
DGS_FRED = HERE / "inputs/DGS3MO_fred_2024-06-01_2025-06-30.csv"

FORBIDDEN = ("test_y9c_outcomes", "final_evaluation", "data_splits")
for _p in (FROZEN, MS_SEC, MS_CLOCK, Y9C_TR, F_PATH, PEER_TR, EXCL, PANEL, REG, HIB_FC, MACRO_TR, BAL_TR,
           FEE, LINES, BAL_FULL, DGS_LOCAL, DGS_FRED):
    assert not any(tok in str(_p) for tok in FORBIDDEN), _p

BANKS = ["GS", "JPM", "BAC", "C"]
KM = 40000.0
CUT = (2024, 2)
ORIGINS = [(2023, 3), (2023, 4), (2024, 1), (2024, 2), (2024, 3), (2024, 4), (2025, 1), (2025, 2), (2025, 3)]
TEST_TARGETS = [(2024, 3), (2024, 4), (2025, 1), (2025, 2), (2025, 3), (2025, 4), (2026, 1), (2026, 2), (2026, 3)]
GATE_IN = (2025, 3)      # balance / NII origin inputs are read up to this quarter only
GATE_IS = (2026, 2)      # MS IS IB inputs are read up to this quarter (last EVE target needs its B from 2026 Q2)


def N(y, q):
    return y * 4 + (q - 1)


def K(n):
    return (n // 4, n % 4 + 1)


def lab(n):
    y, q = K(n)
    return "%d Q%d" % (y, q)


def parse_q(s):
    m = re.match(r"^\s*\"?(\d{4})\s*Q([1-4])\"?\s*$", s)
    if not m:
        raise ValueError("unparseable quarter %r" % s)
    return N(int(m.group(1)), int(m.group(2)))


def qoy(n):
    return n % 4 + 1


def qend(n):
    y, q = K(n)
    m = 3 * q
    return dt.date(y, m, calendar.monthrange(y, m)[1])


def y9c_deadline(n):
    """Nominal Y-9C deadline date for report quarter n: quarter-end + 45 days (Q4) or + 40 days (Q1-Q3)."""
    _, q = K(n)
    return qend(n) + dt.timedelta(days=45 if q == 4 else 40)


def next_bd(d):
    d = d + dt.timedelta(days=1)
    while d.weekday() >= 5:
        d = d + dt.timedelta(days=1)
    return d


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def gated_read(path, gate):
    """Keep rows whose leading quarter key (first column) is <= gate; rows beyond the gate are not stored.
    Records are parsed with the csv module because some files hold quoted multi-line fields, so a raw-line
    gate is not safe there. The parse is in memory only; no row beyond the gate is kept or used."""
    kept, skipped = [], 0
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        key_col = reader.fieldnames[0]
        for r in reader:
            if not r.get(key_col, "").strip():
                continue
            n = parse_q(r[key_col])
            if n > N(*gate):
                skipped += 1
                continue
            kept.append(r)
    return kept, skipped


def ny_dt(s):
    return dt.datetime.strptime(s.strip()[:19], "%Y-%m-%d %H:%M:%S")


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


# ------------------------------------------------------------------ frozen integrity
EXPECTED_FROZEN_SHA = None
for line in open(SHA_LIST):
    digest, name = line.split(None, 1)
    if name.strip() == "FROZEN_REPLAY.json":
        EXPECTED_FROZEN_SHA = digest
assert sha256(FROZEN) == EXPECTED_FROZEN_SHA, "FROZEN_REPLAY.json hash mismatch"
FZ = json.load(open(FROZEN))

# ------------------------------------------------------------------ H-COMP path (copy of nine frozen rows)
hcomp_rows = []
for r in FZ["H-COMP_Q_path"]:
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
        status="forecast", reason="", source="FROZEN_REPLAY.json H-COMP_Q_path (copied, unchanged from run 1)"))
assert [r["target"] for r in hcomp_rows] == [lab(N(*t)) for t in TEST_TARGETS]

# ------------------------------------------------------------------ DGS3MO daily -> quarter means (market data)
dgs_obs, dgs_src = {}, {}
for path, tag in ((DGS_LOCAL, "local_driver_db_raw"), (DGS_FRED, "FRED_fredgraph_csv_2025-download")):
    for r in read_csv(path):
        v = r["DGS3MO"].strip()
        if v in ("", "."):
            continue
        d, val = r["observation_date"], float(v)
        if d in dgs_obs:
            assert abs(dgs_obs[d] - val) < 1e-12, ("DGS3MO source conflict", d)
            continue
        dgs_obs[d] = val
        dgs_src[d] = tag
dgs_q = {}
for d in sorted(dgs_obs):
    y, m = int(d[:4]), int(d[5:7])
    dgs_q.setdefault(N(y, (m - 1) // 3 + 1), []).append(d)
R = {}          # quarter index -> arithmetic mean, percentage points
R_LEDGER = []
for n in sorted(dgs_q):
    if n > N(2025, 2) or n < N(2008, 1):
        continue
    days = dgs_q[n]
    vals = [dgs_obs[d] for d in days]
    mean = sum(vals) / len(vals)
    last = dt.date.fromisoformat(days[-1])
    pub = next_bd(last)
    R[n] = mean
    R_LEDGER.append(dict(quarter=lab(n), n_daily_obs=len(days), mean_pct=mean, first_obs=days[0], last_obs=days[-1],
                         public_by_assumed=pub.isoformat(), public_by_status="assumption_market_data_unrevised: next business day after last observation",
                         source=";".join(sorted({dgs_src[d] for d in days})),
                         training_value_pct="", training_match=""))
TRAIN_RATE = {}
for r in read_csv(MACRO_TR):
    TRAIN_RATE[parse_q(r["quarter"])] = float(r["DGS3MO_mean_pct"])
max_rate_diff = 0.0
n_rate_check = 0
for row in R_LEDGER:
    n = parse_q(row["quarter"])
    if n in TRAIN_RATE:
        d = abs(TRAIN_RATE[n] - R[n])
        max_rate_diff = max(max_rate_diff, d)
        n_rate_check += 1
        row["training_value_pct"] = TRAIN_RATE[n]
        row["training_match"] = "yes" if d < 1e-9 else "NO"
assert max_rate_diff < 1e-9, ("rate reconstruction differs from training", max_rate_diff)
assert all(n in R for n in range(N(2023, 1), N(2025, 2) + 1))

# ------------------------------------------------------------------ Y-9C balance and NII origin inputs
NII_L, II_L, IE_L, A_L, PPNR_L = {}, {}, {}, {}, {}
lines_rows, _ = gated_read(LINES, GATE_IN)
for r in lines_rows:
    n = parse_q(r["Quarter"])
    II_L[n] = float(r["II"])
    IE_L[n] = float(r["IE"])
    NII_L[n] = float(r["NII"])
    PPNR_L[n] = float(r["PPNR"])
    A_L[n] = float(r["Total_assets_pit"])
    assert abs(float(r["II"]) - float(r["IE"]) - float(r["NII"])) < 1e-9, ("NII identity", r["Quarter"])

BAL_A, BAL_D, BAL_L = {}, {}, {}
bal_rows, _ = gated_read(BAL_FULL, GATE_IN)
for r in bal_rows:
    n = parse_q(r["Date"])
    dom = float(r["Interest-bearing domestic deposits"])
    forn = float(r["Interest-bearing foreign deposits"])
    BAL_D[n] = (dom + forn) / 1e6
    BAL_L[n] = float(r["Loans held for investment"]) / 1e6
    BAL_A[n] = float(r["Total assets"]) / 1e6

# training cross-checks (<= 2024 Q2): balance_training, ms_y9c_training, lines file
bt = {parse_q(r["quarter"]): r for r in read_csv(BAL_TR)}
yt = {parse_q(r["quarter"]): r for r in read_csv(Y9C_TR)}
bal_xchk = dict(n=0, max_abs_A=0.0, max_abs_D=0.0, max_abs_L=0.0, max_abs_NII=0.0, max_abs_NII_vs_ms_y9c=0.0)
for n, r in bt.items():
    if n > N(*CUT):
        continue
    bal_xchk["n"] += 1
    bal_xchk["max_abs_A"] = max(bal_xchk["max_abs_A"], abs(BAL_A[n] - float(r["total_assets_USD_bn"])))
    bal_xchk["max_abs_D"] = max(bal_xchk["max_abs_D"], abs(BAL_D[n] - float(r["interest_bearing_deposits_USD_bn"])))
    bal_xchk["max_abs_L"] = max(bal_xchk["max_abs_L"], abs(BAL_L[n] - float(r["loans_held_for_investment_USD_bn"])))
for n, r in yt.items():
    if n > N(*CUT):
        continue
    bal_xchk["max_abs_NII"] = max(bal_xchk["max_abs_NII"], abs(NII_L[n] - float(r["NII"])))
    bal_xchk["max_abs_NII_vs_ms_y9c"] = max(bal_xchk["max_abs_NII_vs_ms_y9c"], abs(II_L[n] - IE_L[n] - float(r["NII"])))
assert bal_xchk["max_abs_A"] < 1e-9 and bal_xchk["max_abs_D"] < 1e-9 and bal_xchk["max_abs_L"] < 1e-9
assert bal_xchk["max_abs_NII"] < 1e-9
ynine_ledger = []
for n in range(N(2023, 1), N(*GATE_IN) + 1):
    total_check = ""
    if n in A_L and n in BAL_A:
        total_check = "%.9f" % abs(A_L[n] - BAL_A[n])
    ynine_ledger.append(dict(quarter=lab(n), NII_bn=NII_L.get(n, ""), II_bn=II_L.get(n, ""), IE_bn=IE_L.get(n, ""),
                             PPNR_bn=PPNR_L.get(n, ""), total_assets_bn_balance_file=BAL_A.get(n, ""),
                             total_assets_bn_lines_file=A_L.get(n, ""), assets_abs_diff=total_check,
                             interest_bearing_deposits_bn_balance_file=BAL_D.get(n, ""),
                             loans_hfi_bn_balance_file=BAL_L.get(n, ""),
                             y9c_deadline_nominal=y9c_deadline(n).isoformat(),
                             public_by_status=("training window; prior-release proof not in repo (deadline basis, lead decision)"
                                               if n <= N(*CUT) else "deadline basis (lead decision 2026-11-27)")))

# ------------------------------------------------------------------ H-NII h4 claim model
def claim(u, s):
    need = [R.get(u), R.get(u - 1), BAL_D[s] / BAL_A[s], BAL_D[s - 1] / BAL_A[s - 1],
            math.log(BAL_L[s]), math.log(BAL_L[s - 1]), math.log(BAL_A[s]), math.log(BAL_A[s - 1])]
    if any(v is None for v in need):
        return None
    S_s, S_p = BAL_D[s] / BAL_A[s], BAL_D[s - 1] / BAL_A[s - 1]
    return (R[u] - R[u - 1], R[u] * S_s - R[u - 1] * S_p,
            math.log(BAL_L[s]) - math.log(BAL_L[s - 1]), math.log(BAL_A[s]) - math.log(BAL_A[s - 1]))


def predict_fit(fit, t, x):
    """x: dict with keys c, f1..f4 (as available). Frozen scale and coefficient order."""
    b = fit["coefficients"]
    q = qoy(t)
    val = b[0] + (b[1] if q == 2 else 0.0) + (b[2] if q == 3 else 0.0) + (b[3] if q == 4 else 0.0)
    for j, nm in enumerate(fit["active_continuous"]):
        mu, sd = fit["scale_mean_sd"][nm]
        val += b[4 + j] * (x[nm] - mu) / sd
    return val


FIT_Q24 = FZ["H-NII_Q_h4"][3]
assert FIT_Q24["origin"] == "2024 Q2" and FIT_Q24["lead"] == 4
FROZEN_NII = {e["origin"]: e for e in FZ["H-NII_Q_h4"]}
F_ROW4 = [r for r in read_csv(F_PATH) if int(r["h"]) == 4][0]
assert F_ROW4["origin"] == "2024 Q2"
F_PPNR_4 = float(F_ROW4["PPNR_F"])
F_NII_4 = float(F_ROW4["II"]) - float(F_ROW4["IE"])
assert abs(F_PPNR_4 - FROZEN_NII["2024 Q2"]["F_PPNR"]) < 1e-9
assert abs(F_NII_4 - FROZEN_NII["2024 Q2"]["F_NII"]) < 1e-9

nii_rows = []
repro = []
for (oy, oq) in ORIGINS:
    o = N(oy, oq)
    t = o + 4
    u = o - 1
    cl = claim(u, o)
    assert cl is not None, ("claim inputs missing", lab(o))
    x = dict(c=KM * (NII_L[o] - NII_L[o - 1]) / BAL_A[o], f1=cl[0], f2=cl[1], f3=cl[2], f4=cl[3])
    B = NII_L[o]
    if lab(o) in FROZEN_NII:
        e = FROZEN_NII[lab(o)]
        fit_a, fit_n, fit_src = e["augmented_fit"], e["no_claim_fit"], "frozen fit for origin %s" % lab(o)
    else:
        e = None
        fit_a, fit_n = FIT_Q24["augmented_fit"], FIT_Q24["no_claim_fit"]
        fit_src = "frozen 2024 Q2 h4 fit, unchanged (later origin)"
    aug = B + predict_fit(fit_a, t, x) * BAL_A[o] / KM
    nc = B + predict_fit(fit_n, t, {"c": x["c"]}) * BAL_A[o] / KM
    if e is not None:
        ja, jn = e["candidate_NII"], e["no_claim_NII"]
        repro.append(dict(origin=lab(o), target=lab(t), recomputed_candidate_NII=aug, frozen_candidate_NII=ja,
                          diff_candidate=aug - ja, recomputed_noclaim_NII=nc, frozen_noclaim_NII=jn,
                          diff_noclaim=nc - jn, claim_features=";".join("%.12g" % v for v in cl)))
        assert abs(aug - ja) < 1e-9 and abs(nc - jn) < 1e-9, ("H-NII in-period reproduction failed", lab(o), aug - ja)
    d_rev = aug - nc
    F_match = (lab(o) == "2024 Q2")
    row = dict(family="H-NII_h4", origin=lab(o), target=lab(t), lead=4,
               issue_time_NY=(y9c_deadline(o).isoformat() + " 23:59:59 America/New_York"),
               rate_quarters_used="%s;%s" % (lab(u), lab(u - 1)),
               A_origin_bn=BAL_A[o], A_prior_bn=BAL_A[o - 1], D_origin_bn=BAL_D[o], D_prior_bn=BAL_D[o - 1],
               L_origin_bn=BAL_L[o], L_prior_bn=BAL_L[o - 1], NII_origin_bn=NII_L[o], NII_prior_bn=NII_L[o - 1],
               control_c=x["c"], f1_dR=cl[0], f2_dRS=cl[1], f3_dlogL=cl[2], f4_dlogA=cl[3],
               fit_source=fit_src, status="forecast_claim", fallback="no",
               RL_NII=B, SR_NII=NII_L[o], candidate_NII=aug, noclaim_NII=nc, twin_revision_NII=d_rev,
               as_run_candidate_NII_frozen=(e["candidate_NII"] if e else ""),
               RL_PPNR=PPNR_L[o], SR_PPNR=PPNR_L[o],
               F_NII=(F_NII_4 if F_match else ""), F_PPNR=(F_PPNR_4 if F_match else ""),
               candidate_PPNR=((F_PPNR_4 + d_rev) if F_match else ""),
               noclaim_PPNR=((F_PPNR_4) if F_match else ""),
               ppnr_note=("F matched on exact origin 2024 Q2, target 2025 Q2, h=4 (only saved key)" if F_match
                          else "no matching saved F key: PPNR F/candidate missing"),
               timing_label="Q pseudo-real-time; origin inputs on Y-9C deadline basis; DGS3MO assumption_market_data_unrevised")
    nii_rows.append(row)

# ------------------------------------------------------------------ H-IB EVE
IS, PUB, IS_SRC = {}, {}, {}
for r in read_csv(MS_SEC):
    if r["metric"] != "IS_IB_revenue":
        continue
    n = parse_q(r["quarter"])
    assert r["public_by_bound"] == r["filing_date"]
    IS[n] = float(r["amount_usd_bn"])
    PUB[n] = dt.date.fromisoformat(r["public_by_bound"])
    IS_SRC[n] = dict(accession=r["accession"], document=r["document_type"], filing_date=r["filing_date"],
                     source="ms_sec_training.csv (training perimeter, <=2024 Q2)")
assert len(IS) == 42 and min(IS) == N(2014, 1) and max(IS) == N(2024, 2)

fee_rows, fee_skipped = gated_read(FEE, GATE_IS)   # rows after the last EVE target's B quarter are not read
ms_post_ledger = []
for r in fee_rows:
    n = parse_q(r["quarter"])
    if r["after_2024Q2"] != "TRUE" or n <= N(2024, 2):
        continue
    unit_ok = r["is_investment_banking_revenue_unit"].startswith("USD million")
    assert unit_ok
    ib = float(r["is_investment_banking_revenue_value"]) / 1000.0
    comp = (float(r["is_advisory_revenue_value"]) + float(r["is_equity_underwriting_revenue_value"])
            + float(r["is_fixed_income_underwriting_revenue_value"])) / 1000.0
    assert abs(comp - ib) < 1e-9, ("IS IB component identity", r["quarter"], comp, ib)
    IS[n] = ib
    PUB[n] = dt.date.fromisoformat(r["filing_date"])
    IS_SRC[n] = dict(accession=r["filing_accession"], document=r["is_investment_banking_revenue_document_type"],
                     filing_date=r["filing_date"], source="fee_bridge_inputs_quarterly.csv (IS IB = advisory + equity UW + FI UW)")
    ms_post_ledger.append(dict(quarter=lab(n), MS_IS_IB_bn=ib, components_sum_check="ok",
                               advisory_bn=float(r["is_advisory_revenue_value"]) / 1000.0,
                               equity_uw_bn=float(r["is_equity_underwriting_revenue_value"]) / 1000.0,
                               fixed_income_uw_bn=float(r["is_fixed_income_underwriting_revenue_value"]) / 1000.0,
                               filing_date=r["filing_date"], accession=r["filing_accession"],
                               document=r["is_investment_banking_revenue_document_type"], public_by=r["filing_date"],
                               source_url=r["is_investment_banking_revenue_source_url"]))
assert max(IS) == N(*GATE_IS)
START_IS = min(IS)

EVE_CUT = {}
for r in read_csv(MS_CLOCK):
    if r["eve_cutoff_ny"]:
        EVE_CUT[parse_q(r["target_quarter"])] = ny_dt(r["eve_cutoff_ny"])
reg_ms = {}
for r in read_csv(REG):
    if r["bank"] == "MS" and r["filing_status"] == "located":
        reg_ms[parse_q(r["fiscal_quarter"])] = r["accepted_timestamp_et"]
for (y, q) in TEST_TARGETS:
    n = N(y, q)
    d = ny_dt(reg_ms[n]).date() - dt.timedelta(days=1)
    EVE_CUT[n] = dt.datetime.combine(d, dt.time(23, 59, 59))

EXC = set()
for r in read_csv(EXCL):
    if r["metric"] == "ib":
        EXC.add((r["bank"], parse_q(r["fiscal_quarter"])))

OPS = {}
for r in read_csv(PEER_TR):
    if r["metric"] != "ib" or r["bank"] not in BANKS:
        continue
    n = parse_q(r["fiscal_quarter"])
    val = float(r["amount_usd_bn"]) if r["amount_usd_bn"].strip() else None
    acc = ny_dt(r["accepted_timestamp_et"]) if r["accepted_timestamp_et"].strip() else None
    OPS[(r["bank"], n)] = dict(val=val, acc=acc, src="training_panel", status=r["status"],
                               accession=r["accession"], url=r["evidence_url"], label=r["source_label"])
for r in read_csv(PANEL):
    if r["series"] != "investment_banking_fees" or r["bank"] not in BANKS:
        continue
    n = parse_q(r["fiscal_quarter"])
    if n <= N(*CUT):
        continue
    unit_ok = r["unit"].startswith("USD millions")
    val = float(r["reported_value"]) / 1000.0 if (r["reported_value"].strip() and unit_ok) else None
    acc = ny_dt(r["accepted_timestamp_et"]) if r["accepted_timestamp_et"].strip() else None
    OPS[(r["bank"], n)] = dict(val=val, acc=acc, src="release_panel", status=r["value_status"],
                               accession=r["accession"], url=r["evidence_url"], label=r["row_label"])


def _fname_date_mismatch(url, acc):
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
    m = max_index
    while m >= START_IS:
        if qoy_target is not None and qoy(m) != qoy_target:
            m -= 1
            continue
        if m not in IS:
            return None, "UNAVAILABLE"          # a quarter that is not admitted cannot be skipped silently
        if PUB[m] <= cut_date:
            return m, "ok"
        m -= 1
    return None, "none"


def base_and_change(cut_date, max_index):
    B, st = latest_public(cut_date, max_index)
    if st != "ok":
        return None, None, st
    m = B
    while m - 1 >= START_IS:
        if (m - 1) not in IS:
            return B, None, "UNAVAILABLE"
        if PUB[m] <= cut_date and PUB[m - 1] <= cut_date:
            return B, IS[m] - IS[m - 1], "ok"
        m -= 1
    return B, None, "ok"


EVE_FIT = FZ["H-IB_EVE"]
assert EVE_FIT["label_cutoff"] == "2024-06-30"
FIT_A, FIT_N = EVE_FIT["augmented_fit"], EVE_FIT["no_claim_fit"]


def predict_eve(fit, vals, qy):
    b = fit["coefficients"]
    val = b[0] + (b[1] if qy == 2 else 0.0) + (b[2] if qy == 3 else 0.0) + (b[3] if qy == 4 else 0.0)
    for j, nm in enumerate(fit["active_continuous"]):
        mu, sd = fit["scale_mean_sd"][nm]
        val += b[4 + j] * (vals[nm] - mu) / sd
    return val


def eve_state(T, apply_rule):
    cut = EVE_CUT[T]
    B, dA, st_b = base_and_change(cut.date(), T - 1)
    SR, st_s = latest_public(cut.date(), T - 1, qoy_target=qoy(T))
    f, lg, why = factor(T, cut, apply_rule)
    return dict(T=T, cut=cut, B=B, dA=dA, st_b=st_b, SR=SR, st_s=st_s, f=f, logs=lg, why=why)


# in-period reproduction on the 2024 Q2 training target (must match the frozen June-30 EVE training row)
rep = eve_state(N(2024, 2), apply_rule=False)
assert rep["B"] == N(2024, 1) and abs(rep["dA"] - 0.129) < 1e-9, (rep["B"], rep["dA"])
TRAIN_ROW = [r for r in read_csv(HIB_FC) if r["scenario"] == "primary" and r["grid"] == "EVE"
             and r["target"] == "2024 Q2"][0]
aug_rep = IS[rep["B"]] + predict_eve(FIT_A, dict(dA=rep["dA"], f=rep["f"]), qoy(N(2024, 2)))
nc_rep = IS[rep["B"]] + predict_eve(FIT_N, dict(dA=rep["dA"]), qoy(N(2024, 2)))
eve_repro = dict(training_candidate_IS=float(TRAIN_ROW["candidate_IS"]), adapter_candidate_IS=aug_rep,
                 training_noclaim_IS=float(TRAIN_ROW["noclaim_IS"]), adapter_noclaim_IS=nc_rep,
                 training_factor=float(TRAIN_ROW["factor"]), adapter_factor=rep["f"],
                 training_dA=float(TRAIN_ROW["dA_origin"]), adapter_dA=rep["dA"])
assert abs(eve_repro["training_candidate_IS"] - aug_rep) < 1e-9
assert abs(eve_repro["training_noclaim_IS"] - nc_rep) < 1e-9
assert abs(eve_repro["training_factor"] - rep["f"]) < 1e-9

hib_rows = []
for (y, q) in TEST_TARGETS:
    T = N(y, q)
    cut = EVE_CUT[T]
    e = eve_state(T, apply_rule=True)
    base = dict(family="H-IB_EVE", target=lab(T), eve_cutoff_ny=cut.strftime("%Y-%m-%d %H:%M:%S") + " America/New_York",
                MS_results_ET=reg_ms[T], B_quarter=(lab(e["B"]) if e["B"] is not None else ""),
                B_IS=(IS[e["B"]] if e["B"] is not None else ""),
                SR_quarter=(lab(e["SR"]) if e["SR"] is not None else ""),
                SR_IS=(IS[e["SR"]] if e["SR"] is not None else ""),
                dA=(e["dA"] if e["dA"] is not None else ""), factor=(e["f"] if e["f"] is not None else ""),
                banks_used=";".join(sorted(e["logs"])),
                operand_status="; ".join("%s t:%s | t-4:%s" % (b, e["why"][b][0], e["why"][b][1]) for b in BANKS))
    if e["B"] is None:
        hib_rows.append(dict(base, candidate_IS="", noclaim_IS="", RL_IS="", status="missing",
                             reason="B unavailable: %s" % e["st_b"]))
        continue
    if e["dA"] is None or e["f"] is None:
        why = "factor unavailable (<2 admitted banks)" if e["f"] is None else "dA unavailable"
        hib_rows.append(dict(base, candidate_IS=IS[e["B"]], noclaim_IS=IS[e["B"]], RL_IS=IS[e["B"]],
                             status="forecast_fallback_B", reason=why))
        continue
    B = IS[e["B"]]
    aug = B + predict_eve(FIT_A, dict(dA=e["dA"], f=e["f"]), qoy(T))
    nc = B + predict_eve(FIT_N, dict(dA=e["dA"]), qoy(T))
    hib_rows.append(dict(base, candidate_IS=aug, noclaim_IS=nc, RL_IS=B, status="forecast", reason=""))

# ------------------------------------------------------------------ exports and manifest (before any outcome read)
OUT = HERE
(OUT / "inputs").mkdir(exist_ok=True)
write(OUT / "forecast_hcomp_path_v2.csv", hcomp_rows)
write(OUT / "forecast_hnii_h4_v2.csv", nii_rows)
write(OUT / "forecast_hib_eve_v2.csv", hib_rows)
write(OUT / "input_ledger_ms_is_ib_v2.csv", ms_post_ledger)
write(OUT / "input_ledger_dgs3mo_quarterly_v2.csv", R_LEDGER)
write(OUT / "input_ledger_ynine_balance_nii_v2.csv", ynine_ledger)
write(OUT / "input_repro_hnii_frozen_origins_v2.csv", repro)

ledger = []
for (b, n), v in sorted(OPS.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    if n < N(2023, 3) or n > N(2025, 3):
        continue
    ledger.append(dict(bank=b, quarter=lab(n), series="investment_banking_fees (EVE peer IB)",
                       value_bn=v["val"] if v["val"] is not None else "", source=v["src"],
                       accession=v["accession"], evidence_url=v["url"], accepted_ET=(v["acc"] or ""),
                       release_status=v["status"], row_label=v["label"],
                       unit="USD bn (source USD mn /1000 for release panel)"))
write(OUT / "input_ledger_peer_ib_v2.csv", ledger)

ms_ledger = []
for n in sorted(IS):
    if n >= N(2023, 1) and n <= N(*GATE_IS):
        ms_ledger.append(dict(quarter=lab(n), MS_IS_IB_bn=IS[n], filing_date=IS_SRC[n]["filing_date"],
                              accession=IS_SRC[n]["accession"], public_by=PUB[n].isoformat(),
                              document=IS_SRC[n]["document"], source=IS_SRC[n]["source"]))
write(OUT / "input_ledger_ms_is_ib_admitted_v2.csv", ms_ledger)

eve_ledger = [dict(target=lab(N(*t)), register_accepted_ET=reg_ms[N(*t)],
                   eve_cutoff_NY=EVE_CUT[N(*t)].strftime("%Y-%m-%d %H:%M:%S"),
                   rule="previous NY calendar day 23:59:59 before MS 8-K accepted date") for t in TEST_TARGETS]
write(OUT / "input_ledger_eve_clock_v2.csv", eve_ledger)

manifest = dict(
    prediction_freeze_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    adapter=HERE.name + "/build_test_forecasts_v2.py",
    adapter_code_sha256=sha256(HERE / "build_test_forecasts_v2.py"),
    python=platform.python_version(),
    lead_decisions=["MS SEC IS IB after 2024 Q2 admitted from fee_bridge at 10-Q/10-K filing date (Q4 = 10-K date)",
                    "DGS3MO assumption_market_data_unrevised: next business day public; claim model for all origins"],
    inputs_sha256={
        "FROZEN_REPLAY.json": sha256(FROZEN), "sha256.txt": sha256(SHA_LIST),
        "fee_bridge_inputs_quarterly.csv": sha256(FEE), "ms_quarterly_lines_2009Q1_2026Q3.csv": sha256(LINES),
        "Morgan_Stanley_Balance_Sheet.csv": sha256(BAL_FULL), "DGS3MO_local_driver_db_raw.csv": sha256(DGS_LOCAL),
        "DGS3MO_fred_2024-06-01_2025-06-30.csv": sha256(DGS_FRED), "release_register.csv": sha256(REG),
        "peer_release_panel.csv": sha256(PANEL), "f_path_2024q2.csv": sha256(F_PATH),
        "ms_clock.csv": sha256(MS_CLOCK), "ms_sec_training.csv": sha256(MS_SEC),
        "peer_capital_markets_training.csv": sha256(PEER_TR), "exclusion_register.csv": sha256(EXCL),
        "H-IB forecasts.csv (training reproduction only)": sha256(HIB_FC),
    },
    outputs_sha256={p.name: sha256(p) for p in (
        OUT / "forecast_hcomp_path_v2.csv", OUT / "forecast_hnii_h4_v2.csv", OUT / "forecast_hib_eve_v2.csv",
        OUT / "input_ledger_ms_is_ib_v2.csv", OUT / "input_ledger_ms_is_ib_admitted_v2.csv",
        OUT / "input_ledger_peer_ib_v2.csv", OUT / "input_ledger_dgs3mo_quarterly_v2.csv",
        OUT / "input_ledger_ynine_balance_nii_v2.csv", OUT / "input_repro_hnii_frozen_origins_v2.csv",
        OUT / "input_ledger_eve_clock_v2.csv")},
    reproductions=dict(H_IB_2024Q2_training_row=eve_repro,
                       H_NII_frozen_origins_2023Q3_to_2024Q2=repro,
                       DGS3MO_reconstruction_vs_training=dict(n_quarters_checked=n_rate_check, max_abs_diff_pct=max_rate_diff),
                       balance_and_NII_vs_training_le_2024Q2=bal_xchk),
    fee_bridge_rows_skipped_by_gate=fee_skipped,
    lines_rows_skipped_by_gate=None,
    outcome_file_opened=False,
)
json.dump(manifest, open(OUT / "prediction_manifest_v2.json", "w"), indent=2, default=str)
print("freeze", manifest["prediction_freeze_utc"])
print("eve repro", eve_repro)
for r in hib_rows:
    print("HIB", r["target"], r["status"], r.get("B_quarter"), r.get("B_IS"), r.get("SR_quarter"), r.get("dA"),
          r.get("factor"), r.get("candidate_IS"), r.get("noclaim_IS"), r["reason"][:90])
for r in nii_rows:
    print("NII", r["origin"], "->", r["target"], r["status"], round(r["candidate_NII"], 6), round(r["noclaim_NII"], 6),
          round(r["RL_NII"], 6), round(r["twin_revision_NII"], 6), r["fit_source"][:40])
for r in repro:
    print("REPRO", r["origin"], r["diff_candidate"], r["diff_noclaim"])
