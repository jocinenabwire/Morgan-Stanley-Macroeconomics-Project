#!/usr/bin/env python3
"""
Tests for freeze_forecast.py and score_log.py (run: python3 test_realtime_log.py -v).

Historical example: pretend origin 2022 Q1 and freeze the training-era forecast
final_test_protocol/dry_run/inputs/forecast_2022Q1.csv with an injected clock.
Everything happens in a temporary log directory; the real registry is checked
to be byte-identical before and after the whole run.
"""
import csv
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FREEZE = os.path.join(HERE, "freeze_forecast.py")
SCORE = os.path.join(HERE, "score_log.py")
FULL_Y9C = os.path.join(REPO, "Morgan_Stanley_PPNR_Quarterly_2009_2026.csv")
FORECAST_2022Q1 = os.path.join(REPO, "final_test_protocol", "dry_run", "inputs", "forecast_2022Q1.csv")
REAL_REGISTRY = os.path.join(HERE, "registry.csv")
REAL_FROZEN = os.path.join(HERE, "frozen")

NOW_OK = "2022-07-05T12:00:00Z"          # before the (test) deadline 2022-07-14
DEADLINE_ROWS = [
    ("2022Q2", "2022-06-30", "2022-07-14", "2022-07-14T00:00:00Z"),
    ("2022Q3", "2022-09-30", "2022-10-10", "2022-10-10T00:00:00Z"),
]
_real_before = None


def setUpModule():
    global _real_before
    _real_before = (slurp(REAL_REGISTRY), sorted(os.listdir(REAL_FROZEN)))


def tearDownModule():
    after = (slurp(REAL_REGISTRY), sorted(os.listdir(REAL_FROZEN)))
    assert after == _real_before, "the REAL registry or frozen/ folder was modified by the tests"


def run(script, *args, env_extra=None):
    env = dict(os.environ)
    env.pop("RTLOG_NOW", None)
    env.update(env_extra or {})
    p = subprocess.run([sys.executable, script] + list(args), stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, universal_newlines=True, env=env)
    return p.returncode, p.stdout, p.stderr


def slurp(path, mode="rb"):
    with open(path, mode) as fh:
        return fh.read()


