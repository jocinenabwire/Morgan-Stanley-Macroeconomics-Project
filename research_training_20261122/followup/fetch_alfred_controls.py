"""Fetch the public ALFRED versions of four controls at the project origins."""
import argparse
from calendar import monthrange
import csv
from datetime import date
from io import StringIO
from pathlib import Path
from subprocess import run
from time import sleep
from urllib.parse import urlencode

SERIES = ("NFCICREDIT", "JTSJOL", "UNEMPLOY", "CIU202520A000000I")
ENDPOINT = "https://alfred.stlouisfed.org/graph/alfredgraph.csv"


def quarter_end(number):
    year, quarter = divmod(number, 4)
    month = (quarter + 1) * 3
    return date(year, month, monthrange(year, month)[1])


def fetch(code, dates):
    qs = urlencode({
        "id": ",".join([code] * len(dates)),
        "vintage_date": ",".join(d.isoformat() for d in dates),
        "cosd": "2008-01-01", "coed": dates[-1].isoformat(),
    }, safe=",")
    url = f"{ENDPOINT}?{qs}"
    raw = run(["curl", "--fail", "--location", "--max-time", "25", "--retry", "1",
               "--silent", "--show-error", url], check=True, capture_output=True).stdout.decode("utf-8-sig")
    r = csv.DictReader(StringIO(raw))
    expected = {f"{code}_{d:%Y%m%d}": d for d in dates}
    if not r.fieldnames or set(expected) - set(r.fieldnames):
        raise ValueError(f"Invalid ALFRED column keys for {code}: {r.fieldnames}")
    for row in r:
        stamp = date.fromisoformat(row["observation_date"])
        if stamp < date(2008, 1, 1):
            continue
        for column, vintage in expected.items():
            val = row[column]
            if val not in ("", ".") and stamp < vintage:
                yield code, vintage.isoformat(), stamp.isoformat(), float(val)


def main():
    parse = argparse.ArgumentParser()
    parse.add_argument("output", type=Path)
    args = parse.parse_args()
    origins = [quarter_end(n) for n in range(2017 * 4 + 1, 2022 * 4 + 1)]
    origins.append(date(2024, 6, 30))
    rows = []
    for code in SERIES:
        for start in range(0, len(origins), 3):
            values = list(fetch(code, origins[start:start + 3]))
            print(code, origins[start], len(values), flush=True)
            rows.extend(values)
            sleep(.45)
    keys = {(code, vintage) for code, vintage, _, _ in rows}
    if len(keys) != len(SERIES) * len(origins):
        raise ValueError("Missing vintage for one or more series.")
    with args.output.open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(("Series", "Vintage_date", "Observation_date", "Value"))
        writer.writerows(sorted(rows))


if __name__ == "__main__":
    main()
