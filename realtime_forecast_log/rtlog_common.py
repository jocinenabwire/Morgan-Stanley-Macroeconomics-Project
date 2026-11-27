"""
rtlog_common.py -- shared helpers for the real-time forecast log.
Python 3 standard library only. Units: forecast files, benchmarks and all scores
are USD bn; the project's FR Y-9C file is USD thousands (converted on load).
Identities: NII = II - IE;  PPNR = II - IE + NIR - NIE.
"""
import csv
import datetime as dt
import hashlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
DEFAULT_Y9C = os.path.join(REPO_ROOT, "Morgan_Stanley_PPNR_Quarterly_2009_2026.csv")

REGISTRY_COLUMNS = ["forecast_id", "model_name", "model_version", "origin_quarter",
                    "data_cutoff_note", "first_target_quarter", "horizon_quarters",
                    "freeze_utc", "deadline_utc", "forecast_file", "forecast_sha256",
                    "code_sha256", "git_commit_at_freeze", "notes"]
DEADLINE_COLUMNS = ["target_quarter", "quarter_end", "earnings_release_date", "deadline_utc",
                    "basis", "source", "y9c_due_date", "y9c_expected_public_approx"]
FORECAST_COLUMNS = ["Model", "Date", "II", "IE", "NIR", "NIE"]
BENCHMARK_COLUMNS = ["Benchmark", "Date", "II", "IE", "NIR", "NIE"]
BENCHMARK_NAMES = ["repeat_last", "seasonal_repeat"]
COMPONENTS = ["II", "IE", "NIR", "NIE"]
TOL_IDENTITY = 1e-8          # USD bn
MAX_ABS_BN = 1000.0          # unit guard: catches USD-thousand files


class Refused(Exception):
    """A rule of the protocol was violated; nothing was written."""


def die(msg):
    sys.stderr.write("REFUSED/ERROR: %s\n" % msg)
    sys.exit(2)


# ------------------------------------------------------------------ hashing
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------------------------ quarters
def quarter_end(year, q):
    return {1: dt.date(year, 3, 31), 2: dt.date(year, 6, 30),
            3: dt.date(year, 9, 30), 4: dt.date(year, 12, 31)}[q]


