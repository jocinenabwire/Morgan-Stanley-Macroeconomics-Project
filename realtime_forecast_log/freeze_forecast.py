#!/usr/bin/env python3
"""
freeze_forecast.py -- freeze one Morgan Stanley PPNR forecast in the real-time log.

    python3 realtime_forecast_log/freeze_forecast.py \
        --forecast-file my_forecast.csv --origin 2026Q3 --model-version 1.0 \
        --data-cutoff-note "Y-9C through 2026Q3; macro vintage 2026-11-20"

The forecast CSV has columns Model, Date, II, IE, NIR, NIE (USD bn), one model,
consecutive quarter-ends starting the quarter after --origin. Optional NII and
PPNR columns must satisfy NII = II - IE and PPNR = II - IE + NIR - NIE.

The script REFUSES (writes nothing) if
  * the file is malformed, has a unit problem or violates the identities,
  * now >= the deadline of the first target quarter (Morgan Stanley's earnings
    release, see deadlines.csv),
  * the Y-9C data already contain any target quarter, or lack the origin,
  * the first target is not origin + 1 quarter,
  * the forecast_id or a frozen file already exists (nothing is ever overwritten).

On success it copies the file to frozen/<forecast_id>.csv (byte for byte),
writes frozen/<forecast_id>.benchmarks.csv (repeat-last and seasonal-repeat from
the origin-quarter actuals), hashes both and appends one line to registry.csv.

Test hook: --now (or env RTLOG_NOW) injects the clock. It is refused when the
log directory is this script's own directory (the real log), and such entries
are flagged now_override=1 in the registry notes.

--record-commit <forecast_id> fills the blank git_commit_at_freeze cell of one
registry row from git (the first commit that added the frozen file). It touches
no other cell and refuses if the cell is already filled.

Python 3, standard library only.
"""
import argparse
import csv
import os
import re
import subprocess
import sys

import rtlog_common as C


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:40] or "model"


def combined_code_hash(paths):
    if not paths:
        return ""
    if len(paths) == 1:
        return C.sha256_file(paths[0])
    lines = sorted("%s  %s" % (C.sha256_file(p), os.path.basename(p)) for p in paths)
    return C.sha256_bytes(("\n".join(lines) + "\n").encode())


