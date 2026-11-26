#!/usr/bin/env python3
"""
score_final_test.py -- one-time scoring of a single frozen PPNR forecast.

SEALED BY DEFAULT.  Without --unseal the script
  * refuses any target quarter after 2024 Q2,
  * accepts only the pinned training outcome file (path AND SHA-256 are checked
    before a single byte of it is parsed; no other file is ever opened as an
    outcome source),
  * can therefore only be run as a dry run on a historical window.

--unseal additionally requires, all of them:
  * --protocol-file and --protocol-hash: SHA-256 of TEST_PROTOCOL.md must match,
    and the file must be tracked and unmodified in git (i.e. committed),
  * every field of the primary (or secondary) slot in the protocol filled in,
  * the forecast file hash == --expected-hash == the slot's hash, same for the
    range file and the model name,
  * origin == 2024-06-30,
  * for the primary role: no earlier primary unseal (UNSEAL_LOCK_primary.json),
    which is created BEFORE the outcome file is opened.

Units: forecast file in USD bn; outcome and history files in USD thousands.
Python 3, standard library only.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import subprocess
import sys

CUTOFF = dt.date(2024, 6, 30)          # last realized quarter that may be seen
H = 9                                  # horizons
TRAIN_FILE_TAIL = os.path.join("data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv")
TRAIN_SHA256 = "13f8cee39aa20fd9c9aa47f4e12f1831e21800aca3be93cc547a1e6ffaae6751"
TOL_IDENTITY = 1e-8                    # USD bn
TOL_CUM = 1e-6                         # USD bn
HERE = os.path.dirname(os.path.abspath(__file__))
SLOT_KEYS = ["MODEL_ID", "MODEL_NAME_IN_FILE", "FORECAST_FILE", "FORECAST_SHA256",
             "RANGE_FILE", "RANGE_FILE_SHA256", "EXPECTED_CUM_PPNR_BN"]


# ----------------------------------------------------------------- helpers
def die(msg):
    sys.stderr.write("REFUSED/ERROR: %s\n" % msg)
    sys.exit(2)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def quarter_end(year, q):
    return {1: dt.date(year, 3, 31), 2: dt.date(year, 6, 30),
            3: dt.date(year, 9, 30), 4: dt.date(year, 12, 31)}[q]


def parse_quarter(text):
    """'2022-03-31', '2022Q1', '2022 Q1' -> quarter-end date."""
    t = text.strip().strip('"')
    if "Q" in t.upper():
        y, q = t.upper().replace(" ", "").split("Q")
        return quarter_end(int(y), int(q))
    d = dt.date.fromisoformat(t)
    if d != quarter_end(d.year, (d.month - 1) // 3 + 1):
        die("date %s is not a quarter end" % t)
    return d


def add_quarters(d, n):
    idx = d.year * 4 + (d.month - 1) // 3 + n
    return quarter_end(idx // 4, idx % 4 + 1)


def fnum(x, what):
    try:
        v = float(x)
    except Exception:
        die("non-numeric value for %s: %r" % (what, x))
    if not math.isfinite(v):
        die("non-finite value for %s" % what)
    return v


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def mean(xs):
    return sum(xs) / len(xs)


def git_committed_and_clean(path):
    d, b = os.path.dirname(os.path.abspath(path)), os.path.basename(path)
    try:
        r1 = subprocess.run(["git", "-C", d, "ls-files", "--error-unmatch", b],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r1.returncode != 0:
            return False, "protocol file is not tracked by git"
        r2 = subprocess.run(["git", "-C", d, "status", "--porcelain", "--", b],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r2.returncode != 0:
            return False, "git status failed"
        if r2.stdout.decode().strip():
            return False, "protocol file has uncommitted changes"
        return True, "tracked and unmodified"
    except Exception as exc:  # git missing etc.
        return False, "git check failed: %s" % exc


def parse_slot(protocol_text, name):
    begin, end = "SLOT_%s_BEGIN" % name, "SLOT_%s_END" % name
    lines, inside = [], False
    for ln in protocol_text.splitlines():
        s = ln.strip()
        if s == begin:
            inside = True
            continue
        if s == end:
            inside = False
            continue
        if inside and ":" in s:
            k, v = s.split(":", 1)
            lines.append((k.strip(), v.strip()))
    slot = dict(lines)
    return slot if slot else None


# ----------------------------------------------------------------- data readers
def load_outcomes(path, wanted_dates):
    """Return {date: dict(II, IE, NIR, NIE) in USD bn}; rows only for wanted_dates."""
    out = {}
    for row in read_csv(path):
        d = dt.date.fromisoformat(row["Date"].strip())
        if d not in wanted_dates:
            continue
        ii = fnum(row["Total interest income"], "II")
        ie = fnum(row["Total interest expense"], "IE")
        nir = fnum(row["Total noninterest income"], "NIR")
        nie = fnum(row["Total noninterest expense"], "NIE")
        nii_col = fnum(row["Net interest income"], "NII")
        ppnr_col = fnum(row["PPNR"], "PPNR")
        if abs((ii - ie) - nii_col) > 0.5 or abs((ii - ie + nir - nie) - ppnr_col) > 0.5:
            die("outcome row %s violates NII/PPNR identity" % d)
        out[d] = {"II": ii / 1e6, "IE": ie / 1e6, "NIR": nir / 1e6, "NIE": nie / 1e6}
    return out


def load_forecast(path, model, targets):
    rows = read_csv(path)
    if not rows:
        die("forecast file is empty")
    cols = set(rows[0].keys())
    if "Model" in cols:
        rows = [r for r in rows if r["Model"].strip() == model]
    if len(rows) != H:
        die("expected %d rows for model %r, found %d" % (H, model, len(rows)))
    need_ok = "NIR" in cols and "NIE" in cols and (("II" in cols and "IE" in cols) or "NII" in cols)
    if "Date" not in cols or not need_ok:
        die("forecast file needs Date, NIR, NIE and (II and IE, or NII)")
    fc = {}
    for r in rows:
        d = dt.date.fromisoformat(r["Date"].strip())
        if d in fc:
            die("duplicate forecast date %s" % d)
        rec = {"NIR": fnum(r["NIR"], "NIR"), "NIE": fnum(r["NIE"], "NIE")}
        for k in ("II", "IE", "NII", "PPNR"):
            if k in cols and r[k] not in ("", "NA"):
                rec[k] = fnum(r[k], k)
        fc[d] = rec
    if sorted(fc.keys()) != sorted(targets):
        die("forecast dates are not exactly the nine target quarters")
    return fc


def identity_check(fc, expected_cum):
    """Criterion (d). Returns (ok, notes, nii_by_date, ppnr_by_date)."""
    notes, ok = [], True
    nii, ppnr = {}, {}
    for d, r in sorted(fc.items()):
        if "II" in r and "IE" in r:
            nii[d] = r["II"] - r["IE"]
            if "NII" in r and abs(r["NII"] - nii[d]) > TOL_IDENTITY:
                ok = False
                notes.append("%s: NII column != II - IE" % d)
        else:
            nii[d] = r["NII"]
        ppnr[d] = nii[d] + r["NIR"] - r["NIE"]
        if "PPNR" in r and abs(r["PPNR"] - ppnr[d]) > TOL_IDENTITY:
            ok = False
            notes.append("%s: PPNR column != II - IE + NIR - NIE" % d)
    cum = sum(ppnr.values())
    if expected_cum is None:
        notes.append("expected cumulative PPNR not supplied: cumulative check skipped")
    elif abs(cum - expected_cum) > TOL_CUM:
        ok = False
        notes.append("cumulative PPNR %.9f != pinned %.9f" % (cum, expected_cum))
    else:
        notes.append("cumulative PPNR matches pinned value (%.9f)" % expected_cum)
    return ok, notes, nii, ppnr


def load_range(path):
    for r in read_csv(path):
        if abs(float(r["Nominal"]) - 0.8) < 1e-12 and r["Type"].strip() == "Cumulative 9Q":
            return float(r["Lower"]), float(r["Upper"]), float(r["Point"])
    die("range file has no Nominal=0.8 / Type='Cumulative 9Q' row")


# ----------------------------------------------------------------- metrics
def series_stats(f, a, with_mape=True):
    err = [x - y for x, y in zip(f, a)]
    s = {"MAE": mean([abs(e) for e in err]), "Bias": mean(err),
         "Cum_error": sum(err)}
    if with_mape:
        s["MAPE_pct"] = mean([100 * abs(x / y - 1) for x, y in zip(f, a)])
    return s


def score(fc_by_date, nii_f, ppnr_f, actual, origin_vals, targets):
    comp = {}
    A = {k: [actual[d][k] for d in targets] for k in ("II", "IE", "NIR", "NIE")}
    A["NII"] = [actual[d]["II"] - actual[d]["IE"] for d in targets]
    A["NNI"] = [actual[d]["NIR"] - actual[d]["NIE"] for d in targets]
    A["PPNR"] = [a + b for a, b in zip(A["NII"], A["NNI"])]
    F = {"NIR": [fc_by_date[d]["NIR"] for d in targets], "NIE": [fc_by_date[d]["NIE"] for d in targets],
         "NII": [nii_f[d] for d in targets], "PPNR": [ppnr_f[d] for d in targets]}
    F["NNI"] = [a - b for a, b in zip(F["NIR"], F["NIE"])]
    has_gross = all("II" in fc_by_date[d] and "IE" in fc_by_date[d] for d in targets)
    if has_gross:
        F["II"] = [fc_by_date[d]["II"] for d in targets]
        F["IE"] = [fc_by_date[d]["IE"] for d in targets]
    o = origin_vals
    R = {"II": o["II"], "IE": o["IE"], "NIR": o["NIR"], "NIE": o["NIE"]}
    R["NII"] = o["II"] - o["IE"]
    R["NNI"] = o["NIR"] - o["NIE"]
    R["PPNR"] = R["NII"] + R["NNI"]
    rep = {k: [v] * H for k, v in R.items()}
    table = {}
    for k in ("PPNR", "NII", "NNI", "NIR", "NIE", "II", "IE"):
        if k not in F:
            continue
        mape_ok = k not in ("NNI",)      # NNI is near zero in some quarters
        table[k] = {"model": series_stats(F[k], A[k], mape_ok),
                    "repeat_last": series_stats(rep[k], A[k], mape_ok)}
    per_q = []
    for i, d in enumerate(targets):
        row = {"Date": d.isoformat(), "Actual_PPNR": A["PPNR"][i], "Model_PPNR": F["PPNR"][i],
               "Repeat_PPNR": rep["PPNR"][i], "Model_err": F["PPNR"][i] - A["PPNR"][i],
               "Repeat_err": rep["PPNR"][i] - A["PPNR"][i],
               "Model_NII_err": F["NII"][i] - A["NII"][i], "Model_NNI_err": F["NNI"][i] - A["NNI"][i],
               "Model_NIR_err": F["NIR"][i] - A["NIR"][i], "Model_NIE_err": F["NIE"][i] - A["NIE"][i]}
        if has_gross:
            row["Model_II_err"] = F["II"][i] - A["II"][i]
            row["Model_IE_err"] = F["IE"][i] - A["IE"][i]
        per_q.append(row)
    cum = {"forecast": sum(F["PPNR"]), "actual": sum(A["PPNR"]), "repeat_last": sum(rep["PPNR"])}
    cum["error"] = cum["forecast"] - cum["actual"]
    cum["error_pct_of_actual"] = 100 * cum["error"] / cum["actual"]
    cum["repeat_last_error"] = cum["repeat_last"] - cum["actual"]
    # signed contributions to the cumulative PPNR error (forecast - actual)
    contrib = {"NII": sum(F["NII"]) - sum(A["NII"]),
               "NIR_minus_NIE": sum(F["NNI"]) - sum(A["NNI"]),
               "NIR": sum(F["NIR"]) - sum(A["NIR"]),
               "minus_NIE": -(sum(F["NIE"]) - sum(A["NIE"]))}
    if has_gross:
        contrib["II"] = sum(F["II"]) - sum(A["II"])
        contrib["minus_IE"] = -(sum(F["IE"]) - sum(A["IE"]))
    contrib["check_sum_NII_plus_NNI"] = contrib["NII"] + contrib["NIR_minus_NIE"]
    contrib["repeat_last_NII"] = sum(rep["NII"]) - sum(A["NII"])
    contrib["repeat_last_NIR_minus_NIE"] = sum(rep["NNI"]) - sum(A["NNI"])
    wins = sum(1 for r in per_q if abs(r["Model_err"]) < abs(r["Repeat_err"]))
    return table, per_q, cum, contrib, wins, A, F, rep


def fmt(x, n=3):
    return "n/a" if x is None else ("%.*f" % (n, x))


def write_outputs(outdir, banner, meta, crit, verdict, table, per_q, cum, contrib, wins, rng, notes):
    os.makedirs(outdir, exist_ok=True)
    res = {"banner": banner, "meta": meta, "criteria": crit, "verdict": verdict,
           "component_table": table, "per_quarter": per_q, "cumulative": cum,
           "cumulative_error_contributions_bn": contrib, "quarters_model_beats_repeat_last_abs_err": wins,
           "range_80pct_cumulative": rng, "identity_notes": notes}
    with open(os.path.join(outdir, "results.json"), "w") as fh:
        json.dump(res, fh, indent=2, sort_keys=True)
    with open(os.path.join(outdir, "per_quarter.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(per_q[0].keys()))
        w.writeheader()
        w.writerows(per_q)
    L = ["# %s" % banner, "",
         "Origin %s | model `%s` | role %s | forecast SHA-256 `%s`" % (
             meta["origin"], meta["model"], meta["role"], meta["forecast_sha256"]), "",
         "## Verdict: %s" % verdict, "", "| Criterion | Result | Detail |", "|---|---|---|"]
    for k, v in crit.items():
        L.append("| %s | %s | %s |" % (k, v["status"], v["detail"]))
    L += ["", "## PPNR, USD bn per quarter", "",
          "| Quarter | Actual | Model | Model err | Repeat-last err | NII err | NIR-NIE err |", "|---|---|---|---|---|---|---|"]
    for r in per_q:
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["Date"], fmt(r["Actual_PPNR"]), fmt(r["Model_PPNR"]), fmt(r["Model_err"]),
            fmt(r["Repeat_err"]), fmt(r["Model_NII_err"]), fmt(r["Model_NNI_err"])))
    L += ["", "## Components (model vs repeat-last at origin)", "",
          "| Series | Model MAE | Repeat MAE | Model bias | Repeat bias | Model MAPE % | Repeat MAPE % |", "|---|---|---|---|---|---|---|"]
    for k, v in table.items():
        m, r = v["model"], v["repeat_last"]
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            k, fmt(m["MAE"]), fmt(r["MAE"]), fmt(m["Bias"]), fmt(r["Bias"]),
            fmt(m.get("MAPE_pct"), 2), fmt(r.get("MAPE_pct"), 2)))
    L += ["", "## Cumulative 9-quarter PPNR (USD bn)", "",
          "Forecast %s | Actual %s | Error %s (%s%% of actual) | Repeat-last error %s" % (
              fmt(cum["forecast"], 2), fmt(cum["actual"], 2), fmt(cum["error"], 2),
              fmt(cum["error_pct_of_actual"], 1), fmt(cum["repeat_last_error"], 2)), "",
          "Signed contribution to cumulative PPNR error (forecast minus actual): " +
          ", ".join("%s %s" % (k, fmt(v, 2)) for k, v in contrib.items()), "",
          "Quarters where model |error| < repeat-last |error|: %d of %d" % (wins, H), ""]
    if notes:
        L += ["## Identity / consistency notes", ""] + ["- " + n for n in notes] + [""]
    with open(os.path.join(outdir, "report.md"), "w") as fh:
        fh.write("\n".join(L))


# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--forecast-file", required=True)
    ap.add_argument("--model", required=True, help="value of the Model column to score")
    ap.add_argument("--expected-hash", required=True, help="SHA-256 the forecast file must have")
    ap.add_argument("--origin", required=True, help="forecast origin quarter, e.g. 2024-06-30 or 2022Q1")
    ap.add_argument("--outcomes", required=True, help="outcome file for the nine target quarters (USD thousands)")
    ap.add_argument("--history", default=None, help="file with the origin-quarter row (default: pinned training file)")
    ap.add_argument("--range-file", default=None, help="pre-computed empirical range file (Cumulative 9Q, nominal 0.8)")
    ap.add_argument("--range-sha256", default=None)
    ap.add_argument("--expected-cum-ppnr", type=float, default=None, help="pinned cumulative PPNR of the forecast, USD bn")
    ap.add_argument("--role", choices=["primary", "secondary"], default="primary")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--unseal", action="store_true")
    ap.add_argument("--protocol-file", default=None)
    ap.add_argument("--protocol-hash", default=None)
    ap.add_argument("--repo-root", default=os.path.dirname(HERE))
    a = ap.parse_args()

    origin = parse_quarter(a.origin)
    targets = [add_quarters(origin, i) for i in range(1, H + 1)]
    train_path = os.path.join(a.repo_root, TRAIN_FILE_TAIL)
    history_path = a.history or train_path
    lock_path = None

    # ---------------- seal logic: decided BEFORE any outcome file is opened ----------------
    if not a.unseal:
        if max(targets) > CUTOFF:
            die("sealed: target window %s..%s extends beyond %s. Use --unseal with the protocol hash "
                "(never done by the preparer)." % (targets[0], targets[-1], CUTOFF))
        for label, p in (("outcomes", a.outcomes), ("history", history_path)):
            if os.path.realpath(p) != os.path.realpath(train_path):
                die("sealed: %s file must be the pinned training file %s" % (label, TRAIN_FILE_TAIL))
        for p in {os.path.realpath(a.outcomes), os.path.realpath(history_path)}:
            if sha256_file(p) != TRAIN_SHA256:
                die("sealed: training file hash mismatch")
        banner = "DRY RUN on training data only (window %s..%s) -- not the final test" % (targets[0], targets[-1])
        proto_hash = None
        mode = "sealed"
    else:
        if not a.protocol_file or not a.protocol_hash:
            die("--unseal needs --protocol-file and --protocol-hash")
        if sha256_file(a.protocol_file) != a.protocol_hash.strip().lower():
            die("protocol hash does not match the protocol file")
        ok, why = git_committed_and_clean(a.protocol_file)
        if not ok:
            die("protocol must be committed and unmodified: %s" % why)
        if origin != CUTOFF:
            die("final test origin must be 2024-06-30")
        text = open(a.protocol_file).read()
        slot = parse_slot(text, a.role.upper())
        if not slot or any(k not in slot for k in SLOT_KEYS):
            die("protocol %s slot is missing or incomplete" % a.role)
        if any(v.startswith("[UNFILLED") or v == "" for v in slot.values()) or slot["MODEL_ID"] == "NONE":
            die("protocol %s slot is not filled" % a.role)
        if sha256_file(a.forecast_file) != slot["FORECAST_SHA256"].lower():
            die("forecast file hash differs from the protocol slot")
        if a.model != slot["MODEL_NAME_IN_FILE"]:
            die("--model differs from the protocol slot")
        if not a.range_file or sha256_file(a.range_file) != slot["RANGE_FILE_SHA256"].lower():
            die("range file missing or its hash differs from the protocol slot")
        a.expected_cum_ppnr = float(slot["EXPECTED_CUM_PPNR_BN"])
        if os.path.realpath(history_path) != os.path.realpath(train_path) or sha256_file(history_path) != TRAIN_SHA256:
            die("history must be the pinned training file")
        test_path = os.path.join(a.repo_root, "data_splits", "test_y9c_outcomes_2024Q3_2026Q3.csv")
        if os.path.realpath(a.outcomes) != os.path.realpath(test_path):
            die("outcomes must be the protocol's outcome source data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv")
        lock_path = os.path.join(HERE, "UNSEAL_LOCK_%s.json" % a.role)
        if a.role == "secondary" and not os.path.exists(os.path.join(HERE, "UNSEAL_LOCK_primary.json")):
            die("secondary may be scored only after the primary has been scored")
        try:  # one-time lock, written before the outcome file is opened
            with open(lock_path, "x") as fh:
                json.dump({"protocol_hash": a.protocol_hash, "forecast_sha256": slot["FORECAST_SHA256"],
                           "role": a.role, "utc": dt.datetime.utcnow().isoformat() + "Z"}, fh)
        except FileExistsError:
            die("%s already exists: the %s evaluation has been run once; no re-runs" % (lock_path, a.role))
        banner = "FINAL TEST (%s) -- sealed period 2024Q3-2026Q3" % a.role.upper()
        proto_hash = a.protocol_hash
        mode = "unsealed"

    # ---------------- forecast, hashes, identity (no outcomes needed) ----------------
    fhash = sha256_file(a.forecast_file)
    hash_ok = fhash == a.expected_hash.strip().lower()
    fc = load_forecast(a.forecast_file, a.model, targets)
    ident_ok, notes, nii_f, ppnr_f = identity_check(fc, a.expected_cum_ppnr)
    rng = None
    if a.range_file:
        if a.range_sha256 and sha256_file(a.range_file) != a.range_sha256.lower():
            die("range file hash mismatch")
        lo, hi, pt = load_range(a.range_file)
        rng = {"lower": lo, "upper": hi, "point": pt}

    # ---------------- outcomes ----------------
    wanted = set(targets)
    actual = load_outcomes(a.outcomes, wanted)
    if sorted(actual.keys()) != sorted(targets):
        die("outcome file does not contain all nine target quarters exactly once")
    hist = load_outcomes(history_path, {origin})
    if origin not in hist:
        die("origin quarter missing from the history file")
    table, per_q, cum, contrib, wins, A, F, rep = score(fc, nii_f, ppnr_f, actual, hist[origin], targets)

    m, r = table["PPNR"]["model"], table["PPNR"]["repeat_last"]
    crit = {}
    crit["(a) PPNR MAPE < repeat-last"] = {
        "status": "PASS" if m["MAPE_pct"] < r["MAPE_pct"] else "FAIL",
        "detail": "model %.3f%% vs repeat-last %.3f%%" % (m["MAPE_pct"], r["MAPE_pct"])}
    crit["(b) mean |PPNR error| bn/qtr < repeat-last"] = {
        "status": "PASS" if m["MAE"] < r["MAE"] else "FAIL",
        "detail": "model %.4f vs repeat-last %.4f" % (m["MAE"], r["MAE"])}
    if rng is None:
        crit["(c) cumulative PPNR inside pre-computed 80% range"] = {
            "status": "NOT EVALUATED", "detail": "no range file supplied (allowed only in sealed dry run)"}
    else:
        pt_ok = abs(rng["point"] - cum["forecast"]) <= TOL_CUM
        inside = rng["lower"] <= cum["actual"] <= rng["upper"]
        crit["(c) cumulative PPNR inside pre-computed 80% range"] = {
            "status": "PASS" if (inside and pt_ok) else "FAIL",
            "detail": "actual %.2f in [%.2f, %.2f]? %s; range point %.4f %s forecast cumulative %.4f" % (
                cum["actual"], rng["lower"], rng["upper"], inside, rng["point"],
                "==" if pt_ok else "!=", cum["forecast"])}
    crit["(d) accounting identity in forecast file"] = {"status": "PASS" if ident_ok else "FAIL",
                                                         "detail": "; ".join(notes)}
    crit["(e) forecast file hash == expected"] = {"status": "PASS" if hash_ok else "FAIL",
                                                   "detail": "computed %s" % fhash}
    statuses = [v["status"] for v in crit.values()]
    if a.role == "secondary":
        verdict = "SECONDARY - informational only, no acceptance verdict (criteria below are for reference)"
    elif "FAIL" in statuses:
        verdict = "NOT ACCEPTED (failed: %s)" % ", ".join(k.split(" ")[0] for k, v in crit.items() if v["status"] == "FAIL")
    elif "NOT EVALUATED" in statuses:
        verdict = "INCOMPLETE - criterion not evaluated (acceptable only in a dry run)"
    else:
        verdict = "ACCEPTED"
    if mode == "sealed":
        verdict = "DRY RUN (mechanics only): " + verdict
    meta = {"mode": mode, "origin": origin.isoformat(), "targets": [d.isoformat() for d in targets],
            "model": a.model, "role": a.role, "forecast_sha256": fhash, "expected_hash": a.expected_hash,
            "protocol_hash": proto_hash, "script_sha256": sha256_file(os.path.abspath(__file__)),
            "outcome_file_sha256": sha256_file(a.outcomes) if mode == "unsealed" else TRAIN_SHA256}
    write_outputs(a.outdir, banner, meta, crit, verdict, table, per_q, cum, contrib, wins, rng, notes)
    print(banner)
    print("Verdict:", verdict)
    for k, v in crit.items():
        print("  %-52s %-14s %s" % (k, v["status"], v["detail"]))
    print("Cumulative PPNR: forecast %.3f actual %.3f error %.3f (bn)" % (cum["forecast"], cum["actual"], cum["error"]))
    print("Outputs in", a.outdir)


if __name__ == "__main__":
    main()