def is_quarter_end(d):
    return d == quarter_end(d.year, (d.month - 1) // 3 + 1)


def parse_quarter(text):
    """'2022-03-31', '2022Q1' or '2022 Q1' -> quarter-end date."""
    t = str(text).strip().strip('"')
    try:
        if "Q" in t.upper():
            y, q = t.upper().replace(" ", "").split("Q")
            return quarter_end(int(y), int(q))
        d = dt.date.fromisoformat(t)
    except Exception:
        raise Refused("cannot parse quarter %r (use 2026Q3 or 2026-09-30)" % text)
    if not is_quarter_end(d):
        raise Refused("date %s is not a calendar quarter end" % t)
    return d


def add_quarters(d, n):
    idx = d.year * 4 + (d.month - 1) // 3 + n
    return quarter_end(idx // 4, idx % 4 + 1)


def qlabel(d):
    return "%dQ%d" % (d.year, (d.month - 1) // 3 + 1)


# ------------------------------------------------------------------ time
def parse_utc(text):
    t = str(text).strip()
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%dT%H:%MZ", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(t, fmt).replace(tzinfo=dt.timezone.utc)
        except ValueError:
            pass
    raise Refused("cannot parse UTC time %r (use 2027-01-10T12:00:00Z)" % text)


def fmt_utc(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utcnow():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


# ------------------------------------------------------------------ csv
def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def fnum(x, what):
    try:
        v = float(x)
    except Exception:
        raise Refused("non-numeric value for %s: %r" % (what, x))
    if not math.isfinite(v):
        raise Refused("non-finite value for %s" % what)
    return v


# ------------------------------------------------------------------ derived series
def derived(rec):
    """rec has II, IE, NIR, NIE -> adds NII and PPNR."""
    out = dict((k, rec[k]) for k in COMPONENTS)
    out["NII"] = rec["II"] - rec["IE"]
    out["PPNR"] = out["NII"] + rec["NIR"] - rec["NIE"]
    return out


# ------------------------------------------------------------------ Y-9C outcomes
def load_y9c(path):
    """{quarter_end: {II, IE, NIR, NIE}} in USD bn from the project Y-9C file
    (USD thousands). Checks the file's own NII identity."""
    out = {}
    for row in read_csv_rows(path):
        d = dt.date.fromisoformat(row["Date"].strip())
        ii = fnum(row["Total interest income"], "Y-9C II")
        ie = fnum(row["Total interest expense"], "Y-9C IE")
        nir = fnum(row["Total noninterest income"], "Y-9C NIR")
        nie = fnum(row["Total noninterest expense"], "Y-9C NIE")
        if "Net interest income" in row and row["Net interest income"] not in ("", "NA"):
            if abs((ii - ie) - float(row["Net interest income"])) > 0.5:
                raise Refused("Y-9C row %s violates NII = II - IE" % d)
        if d in out:
            raise Refused("duplicate Y-9C row for %s" % d)
        out[d] = {"II": ii / 1e6, "IE": ie / 1e6, "NIR": nir / 1e6, "NIE": nie / 1e6}
    if not out:
        raise Refused("Y-9C file %s has no rows" % path)
    return out


# ------------------------------------------------------------------ forecast file
def parse_forecast_bytes(data, label="forecast file"):
    """Validate a forecast CSV (bytes). Returns (model, [(date, rec), ...]).
    Columns Model, Date, II, IE, NIR, NIE (USD bn); optional NII and PPNR must
    satisfy the identities. Dates: consecutive quarter-ends, ascending."""
    import io
    text = data.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text, newline="")))
    if not rows:
        raise Refused("%s is empty" % label)
    cols = set(rows[0].keys())
    missing = [c for c in FORECAST_COLUMNS if c not in cols]
    if missing:
        raise Refused("%s lacks columns %s (need %s)" % (label, missing, FORECAST_COLUMNS))
    models = set(r["Model"].strip() for r in rows)
    if len(models) != 1 or "" in models:
        raise Refused("%s must contain exactly one non-empty Model value, found %s"
                      % (label, sorted(models)))
    model = models.pop()
    recs, prev = [], None
    for r in rows:
        try:
            d = dt.date.fromisoformat(r["Date"].strip())
        except Exception:
            raise Refused("bad Date %r (use YYYY-MM-DD quarter-end)" % r["Date"])
        if not is_quarter_end(d):
            raise Refused("Date %s is not a calendar quarter end" % d)
        if prev is not None and d != add_quarters(prev, 1):
            raise Refused("dates are not consecutive quarter-ends: %s follows %s" % (d, prev))
        prev = d
        rec = {}
        for k in COMPONENTS:
            rec[k] = fnum(r[k], "%s %s" % (k, d))
            if abs(rec[k]) > MAX_ABS_BN:
                raise Refused("%s %s = %s looks like the wrong unit (expected USD bn)" % (k, d, rec[k]))
        dv = derived(rec)
        for k in ("NII", "PPNR"):
            if k in cols and r[k].strip() not in ("", "NA"):
                if abs(fnum(r[k], "%s %s" % (k, d)) - dv[k]) > TOL_IDENTITY:
                    raise Refused("identity violated at %s: column %s != %s" % (
                        d, k, "II - IE" if k == "NII" else "II - IE + NIR - NIE"))
        recs.append((d, rec))
    return model, recs


# ------------------------------------------------------------------ benchmarks
def make_benchmarks(origin, targets, y9c):
    """Both benchmarks from actuals known at the origin quarter.
    repeat_last: origin-quarter components carried forward.
    seasonal_repeat: for target t the value of the same calendar quarter in the
    latest year in which it is known (t-4 for h<=4, t-8 for h 5-8, ...)."""
    if origin not in y9c:
        raise Refused("origin quarter %s is not in the Y-9C data" % qlabel(origin))
    out = {"repeat_last": {}, "seasonal_repeat": {}}
    for h, t in enumerate(targets, start=1):
        out["repeat_last"][t] = dict(y9c[origin])
        back = 4 * ((h + 3) // 4)
        src = add_quarters(t, -back)
        if src not in y9c:
            raise Refused("seasonal benchmark needs Y-9C data for %s (target %s)" % (qlabel(src), qlabel(t)))
        if src > origin:
            raise Refused("internal error: seasonal source after origin")
        out["seasonal_repeat"][t] = dict(y9c[src])
    return out


def benchmarks_csv_text(bench, targets):
    lines = [",".join(BENCHMARK_COLUMNS)]
    for name in BENCHMARK_NAMES:
        for t in targets:
            r = bench[name][t]
            lines.append(",".join([name, t.isoformat()] + [repr(float(r[k])) for k in COMPONENTS]))
    return "\n".join(lines) + "\n"


def parse_benchmarks_bytes(data):
    import io
    out = {n: {} for n in BENCHMARK_NAMES}
    for r in csv.DictReader(io.StringIO(data.decode("utf-8"), newline="")):
        if r["Benchmark"] not in out:
            raise Refused("unknown benchmark %r" % r["Benchmark"])
        out[r["Benchmark"]][dt.date.fromisoformat(r["Date"])] = dict(
            (k, float(r[k])) for k in COMPONENTS)
    return out


# ------------------------------------------------------------------ registry / deadlines
def read_registry(path):
    if not os.path.exists(path):
        return []
    rows = read_csv_rows(path)
    return rows


def check_registry_header(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        header = next(csv.reader(fh), [])
    if header != REGISTRY_COLUMNS:
        raise Refused("registry header differs from the protocol: %s" % header)


def load_deadlines(path):
    if not os.path.exists(path):
        raise Refused("deadlines file not found: %s" % path)
    out = {}
    for r in read_csv_rows(path):
        d = dt.date.fromisoformat(r["quarter_end"].strip())
        out[d] = {"deadline": parse_utc(r["deadline_utc"]), "basis": r["basis"],
                  "release": r["earnings_release_date"], "row": r}
    return out
