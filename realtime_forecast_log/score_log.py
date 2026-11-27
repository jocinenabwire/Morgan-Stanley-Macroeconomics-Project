#!/usr/bin/env python3
"""
score_log.py -- score every entry of the real-time forecast log.

    python3 realtime_forecast_log/score_log.py

For each registry entry it
  1. checks integrity: frozen file present and SHA-256 equal to the registry,
     benchmark file hash equal to the hash recorded at freeze, forecast
     re-validated, freeze time before the deadline (the stricter of the
     registry's and the current deadlines.csv), Y-9C data at freeze before the
     first target, no injected clock, unique ids, git evidence (warning only);
  2. scores every target quarter whose FR Y-9C outcome is now in the project's
     Y-9C file: model vs repeat-last vs seasonal-repeat, per series
     (PPNR, NII, NIR, NIE, II, IE): error = forecast - actual (USD bn),
     absolute % error, then MAE, MAPE, bias and cumulative error to date.
Entries that fail integrity are listed and NOT scored. Warnings do not block.

Writes scoreboard.csv and scoreboard.md (into --outdir, default the log
directory). Frozen files are opened read-only. Exit status 0 = all entries
clean, 1 = at least one integrity failure (outputs are still written).

Python 3, standard library only.
"""
import argparse
import csv
import datetime as dt
import os
import re
import subprocess
import sys

import rtlog_common as C

SERIES = ["PPNR", "NII", "NIR", "NIE", "II", "IE"]
METHODS = [("model", "model"), ("repeat", "repeat_last"), ("seasonal", "seasonal_repeat")]
CSV_COLUMNS = (["row_type", "forecast_id", "model_name", "origin_quarter", "target_quarter",
                "horizon", "n_quarters", "series", "actual", "model", "repeat_last", "seasonal_repeat",
                "model_err", "repeat_err", "seasonal_err",
                "model_ape_pct", "repeat_ape_pct", "seasonal_ape_pct",
                "model_mae", "repeat_mae", "seasonal_mae",
                "model_mape_pct", "repeat_mape_pct", "seasonal_mape_pct",
                "model_bias", "repeat_bias", "seasonal_bias",
                "n_beats_repeat", "n_beats_seasonal"])


def mean(xs):
    return sum(xs) / len(xs)


def ape(f, a):
    return None if a == 0 else 100.0 * abs(f / a - 1.0)


