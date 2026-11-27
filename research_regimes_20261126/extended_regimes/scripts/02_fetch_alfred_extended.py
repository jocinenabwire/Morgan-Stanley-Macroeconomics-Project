"""As-of ALFRED fetch for the 2014 Q2 - 2017 Q1 origins, with raw responses kept and logged.

Same request logic as research_training_20261122/followup/fetch_alfred_controls.py, with three differences:
  * origins are the 12 quarter ends 2014-06-30 ... 2017-03-31 (not 2017 Q2 onwards);
  * the observation start is 2000-01-01 (the archived fetch used 2008-01-01). The frozen control guard requires more
    than 30 quarters of each vintage, which 2008 history cannot satisfy for 2014 origins. Quarters before 2009 never
    enter a control value, so the start date does not change any value the model uses;
  * each (series, vintage) is requested on its own, so an unavailable vintage is recorded instead of stopping the run.
    ALFRED answers HTTP 404 for a series at a vintage date before the series was first published on ALFRED.
    Those cells are written to inputs/alfred_as_of_availability.csv and the origin is flagged downstream.

Every raw response is saved under inputs/raw/alfred/ and appended to inputs/download_log.csv with its SHA-256.

Usage (from the repository root):
  python3 -I research_regimes_20261126/extended_regimes/scripts/02_fetch_alfred_extended.py [--check-2017q2]
"""
import argparse
import csv
import datetime as dt
import hashlib
from io import StringIO
from pathlib import Path
from subprocess import CalledProcessError, run
from time import sleep
from urllib.parse import urlencode

SERIES = ("NFCICREDIT", "JTSJOL", "UNEMPLOY", "CIU202520A000000I")
ENDPOINT = "https://alfred.stlouisfed.org/graph/alfredgraph.csv"
COSD = "2000-01-01"
E = Path("research_regimes_20261126/extended_regimes")
RAW = E / "inputs" / "raw" / "alfred"
LOG = E / "inputs" / "download_log.csv"
AVAIL = E / "inputs" / "alfred_as_of_availability.csv"
NEW_ORIGINS = [dt.date(2014, 6, 30), dt.date(2014, 9, 30), dt.date(2014, 12, 31),
               dt.date(2015, 3, 31), dt.date(2015, 6, 30), dt.date(2015, 9, 30), dt.date(2015, 12, 31),
               dt.date(2016, 3, 31), dt.date(2016, 6, 30), dt.date(2016, 9, 30), dt.date(2016, 12, 31),
               dt.date(2017, 3, 31)]


def log_row(url, path, note):
    raw = path.read_bytes()
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    new_file = not LOG.exists()
    with LOG.open("a", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        if new_file:
            writer.writerow(["retrieved_utc", "source", "url", "local_path", "bytes", "sha256", "note"])
        writer.writerow([stamp, "ALFRED alfredgraph.csv", url, str(path), len(raw),
                         hashlib.sha256(raw).hexdigest(), note])


def request_one(code, vintage):
    """Return (status, text). status is 'ok' or 'http404'. Other failures are retried, then raised."""
    qs = urlencode({"id": code, "vintage_date": vintage.isoformat(),
                    "cosd": COSD, "coed": vintage.isoformat()}, safe=",")
    url = f"{ENDPOINT}?{qs}"
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"{code}_{vintage:%Y%m%d}.csv"
    for attempt in range(1, 6):   # the endpoint occasionally resets connections; back off and retry
        # read the HTTP status directly: curl --fail exits 56 (not 22) for a 404, so the code is taken from -w
        done = run(["curl", "--location", "--max-time", "40", "--silent", "--show-error",
                    "-o", str(path), "-w", "%{http_code}", url], capture_output=True, text=True)
        status_code = done.stdout.strip()
        if done.returncode == 0 and status_code == "200":
            raw = path.read_bytes()
            log_row(url, path, f"vintage {vintage}; cosd {COSD}; HTTP 200")
            return "ok", raw.decode("utf-8-sig")
        if done.returncode == 0 and status_code == "404":   # ALFRED: series not yet on ALFRED at this vintage
            path.write_bytes(b"")
            log_row(url, path, f"vintage {vintage}; HTTP 404: series not available at this vintage date")
            return "http404", ""
        print(f"attempt {attempt} for {code} {vintage}: curl {done.returncode}, HTTP {status_code}; retrying",
              flush=True)
        sleep(3 * attempt)
    raise RuntimeError(f"ALFRED request failed after retries: {code} {vintage}")


def _empty(path):
    path.write_bytes(b"")
    return path


def parse(text, code, vintage):
    r = csv.DictReader(StringIO(text))
    column = f"{code}_{vintage:%Y%m%d}"
    if not r.fieldnames or column not in r.fieldnames:
        raise ValueError(f"Invalid ALFRED column keys for {code} {vintage}: {r.fieldnames}")
    for row in r:
        stamp = dt.date.fromisoformat(row["observation_date"])
        if stamp < dt.date(2000, 1, 1):
            continue
        val = row[column]
        if val not in ("", ".") and stamp < vintage:
            yield code, vintage.isoformat(), stamp.isoformat(), float(val)


def fetch(origins):
    rows, avail = [], []
    for code in SERIES:
        for vintage in origins:
            status, text = request_one(code, vintage)
            avail.append((code, vintage.isoformat(), status))
            if status == "ok":
                values = list(parse(text, code, vintage))
                print(code, vintage, len(values), flush=True)
                rows.extend(values)
            else:
                print(code, vintage, "HTTP 404 (not available at this vintage)", flush=True)
            sleep(.45)
    return rows, avail


def main():
    parse_args = argparse.ArgumentParser()
    parse_args.add_argument("--check-2017q2", action="store_true",
                            help="refetch origin 2017-06-30 with the 2000 start, for comparison with the archive")
    args = parse_args.parse_args()
    if args.check_2017q2:
        rows, avail = fetch([dt.date(2017, 6, 30)])
        out = E / "inputs" / "check" / "alfred_refetch_2017Q2_cosd2000.csv"
    else:
        rows, avail = fetch(NEW_ORIGINS)
        out = E / "inputs" / "alfred_controls_vintages_2014Q2_2017Q1.csv"
        with AVAIL.open("w", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["Series", "Vintage_date", "Status"])
            writer.writerows(avail)
        missing = [(c, v) for c, v, s in avail if s != "ok"]
        print("unavailable as-of cells:", missing)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("Series", "Vintage_date", "Observation_date", "Value"))
        writer.writerows(sorted(rows))
    print(f"{len(rows)} rows written to {out}")


if __name__ == "__main__":
    main()