def git_first_commit(log_dir, relpath):
    """(commit, error). First commit that added relpath, only if the file is
    tracked and unmodified."""
    try:
        st = subprocess.run(["git", "-C", log_dir, "status", "--porcelain", "--", relpath],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if st.returncode != 0:
            return None, "git status failed (is %s inside a git repository?)" % log_dir
        if st.stdout.decode().strip():
            return None, "%s is not committed or has changes: commit it first" % relpath
        lg = subprocess.run(["git", "-C", log_dir, "log", "--diff-filter=A", "--format=%H", "--", relpath],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        commits = [x for x in lg.stdout.decode().split() if x]
        if lg.returncode != 0 or not commits:
            return None, "no commit adds %s" % relpath
        return commits[-1], None
    except Exception as exc:
        return None, "git failed: %s" % exc


def record_commit(log_dir, forecast_id):
    reg_path = os.path.join(log_dir, "registry.csv")
    C.check_registry_header(reg_path)
    rows = C.read_registry(reg_path)
    hit = [r for r in rows if r["forecast_id"] == forecast_id]
    if len(hit) != 1:
        raise C.Refused("forecast_id %r not found exactly once in the registry" % forecast_id)
    row = hit[0]
    if row["git_commit_at_freeze"].strip():
        raise C.Refused("git_commit_at_freeze of %s is already filled; it is never changed" % forecast_id)
    commit, err = git_first_commit(log_dir, row["forecast_file"])
    if err:
        raise C.Refused(err)
    row["git_commit_at_freeze"] = commit
    tmp = reg_path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=C.REGISTRY_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, reg_path)
    print("recorded git_commit_at_freeze %s for %s" % (commit, forecast_id))


def freeze(a):
    log_dir = os.path.abspath(a.log_dir)
    real = os.path.realpath(log_dir) == os.path.realpath(C.HERE)
    now_text = a.now or os.environ.get("RTLOG_NOW")
    override = bool(now_text)
    if override and real:
        raise C.Refused("an injected clock (--now / RTLOG_NOW) is not allowed on the real log")
    now = C.parse_utc(now_text) if override else C.utcnow()

    origin = C.parse_quarter(a.origin)
    with open(a.forecast_file, "rb") as fh:
        data = fh.read()
    model, recs = C.parse_forecast_bytes(data)
    if a.model_name and a.model_name != model:
        raise C.Refused("--model-name %r differs from the Model column %r" % (a.model_name, model))
    targets = [d for d, _ in recs]
    first = targets[0]
    if first != C.add_quarters(origin, 1):
        raise C.Refused("first target %s is not the quarter after origin %s" % (C.qlabel(first), C.qlabel(origin)))

    # deadline: Morgan Stanley earnings release of the first target quarter
    dl_path = a.deadlines or os.path.join(log_dir, "deadlines.csv")
    deadlines = C.load_deadlines(dl_path)
    if first not in deadlines:
        raise C.Refused("no deadline for target %s in %s: add the row first" % (C.qlabel(first), dl_path))
    deadline = deadlines[first]["deadline"]
    if now >= deadline:
        raise C.Refused("too late: now %s >= deadline %s for first target %s (earnings release %s)" % (
            C.fmt_utc(now), C.fmt_utc(deadline), C.qlabel(first), deadlines[first]["release"]))

    # outcomes must not be public in the project's Y-9C data
    y9c_path = a.y9c_file or C.DEFAULT_Y9C
    y9c = C.load_y9c(y9c_path)
    present = [C.qlabel(d) for d in targets if d in y9c]
    if present:
        raise C.Refused("outcome already present in %s for target quarter(s) %s" % (
            os.path.basename(y9c_path), ", ".join(present)))
    bench = C.make_benchmarks(origin, targets, y9c)   # also checks the origin is present
    y9c_latest = max(y9c)

    code_paths = a.code_file or []
    for p in code_paths:
        if not os.path.isfile(p):
            raise C.Refused("--code-file %s not found" % p)
    code_hash = combined_code_hash(code_paths)

    forecast_id = a.forecast_id or "%s_%s_v%s_%s" % (
        slug(model), C.qlabel(origin), slug(a.model_version), now.strftime("%Y%m%dT%H%M%SZ"))
    if not re.fullmatch(r"[A-Za-z0-9._-]+", forecast_id):
        raise C.Refused("forecast_id may contain only letters, digits, . _ -")

    reg_path = os.path.join(log_dir, "registry.csv")
    frozen_dir = os.path.join(log_dir, "frozen")
    os.makedirs(frozen_dir, exist_ok=True)
    if not os.path.exists(reg_path):
        with open(reg_path, "x", newline="", encoding="utf-8") as fh:
            csv.writer(fh, lineterminator="\n").writerow(C.REGISTRY_COLUMNS)
    C.check_registry_header(reg_path)
    if any(r["forecast_id"] == forecast_id for r in C.read_registry(reg_path)):
        raise C.Refused("forecast_id %s is already in the registry" % forecast_id)
    rel_fc = "frozen/%s.csv" % forecast_id
    rel_bm = "frozen/%s.benchmarks.csv" % forecast_id
    fc_path, bm_path = os.path.join(log_dir, rel_fc), os.path.join(log_dir, rel_bm)
    if os.path.exists(fc_path) or os.path.exists(bm_path):
        raise C.Refused("frozen file for %s already exists: nothing is overwritten" % forecast_id)

    bm_bytes = C.benchmarks_csv_text(bench, targets).encode()
    fhash, bhash = C.sha256_bytes(data), C.sha256_bytes(bm_bytes)
    notes = "y9c_latest=%s; y9c_sha256=%s; benchmarks_sha256=%s; now_override=%d" % (
        y9c_latest.isoformat(), C.sha256_file(y9c_path), bhash, 1 if override else 0)
    if a.supersedes:
        notes += "; supersedes=%s" % a.supersedes
    if a.notes:
        notes += " | " + a.notes.replace("\n", " ")
    row = {"forecast_id": forecast_id, "model_name": model, "model_version": a.model_version,
           "origin_quarter": C.qlabel(origin), "data_cutoff_note": a.data_cutoff_note or "",
           "first_target_quarter": C.qlabel(first), "horizon_quarters": len(targets),
           "freeze_utc": C.fmt_utc(now), "deadline_utc": C.fmt_utc(deadline),
           "forecast_file": rel_fc, "forecast_sha256": fhash, "code_sha256": code_hash,
           "git_commit_at_freeze": "", "notes": notes}

    if a.dry_run:
        print("DRY RUN: all checks passed; nothing written. Would freeze %s" % forecast_id)
        return row
    with open(fc_path, "xb") as fh:
        fh.write(data)
    with open(bm_path, "xb") as fh:
        fh.write(bm_bytes)
    with open(reg_path, "rb") as fh:
        raw = fh.read()
    with open(reg_path, "a", newline="", encoding="utf-8") as fh:
        if raw and not raw.endswith(b"\n"):
            fh.write("\n")
        csv.DictWriter(fh, fieldnames=C.REGISTRY_COLUMNS, lineterminator="\n").writerow(row)
    print("FROZEN %s" % forecast_id)
    print("  model %s v%s | origin %s | targets %s..%s (%d quarters)" % (
        model, a.model_version, C.qlabel(origin), C.qlabel(first), C.qlabel(targets[-1]), len(targets)))
    print("  freeze %s < deadline %s" % (C.fmt_utc(now), C.fmt_utc(deadline)))
    print("  forecast sha256   %s" % fhash)
    print("  benchmarks sha256 %s" % bhash)
    if not real:
        print("  (log dir %s is not the real log)" % log_dir)
    print("NEXT STEP: git add %s %s registry.csv && git commit  (then --record-commit %s)" % (
        rel_fc, rel_bm, forecast_id))
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--forecast-file")
    ap.add_argument("--origin", help="last realized quarter, e.g. 2026Q3")
    ap.add_argument("--model-version")
    ap.add_argument("--model-name", help="optional; must equal the Model column")
    ap.add_argument("--data-cutoff-note", default="", help="free text: what data the model saw")
    ap.add_argument("--code-file", action="append", help="model code to hash (repeatable)")
    ap.add_argument("--forecast-id", help="default: <model>_<origin>_v<version>_<UTC time>")
    ap.add_argument("--supersedes", help="forecast_id this entry corrects (it stays in the log)")
    ap.add_argument("--notes", default="")
    ap.add_argument("--log-dir", default=C.HERE)
    ap.add_argument("--deadlines", help="default: <log-dir>/deadlines.csv")
    ap.add_argument("--y9c-file", help="default: the project's Morgan_Stanley_PPNR_Quarterly_2009_2026.csv")
    ap.add_argument("--now", help="TEST ONLY: injected UTC clock, refused on the real log")
    ap.add_argument("--dry-run", action="store_true", help="run all checks, write nothing")
    ap.add_argument("--record-commit", metavar="FORECAST_ID")
    a = ap.parse_args()
    try:
        if a.record_commit:
            record_commit(os.path.abspath(a.log_dir), a.record_commit)
            return
        for k in ("forecast_file", "origin", "model_version"):
            if not getattr(a, k):
                ap.error("--%s is required" % k.replace("_", "-"))
        freeze(a)
    except C.Refused as exc:
        C.die(str(exc))
    except FileNotFoundError as exc:
        C.die("file not found: %s" % exc)


if __name__ == "__main__":
    main()