def git_add_commit_time(log_dir, relpath):
    """(commit, committer_time_utc) of the first commit adding relpath, or (None, reason)."""
    try:
        r = subprocess.run(["git", "-C", log_dir, "log", "--diff-filter=A", "--format=%H %ct", "--", relpath],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode != 0:
            return None, "not a git repository"
        lines = [x for x in r.stdout.decode().splitlines() if x.strip()]
        if not lines:
            return None, "not committed yet"
        commit, ts = lines[-1].split()
        return commit, dt.datetime.fromtimestamp(int(ts), dt.timezone.utc)
    except Exception as exc:
        return None, "git unavailable (%s)" % exc


def check_entry(row, log_dir, deadlines, allow_clock, seen_ids):
    """Returns (problems, warnings, data) where data has parsed forecast/benchmarks."""
    problems, warnings, data = [], [], {}
    fid = row["forecast_id"]
    if fid in seen_ids:
        problems.append("duplicate forecast_id in registry")
    seen_ids.add(fid)
    rel = row["forecast_file"]
    fpath = os.path.join(log_dir, rel)
    if not os.path.isfile(fpath):
        problems.append("frozen file %s is missing" % rel)
        return problems, warnings, data
    with open(fpath, "rb") as fh:
        raw = fh.read()
    if C.sha256_bytes(raw) != row["forecast_sha256"].strip().lower():
        problems.append("TAMPERED: frozen file hash %s != registry %s" % (
            C.sha256_bytes(raw)[:12], row["forecast_sha256"][:12]))
        return problems, warnings, data
    try:
        model, recs = C.parse_forecast_bytes(raw)
        origin = C.parse_quarter(row["origin_quarter"])
        targets = [d for d, _ in recs]
        if model != row["model_name"]:
            problems.append("Model column %r != registry model_name %r" % (model, row["model_name"]))
        if len(recs) != int(row["horizon_quarters"]):
            problems.append("row count %d != horizon_quarters %s" % (len(recs), row["horizon_quarters"]))
        if C.qlabel(targets[0]) != row["first_target_quarter"] or targets[0] != C.add_quarters(origin, 1):
            problems.append("first target / origin inconsistent with the file")
        data["targets"] = targets
        data["forecast"] = dict((d, C.derived(r)) for d, r in recs)
        data["origin"] = origin
    except C.Refused as exc:
        problems.append("frozen file no longer validates: %s" % exc)
        return problems, warnings, data

    # benchmarks
    notes = row["notes"]
    m = re.search(r"benchmarks_sha256=([0-9a-f]{64})", notes)
    bpath = fpath[:-4] + ".benchmarks.csv"
    if not m:
        problems.append("registry notes lack benchmarks_sha256")
    elif not os.path.isfile(bpath):
        problems.append("benchmark file %s is missing" % os.path.basename(bpath))
    else:
        with open(bpath, "rb") as fh:
            braw = fh.read()
        if C.sha256_bytes(braw) != m.group(1):
            problems.append("TAMPERED: benchmark file hash differs from the one recorded at freeze")
        else:
            try:
                bm = C.parse_benchmarks_bytes(braw)
                if any(sorted(bm[n].keys()) != sorted(targets) for n in C.BENCHMARK_NAMES):
                    problems.append("benchmark dates do not match the forecast dates")
                else:
                    data["bench"] = dict((n, dict((d, C.derived(v)) for d, v in bm[n].items()))
                                         for n in C.BENCHMARK_NAMES)
                    data["bench_raw"] = bm
            except Exception as exc:
                problems.append("benchmark file unreadable: %s" % exc)

    # timing
    try:
        freeze = C.parse_utc(row["freeze_utc"])
        reg_deadline = C.parse_utc(row["deadline_utc"])
        deadline = reg_deadline
        first = targets[0]
        if first in deadlines:
            deadline = min(deadline, deadlines[first]["deadline"])
            if deadlines[first]["deadline"] < reg_deadline:
                warnings.append("deadlines.csv now has an earlier deadline than the registry")
        else:
            warnings.append("first target has no row in deadlines.csv")
        if freeze >= deadline:
            problems.append("LATE: freeze %s >= deadline %s" % (row["freeze_utc"], C.fmt_utc(deadline)))
        data["deadline"] = deadline
    except C.Refused as exc:
        problems.append("bad time field: %s" % exc)
    ym = re.search(r"y9c_latest=(\d{4}-\d\d-\d\d)", notes)
    if not ym:
        warnings.append("notes lack y9c_latest (cannot confirm outcomes were unseen at freeze)")
    elif dt.date.fromisoformat(ym.group(1)) >= targets[0]:
        problems.append("Y-9C data at freeze already contained the first target quarter")
    if re.search(r"now_override=1", notes) and not allow_clock:
        problems.append("entry was frozen with an injected clock (test entry)")

    # git evidence (warning only)
    if "deadline" in data:
        commit, when = git_add_commit_time(log_dir, rel)
        if commit is None:
            warnings.append("git evidence: %s" % when)
            data["git"] = when
        else:
            rec_commit = row["git_commit_at_freeze"].strip()
            if rec_commit and rec_commit != commit:
                warnings.append("registry git_commit_at_freeze differs from the first commit adding the file")
            if when >= data["deadline"]:
                warnings.append("frozen file was committed only after the deadline; "
                                "the freeze time then rests on the local clock alone")
                data["git"] = "committed %s (after deadline)" % when.strftime("%Y-%m-%d %H:%M UTC")
            else:
                data["git"] = "committed %s, before deadline" % when.strftime("%Y-%m-%d %H:%M UTC")
    return problems, warnings, data


def summarise(pairs):
    """pairs: list of dicts with actual, model, repeat, seasonal for one series.
    Returns dict of MAE/MAPE/bias per method + cumulative + win counts."""
    out = {"n": len(pairs)}
    a = [p["actual"] for p in pairs]
    out["cum_actual"] = sum(a)
    for key, _ in METHODS:
        f = [p[key] for p in pairs]
        e = [x - y for x, y in zip(f, a)]
        out["cum_" + key] = sum(f)
        out["cum_err_" + key] = sum(e)
        out["mae_" + key] = mean([abs(x) for x in e])
        out["bias_" + key] = mean(e)
        apes = [ape(x, y) for x, y in zip(f, a)]
        out["mape_" + key] = None if any(v is None for v in apes) else mean(apes)
    out["beats_repeat"] = sum(1 for p in pairs if abs(p["model"] - p["actual"]) < abs(p["repeat"] - p["actual"]))
    out["beats_seasonal"] = sum(1 for p in pairs if abs(p["model"] - p["actual"]) < abs(p["seasonal"] - p["actual"]))
    return out


def fmt(x, n=3):
    return "" if x is None else "%.*f" % (n, x)


def blank_row():
    return dict((c, "") for c in CSV_COLUMNS)


def summary_csv_row(kind, row, label, series, s):
    r = blank_row()
    r.update({"row_type": kind, "forecast_id": row.get("forecast_id", ""), "model_name": row["model_name"],
              "origin_quarter": row.get("origin_quarter", ""), "target_quarter": label,
              "n_quarters": s["n"], "series": series, "actual": fmt(s["cum_actual"], 6),
              "model": fmt(s["cum_model"], 6), "repeat_last": fmt(s["cum_repeat"], 6),
              "seasonal_repeat": fmt(s["cum_seasonal"], 6),
              "model_err": fmt(s["cum_err_model"], 6), "repeat_err": fmt(s["cum_err_repeat"], 6),
              "seasonal_err": fmt(s["cum_err_seasonal"], 6),
              "n_beats_repeat": s["beats_repeat"], "n_beats_seasonal": s["beats_seasonal"]})
    for key, _ in METHODS:
        r[key + "_mae"] = fmt(s["mae_" + key], 6)
        r[key + "_mape_pct"] = fmt(s["mape_" + key], 4)
        r[key + "_bias"] = fmt(s["bias_" + key], 6)
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--log-dir", default=C.HERE)
    ap.add_argument("--outdir", help="default: the log directory")
    ap.add_argument("--y9c-file", help="default: the project's Morgan_Stanley_PPNR_Quarterly_2009_2026.csv")
    ap.add_argument("--deadlines", help="default: <log-dir>/deadlines.csv")
    ap.add_argument("--allow-injected-clock", action="store_true",
                    help="TEST ONLY: accept entries whose notes say now_override=1")
    ap.add_argument("--now", help="TEST ONLY: UTC time printed in the report header")
    a = ap.parse_args()
    log_dir = os.path.abspath(a.log_dir)
    outdir = os.path.abspath(a.outdir or log_dir)
    try:
        reg_path = os.path.join(log_dir, "registry.csv")
        C.check_registry_header(reg_path)
        rows = C.read_registry(reg_path)
        deadlines = C.load_deadlines(a.deadlines or os.path.join(log_dir, "deadlines.csv"))
        y9c_path = a.y9c_file or C.DEFAULT_Y9C
        y9c = C.load_y9c(y9c_path)
    except C.Refused as exc:
        C.die(str(exc))
    except FileNotFoundError as exc:
        C.die("file not found: %s" % exc)
    now = C.parse_utc(a.now) if a.now else C.utcnow()
    y9c_hash = C.sha256_file(y9c_path)
    latest = max(y9c)

    seen, status = set(), []
    csv_rows, scored = [], []
    pooled = {}
    for row in rows:
        problems, warnings, data = check_entry(row, log_dir, deadlines, a.allow_injected_clock, seen)
        st = {"row": row, "problems": problems, "warnings": warnings, "data": data, "summary": {}, "quarters": []}
        status.append(st)
        if problems:
            continue
        targets, fc, bm = data["targets"], data["forecast"], data["bench"]
        avail = [t for t in targets if t in y9c]
        if any(t not in y9c for t in targets[:len(avail)]):
            st["warnings"].append("outcome quarters are not a contiguous prefix")
        # origin revision warning
        origin = data["origin"]
        if origin in y9c:
            orig_rl = data["bench_raw"]["repeat_last"][targets[0]]
            if any(abs(orig_rl[k] - y9c[origin][k]) > 1e-9 for k in C.COMPONENTS):
                st["warnings"].append("origin-quarter Y-9C values differ from those frozen (revision?); "
                                      "scoring uses the frozen benchmarks")
        by_series = dict((s, []) for s in SERIES)
        for t in avail:
            h = targets.index(t) + 1
            act = C.derived(y9c[t])
            qrec = {"date": t, "h": h, "series": {}}
            for s in SERIES:
                p = {"actual": act[s], "model": fc[t][s], "repeat": bm["repeat_last"][t][s],
                     "seasonal": bm["seasonal_repeat"][t][s]}
                by_series[s].append(p)
                qrec["series"][s] = p
                r = blank_row()
                r.update({"row_type": "quarter", "forecast_id": row["forecast_id"], "model_name": row["model_name"],
                          "origin_quarter": row["origin_quarter"], "target_quarter": C.qlabel(t), "horizon": h,
                          "n_quarters": 1, "series": s, "actual": fmt(p["actual"], 6), "model": fmt(p["model"], 6),
                          "repeat_last": fmt(p["repeat"], 6), "seasonal_repeat": fmt(p["seasonal"], 6)})
                for key, _ in METHODS:
                    r[key + "_err"] = fmt(p[key] - p["actual"], 6)
                    r[key + "_ape_pct"] = fmt(ape(p[key], p["actual"]), 4)
                csv_rows.append(r)
                pooled.setdefault((row["model_name"], s), []).append(p)
            st["quarters"].append(qrec)
        if avail:
            label = "through " + C.qlabel(avail[-1])
            for s in SERIES:
                st["summary"][s] = summarise(by_series[s])
                csv_rows.append(summary_csv_row("cumulative_to_date", row, label, s, st["summary"][s]))
            st["through"] = C.qlabel(avail[-1])
            scored.append(st)
    pooled_rows = []
    for (model, s), pairs in sorted(pooled.items()):
        sm = summarise(pairs)
        pooled_rows.append((model, s, sm))
        csv_rows.append(summary_csv_row("pooled_model", {"model_name": model}, "all scored entry-quarters", s, sm))

    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "scoreboard.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CSV_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(csv_rows)
    write_md(os.path.join(outdir, "scoreboard.md"), status, scored, pooled_rows, now, y9c_hash, latest, y9c_path)

    n_bad = sum(1 for s in status if s["problems"])
    print("entries: %d | integrity failures: %d | scored: %d | Y-9C latest quarter: %s" % (
        len(status), n_bad, len(scored), C.qlabel(latest)))
    for s in status:
        for p in s["problems"]:
            print("  PROBLEM %s: %s" % (s["row"]["forecast_id"], p))
        for w_ in s["warnings"]:
            print("  warning %s: %s" % (s["row"]["forecast_id"], w_))
    print("wrote %s and %s" % (os.path.join(outdir, "scoreboard.csv"), os.path.join(outdir, "scoreboard.md")))
    sys.exit(1 if n_bad else 0)


def write_md(path, status, scored, pooled_rows, now, y9c_hash, latest, y9c_path):
    L = ["# Real-time forecast scoreboard", "",
         "Generated %s UTC. Y-9C outcomes: `%s`, latest quarter %s, SHA-256 `%s`. "
         "Errors are forecast minus actual in USD bn; PPNR = II - IE + NIR - NIE." % (
             C.fmt_utc(now), os.path.basename(y9c_path), C.qlabel(latest), y9c_hash), ""]
    if not status:
        L += ["No entries are registered yet.", ""]
    L += ["## Integrity", "", "| Entry | Model | First target | Status | Notes |", "|---|---|---|---|---|"]
    for s in status:
        r = s["row"]
        stt = "FAILED - not scored" if s["problems"] else ("OK (warnings)" if s["warnings"] else "OK")
        notes = "; ".join(s["problems"] + s["warnings"] + ([s["data"]["git"]] if s["data"].get("git") else []))
        L.append("| %s | %s v%s | %s | %s | %s |" % (r["forecast_id"], r["model_name"], r["model_version"],
                                                    r["first_target_quarter"], stt, notes.replace("|", "/")))
    L.append("")
    pending = [s for s in status if not s["problems"] and not s["summary"]]
    if pending:
        L += ["## Waiting for outcomes", ""]
        for s in pending:
            r = s["row"]
            L.append("- `%s`: first target %s, no Y-9C outcome yet." % (r["forecast_id"], r["first_target_quarter"]))
        L.append("")
    for s in scored:
        r, sm = s["row"], s["summary"]
        L += ["## %s" % r["forecast_id"], "",
              "Model %s v%s, origin %s, frozen %s, scored through %s (%d of %s quarters)." % (
                  r["model_name"], r["model_version"], r["origin_quarter"], r["freeze_utc"], s["through"],
                  sm["PPNR"]["n"], r["horizon_quarters"]), "",
              "### PPNR per quarter", "",
              "| Target | h | Actual | Model | Repeat-last | Seasonal | Model err | Repeat err | Seasonal err | Model APE % |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for q in s["quarters"]:
            p = q["series"]["PPNR"]
            L.append("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                C.qlabel(q["date"]), q["h"], fmt(p["actual"]), fmt(p["model"]), fmt(p["repeat"]), fmt(p["seasonal"]),
                fmt(p["model"] - p["actual"]), fmt(p["repeat"] - p["actual"]), fmt(p["seasonal"] - p["actual"]),
                fmt(ape(p["model"], p["actual"]), 1)))
        L += ["", "### Cumulative to date", "",
              "| Series | n | MAE model | MAE repeat | MAE seasonal | MAPE % model | MAPE % repeat | MAPE % seasonal "
              "| Bias model | Bias repeat | Bias seasonal | Cum. err model | Cum. err repeat | Cum. err seasonal "
              "| Beats repeat | Beats seasonal |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for ser in SERIES:
            x = sm[ser]
            L.append("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %d | %d |" % (
                ser, x["n"], fmt(x["mae_model"]), fmt(x["mae_repeat"]), fmt(x["mae_seasonal"]),
                fmt(x["mape_model"], 2), fmt(x["mape_repeat"], 2), fmt(x["mape_seasonal"], 2),
                fmt(x["bias_model"]), fmt(x["bias_repeat"]), fmt(x["bias_seasonal"]),
                fmt(x["cum_err_model"]), fmt(x["cum_err_repeat"]), fmt(x["cum_err_seasonal"]),
                x["beats_repeat"], x["beats_seasonal"]))
        L.append("")
    if pooled_rows:
        L += ["## Pooled by model (all scored entry-quarters)", "",
              "Entries with overlapping targets are not independent; read as a summary, not as a significance test.", "",
              "| Model | Series | n | MAE model | MAE repeat | MAE seasonal | MAPE % model | MAPE % repeat | MAPE % seasonal |",
              "|---|---|---|---|---|---|---|---|---|"]
        for model, ser, x in pooled_rows:
            L.append("| %s | %s | %d | %s | %s | %s | %s | %s | %s |" % (
                model, ser, x["n"], fmt(x["mae_model"]), fmt(x["mae_repeat"]), fmt(x["mae_seasonal"]),
                fmt(x["mape_model"], 2), fmt(x["mape_repeat"], 2), fmt(x["mape_seasonal"], 2)))
        L.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))


if __name__ == "__main__":
    main()