def spit(path, data, mode="wb"):
    with open(path, mode) as fh:
        fh.write(data)


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def truncated_y9c(dest, last_date):
    with open(FULL_Y9C, newline="") as fh, open(dest, "w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        r = csv.reader(fh)
        header = next(r)
        w.writerow(header)
        for row in r:
            if row[0] <= last_date:
                w.writerow(row)


def actual_bn(date):
    """Independent read of the Y-9C file: dict II, IE, NIR, NIE in USD bn."""
    for r in read_csv(FULL_Y9C):
        if r["Date"] == date:
            return dict((k, float(r[c]) / 1e6) for k, c in (
                ("II", "Total interest income"), ("IE", "Total interest expense"),
                ("NIR", "Total noninterest income"), ("NIE", "Total noninterest expense")))
    raise KeyError(date)


def ppnr(r):
    return r["II"] - r["IE"] + r["NIR"] - r["NIE"]


class LogTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rtlog_test_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.log = os.path.join(self.tmp, "log")
        os.makedirs(self.log)
        with open(os.path.join(self.log, "deadlines.csv"), "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["target_quarter", "quarter_end", "earnings_release_date", "deadline_utc", "basis",
                        "source", "y9c_due_date", "y9c_expected_public_approx"])
            for q, qe, rel, dl in DEADLINE_ROWS:
                w.writerow([q, qe, rel, dl, "test", "test", "", ""])
        self.y9c_origin = os.path.join(self.tmp, "y9c_to_2022Q1.csv")
        truncated_y9c(self.y9c_origin, "2022-03-31")

    def freeze(self, forecast=FORECAST_2022Q1, now=NOW_OK, y9c=None, origin="2022Q1", extra=()):
        return run(FREEZE, "--forecast-file", forecast, "--origin", origin, "--model-version", "t1",
                   "--data-cutoff-note", "test", "--log-dir", self.log, "--now", now,
                   "--y9c-file", y9c or self.y9c_origin, *extra)

    def registry(self):
        p = os.path.join(self.log, "registry.csv")
        return read_csv(p) if os.path.exists(p) else []

    def frozen_files(self):
        d = os.path.join(self.log, "frozen")
        return sorted(os.listdir(d)) if os.path.exists(d) else []

    def score(self, y9c=FULL_Y9C, extra=("--allow-injected-clock",)):
        out = os.path.join(self.tmp, "out")
        code, so, se = run(SCORE, "--log-dir", self.log, "--outdir", out, "--y9c-file", y9c,
                           "--now", "2027-01-01T00:00:00Z", *extra)
        sb = read_csv(os.path.join(out, "scoreboard.csv"))
        return code, so, se, sb, out

    def assertRefused(self, res, text=None):
        code, so, se = res
        self.assertEqual(code, 2, msg=(so, se))
        self.assertIn("REFUSED", se)
        if text:
            self.assertIn(text, se)
        self.assertEqual(self.registry(), [], "registry must stay empty after a refusal")
        self.assertEqual(self.frozen_files(), [], "nothing may be written after a refusal")

    def bad_forecast(self, name, edit):
        """Copy the 2022Q1 forecast, applying edit(rows, fieldnames) -> (rows, fieldnames)."""
        rows = read_csv(FORECAST_2022Q1)
        fields = list(rows[0].keys())
        rows, fields = edit(rows, fields)
        p = os.path.join(self.tmp, name)
        with open(p, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        return p


class FreezeTests(LogTestCase):
    def test_freeze_success_writes_everything(self):
        code, so, se = self.freeze()
        self.assertEqual(code, 0, msg=(so, se))
        reg = self.registry()
        self.assertEqual(len(reg), 1)
        r = reg[0]
        self.assertEqual(r["origin_quarter"], "2022Q1")
        self.assertEqual(r["first_target_quarter"], "2022Q2")
        self.assertEqual(r["horizon_quarters"], "9")
        self.assertEqual(r["freeze_utc"], NOW_OK)
        self.assertEqual(r["deadline_utc"], "2022-07-14T00:00:00Z")
        self.assertEqual(r["git_commit_at_freeze"], "")
        frozen = os.path.join(self.log, r["forecast_file"])
        self.assertEqual(slurp(frozen), slurp(FORECAST_2022Q1))
        self.assertEqual(hashlib.sha256(slurp(frozen)).hexdigest(), r["forecast_sha256"])
        self.assertIn("now_override=1", r["notes"])
        self.assertEqual(len(self.frozen_files()), 2)

    def test_benchmarks_are_origin_actuals(self):
        self.assertEqual(self.freeze()[0], 0)
        rid = self.registry()[0]["forecast_id"]
        rows = read_csv(os.path.join(self.log, "frozen", rid + ".benchmarks.csv"))
        self.assertEqual(len(rows), 18)
        q1 = actual_bn("2022-03-31")
        rep = [r for r in rows if r["Benchmark"] == "repeat_last"]
        sea = dict((r["Date"], r) for r in rows if r["Benchmark"] == "seasonal_repeat")
        for r in rep:
            for k in ("II", "IE", "NIR", "NIE"):
                self.assertAlmostEqual(float(r[k]), q1[k], places=9)
        # h=1 (2022Q2) -> 2021Q2 ; h=4 (2023Q1) -> 2022Q1 ; h=5 (2023Q2) -> 2021Q2 (t-8: 2022Q2 is unknown at origin) ; h=9 (2024Q2) -> 2021Q2 (t-12)
        for tgt, src in (("2022-06-30", "2021-06-30"), ("2023-03-31", "2022-03-31"),
                         ("2023-06-30", "2021-06-30"), ("2024-06-30", "2021-06-30")):
            a = actual_bn(src)
            for k in ("II", "IE", "NIR", "NIE"):
                self.assertAlmostEqual(float(sea[tgt][k]), a[k], places=9, msg=(tgt, src, k))

    def test_refuses_late_freeze(self):
        for late in ("2022-07-14T00:00:00Z", "2022-07-14T12:30:00Z", "2022-09-01T00:00:00Z"):
            self.assertRefused(self.freeze(now=late), "too late")

    def test_accepts_last_second_before_deadline(self):
        self.assertEqual(self.freeze(now="2022-07-13T23:59:59Z")[0], 0)

    def test_refuses_when_outcome_already_present(self):
        self.assertRefused(self.freeze(y9c=FULL_Y9C), "outcome already present")
        partial = os.path.join(self.tmp, "y9c_to_2022Q2.csv")
        truncated_y9c(partial, "2022-06-30")
        self.assertRefused(self.freeze(y9c=partial), "outcome already present")

    def test_refuses_when_origin_missing(self):
        short = os.path.join(self.tmp, "y9c_to_2021Q4.csv")
        truncated_y9c(short, "2021-12-31")
        self.assertRefused(self.freeze(y9c=short), "origin")

    def test_refuses_first_target_not_origin_plus_one(self):
        self.assertRefused(self.freeze(origin="2021Q4"), "quarter after origin")

    def test_refuses_bad_identity(self):
        def ppnr_off(rows, f):
            rows = [dict(r) for r in rows]
            for r in rows:
                r["PPNR"] = str(float(r["II"]) - float(r["IE"]) + float(r["NIR"]) - float(r["NIE"]))
            rows[3]["PPNR"] = str(float(rows[3]["PPNR"]) + 0.01)
            return rows, f + ["PPNR"]
        self.assertRefused(self.freeze(forecast=self.bad_forecast("ppnr_off.csv", ppnr_off)), "identity violated")

        def nii_off(rows, f):
            rows = [dict(r) for r in rows]
            for r in rows:
                r["NII"] = str(float(r["II"]) - float(r["IE"]) + 0.5)
            return rows, f + ["NII"]
        self.assertRefused(self.freeze(forecast=self.bad_forecast("nii_off.csv", nii_off)), "identity violated")

    def test_good_identity_columns_are_accepted(self):
        def good(rows, f):
            rows = [dict(r) for r in rows]
            for r in rows:
                nii = float(r["II"]) - float(r["IE"])
                r["NII"] = repr(nii)
                r["PPNR"] = repr(nii + float(r["NIR"]) - float(r["NIE"]))
            return rows, f + ["NII", "PPNR"]
        self.assertEqual(self.freeze(forecast=self.bad_forecast("good_cols.csv", good))[0], 0)

    def test_refuses_malformed_files(self):
        def gap(rows, f):
            return rows[:3] + rows[4:], f
        self.assertRefused(self.freeze(forecast=self.bad_forecast("gap.csv", gap)), "consecutive")

        def thousands(rows, f):
            rows = [dict(r) for r in rows]
            for r in rows:
                r["II"] = str(float(r["II"]) * 1e6)
            return rows, f
        self.assertRefused(self.freeze(forecast=self.bad_forecast("thousands.csv", thousands)), "unit")

        def notq(rows, f):
            rows = [dict(r) for r in rows]
            rows[0]["Date"] = "2022-06-29"
            return rows, f
        self.assertRefused(self.freeze(forecast=self.bad_forecast("notq.csv", notq)), "quarter end")

        def twomodels(rows, f):
            rows = [dict(r) for r in rows]
            rows[1]["Model"] = "other"
            return rows, f
        self.assertRefused(self.freeze(forecast=self.bad_forecast("two.csv", twomodels)), "exactly one")

        def nan(rows, f):
            rows = [dict(r) for r in rows]
            rows[2]["NIE"] = "nan"
            return rows, f
        self.assertRefused(self.freeze(forecast=self.bad_forecast("nan.csv", nan)), "non-finite")

        def nocol(rows, f):
            return [dict((k, v) for k, v in r.items() if k != "NIE") for r in rows], [c for c in f if c != "NIE"]
        self.assertRefused(self.freeze(forecast=self.bad_forecast("nocol.csv", nocol)), "lacks columns")

    def test_refuses_missing_deadline_row(self):
        os.remove(os.path.join(self.log, "deadlines.csv"))
        with open(os.path.join(self.log, "deadlines.csv"), "w") as fh:
            fh.write("target_quarter,quarter_end,earnings_release_date,deadline_utc,basis,source,"
                     "y9c_due_date,y9c_expected_public_approx\n")
        self.assertRefused(self.freeze(), "no deadline")

    def test_never_overwrites(self):
        self.assertEqual(self.freeze(extra=("--forecast-id", "fixed_id"))[0], 0)
        before = slurp(os.path.join(self.log, "registry.csv"))
        frozen_before = slurp(os.path.join(self.log, "frozen", "fixed_id.csv"))
        res = self.freeze(extra=("--forecast-id", "fixed_id"))
        self.assertEqual(res[0], 2)
        self.assertIn("already", res[2])
        self.assertEqual(slurp(os.path.join(self.log, "registry.csv")), before)
        self.assertEqual(slurp(os.path.join(self.log, "frozen", "fixed_id.csv")), frozen_before)

    def test_correction_is_a_new_entry(self):
        self.assertEqual(self.freeze(extra=("--forecast-id", "first"))[0], 0)
        self.assertEqual(self.freeze(now="2022-07-06T12:00:00Z",
                                     extra=("--forecast-id", "second", "--supersedes", "first"))[0], 0)
        reg = self.registry()
        self.assertEqual([r["forecast_id"] for r in reg], ["first", "second"])
        self.assertIn("supersedes=first", reg[1]["notes"])

    def test_injected_clock_refused_on_real_log(self):
        before = slurp(REAL_REGISTRY)
        code, so, se = run(FREEZE, "--forecast-file", FORECAST_2022Q1, "--origin", "2022Q1", "--model-version", "t",
                           "--now", NOW_OK, "--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("injected clock", se)
        code, so, se = run(FREEZE, "--forecast-file", FORECAST_2022Q1, "--origin", "2022Q1", "--model-version", "t",
                           "--dry-run", env_extra={"RTLOG_NOW": NOW_OK})
        self.assertEqual(code, 2)
        self.assertEqual(slurp(REAL_REGISTRY), before)

    def test_real_log_refuses_historical_forecast_without_clock(self):
        # real clock is after the 2026Q4 deadline's neighbours? No: the file's first target is 2022Q2,
        # which has no row in the real deadlines.csv, so it must be refused.
        code, so, se = run(FREEZE, "--forecast-file", FORECAST_2022Q1, "--origin", "2022Q1",
                           "--model-version", "t", "--dry-run")
        self.assertEqual(code, 2)

    def test_dry_run_writes_nothing(self):
        res = self.freeze(extra=("--dry-run",))
        self.assertEqual(res[0], 0, msg=res)
        self.assertEqual(self.registry(), [])
        self.assertEqual(self.frozen_files(), [])

    def test_code_hash_recorded(self):
        code, so, se = self.freeze(extra=("--code-file", FREEZE))
        self.assertEqual(code, 0, msg=(so, se))
        self.assertEqual(self.registry()[0]["code_sha256"], hashlib.sha256(slurp(FREEZE)).hexdigest())


class ScoreTests(LogTestCase):
    def setUp(self):
        super().setUp()
        self.assertEqual(self.freeze()[0], 0)

    def test_full_scoring_matches_independent_calculation(self):
        code, so, se, sb, out = self.score()
        self.assertEqual(code, 0, msg=(so, se))
        fc = read_csv(FORECAST_2022Q1)
        q = [r for r in sb if r["row_type"] == "quarter" and r["series"] == "PPNR"]
        self.assertEqual(len(q), 9)
        errs, ref = [], actual_bn("2022-03-31")
        for r, f in zip(q, fc):
            act = actual_bn(f["Date"])
            fp = float(f["II"]) - float(f["IE"]) + float(f["NIR"]) - float(f["NIE"])
            self.assertAlmostEqual(float(r["actual"]), ppnr(act), places=5)
            self.assertAlmostEqual(float(r["model_err"]), fp - ppnr(act), places=5)
            self.assertAlmostEqual(float(r["repeat_err"]), ppnr(ref) - ppnr(act), places=5)
            errs.append(fp - ppnr(act))
        cum = [r for r in sb if r["row_type"] == "cumulative_to_date" and r["series"] == "PPNR"][0]
        self.assertEqual(cum["target_quarter"], "through 2024Q2")
        self.assertEqual(cum["n_quarters"], "9")
        self.assertAlmostEqual(float(cum["model_err"]), sum(errs), places=4)
        self.assertAlmostEqual(float(cum["model_mae"]), sum(abs(e) for e in errs) / 9, places=5)
        self.assertAlmostEqual(float(cum["model_bias"]), sum(errs) / 9, places=5)
        # seasonal benchmark: latest known same quarter = t-1y (h<=4), t-2y (h 5-8), t-3y (h 9); independent
        sea = []
        for h, f in enumerate(fc, start=1):
            y, m = int(f["Date"][:4]), f["Date"][5:]
            src = "%d-%s" % (y - (h + 3) // 4, m)
            sea.append(ppnr(actual_bn(src)) - ppnr(actual_bn(f["Date"])))
        self.assertAlmostEqual(float(cum["seasonal_err"]), sum(sea), places=4)
        self.assertTrue(os.path.exists(os.path.join(out, "scoreboard.md")))
        md = slurp(os.path.join(out, "scoreboard.md"), "r")
        self.assertIn("through 2024Q2", md)
        self.assertIn("OK", md)

    def test_scoring_grows_as_quarters_arrive(self):
        for last, n in (("2022-06-30", 1), ("2022-09-30", 2), ("2023-03-31", 4)):
            part = os.path.join(self.tmp, "y9c_%s.csv" % last)
            truncated_y9c(part, last)
            code, so, se, sb, out = self.score(y9c=part)
            self.assertEqual(code, 0, msg=(so, se))
            cum = [r for r in sb if r["row_type"] == "cumulative_to_date" and r["series"] == "PPNR"][0]
            self.assertEqual(cum["n_quarters"], str(n))

    def test_no_outcomes_yet_means_nothing_scored(self):
        code, so, se, sb, out = self.score(y9c=self.y9c_origin)
        self.assertEqual(code, 0)
        self.assertEqual(sb, [])
        self.assertIn("Waiting for outcomes", slurp(os.path.join(out, "scoreboard.md"), "r"))

    def test_frozen_files_untouched_by_scoring(self):
        rid = self.registry()[0]["forecast_id"]
        paths = [os.path.join(self.log, "frozen", rid + s) for s in (".csv", ".benchmarks.csv")]
        before = [slurp(p) for p in paths]
        reg_before = slurp(os.path.join(self.log, "registry.csv"))
        self.score()
        self.assertEqual([slurp(p) for p in paths], before)
        self.assertEqual(slurp(os.path.join(self.log, "registry.csv")), reg_before)

    def test_tampered_forecast_is_flagged_and_not_scored(self):
        rid = self.registry()[0]["forecast_id"]
        p = os.path.join(self.log, "frozen", rid + ".csv")
        data = slurp(p).replace(b"3.1484061274914", b"3.1484061274915")
        self.assertNotEqual(data, slurp(p))
        spit(p, data)
        code, so, se, sb, out = self.score()
        self.assertEqual(code, 1)
        self.assertIn("TAMPERED", so)
        self.assertEqual(sb, [])
        self.assertIn("FAILED - not scored", slurp(os.path.join(out, "scoreboard.md"), "r"))

    def test_tampered_registry_hash_is_flagged(self):
        reg_path = os.path.join(self.log, "registry.csv")
        rows = self.registry()
        rows[0]["forecast_sha256"] = "0" * 64
        with open(reg_path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        code, so, se, sb, out = self.score()
        self.assertEqual(code, 1)
        self.assertIn("TAMPERED", so)

    def test_tampered_benchmarks_are_flagged(self):
        rid = self.registry()[0]["forecast_id"]
        p = os.path.join(self.log, "frozen", rid + ".benchmarks.csv")
        txt = slurp(p, "r").splitlines()
        parts = txt[1].split(",")
        parts[2] = repr(float(parts[2]) + 1.0)
        txt[1] = ",".join(parts)
        spit(p, "\n".join(txt) + "\n", "w")
        code, so, se, sb, out = self.score()
        self.assertEqual(code, 1)
        self.assertIn("benchmark file hash differs", so)
        self.assertEqual(sb, [])

    def test_deleted_frozen_file_is_flagged(self):
        rid = self.registry()[0]["forecast_id"]
        os.remove(os.path.join(self.log, "frozen", rid + ".csv"))
        code, so, se, sb, out = self.score()
        self.assertEqual(code, 1)
        self.assertIn("missing", so)

    def test_late_entry_in_registry_is_flagged(self):
        reg_path = os.path.join(self.log, "registry.csv")
        rows = self.registry()
        rows[0]["freeze_utc"] = "2022-07-20T00:00:00Z"
        with open(reg_path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        code, so, se, sb, out = self.score()
        self.assertEqual(code, 1)
        self.assertIn("LATE", so)

    def test_loosened_registry_deadline_does_not_help(self):
        reg_path = os.path.join(self.log, "registry.csv")
        rows = self.registry()
        rows[0]["freeze_utc"] = "2022-07-20T00:00:00Z"
        rows[0]["deadline_utc"] = "2022-12-31T00:00:00Z"     # edited to hide lateness
        with open(reg_path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        code, so, se, sb, out = self.score()
        self.assertEqual(code, 1)
        self.assertIn("LATE", so)

    def test_injected_clock_entries_need_explicit_flag(self):
        code, so, se, sb, out = self.score(extra=())
        self.assertEqual(code, 1)
        self.assertIn("injected clock", so)
        self.assertEqual(sb, [])

    def test_outcome_seen_at_freeze_is_flagged(self):
        reg_path = os.path.join(self.log, "registry.csv")
        rows = self.registry()
        rows[0]["notes"] = rows[0]["notes"].replace("y9c_latest=2022-03-31", "y9c_latest=2022-06-30")
        with open(reg_path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        code, so, se, sb, out = self.score()
        self.assertEqual(code, 1)
        self.assertIn("already contained", so)

    def test_tampered_entry_does_not_block_clean_entry(self):
        self.assertEqual(self.freeze(now="2022-07-06T00:00:00Z", extra=("--forecast-id", "second"))[0], 0)
        rid = self.registry()[0]["forecast_id"]
        p = os.path.join(self.log, "frozen", rid + ".csv")
        spit(p, b"\n", "ab")
        code, so, se, sb, out = self.score()
        self.assertEqual(code, 1)
        ids = set(r["forecast_id"] for r in sb)
        self.assertEqual(ids - {""}, {"second"})


@unittest.skipUnless(shutil.which("git"), "git not installed")
class GitTests(LogTestCase):
    def git(self, *args):
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@t")
        return subprocess.run(["git", "-C", self.log] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, env=env, check=True).stdout.strip()

    def test_record_commit_fills_only_the_blank_cell(self):
        self.git("init", "-q")
        self.assertEqual(self.freeze(extra=("--forecast-id", "g1"))[0], 0)
        res = run(FREEZE, "--log-dir", self.log, "--record-commit", "g1")
        self.assertEqual(res[0], 2, "must refuse while the frozen file is not committed")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "freeze g1")
        commit = self.git("rev-parse", "HEAD")
        before = self.registry()[0]
        res = run(FREEZE, "--log-dir", self.log, "--record-commit", "g1")
        self.assertEqual(res[0], 0, msg=res)
        after = self.registry()[0]
        self.assertEqual(after["git_commit_at_freeze"], commit)
        for k in before:
            if k != "git_commit_at_freeze":
                self.assertEqual(before[k], after[k], k)
        res = run(FREEZE, "--log-dir", self.log, "--record-commit", "g1")
        self.assertEqual(res[0], 2, "second fill must be refused")

    def test_scorer_reports_git_evidence(self):
        self.git("init", "-q")
        self.assertEqual(self.freeze()[0], 0)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "freeze")
        code, so, se, sb, out = self.score()
        md = slurp(os.path.join(out, "scoreboard.md"), "r")
        # committed now (2020s) which is after the 2022 test deadline -> warning, not a failure
        self.assertEqual(code, 0)
        self.assertIn("committed", md)
        self.assertIn("after deadline", md)


if __name__ == "__main__":
    unittest.main()
