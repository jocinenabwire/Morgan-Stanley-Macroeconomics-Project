"""Download the U.S. Treasury daily yield curve inputs and record their provenance."""
import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

OUT = Path(__file__).resolve().parent / "data_public"
BASE = ("https://home.treasury.gov/resource-center/data-chart-center/"
        "interest-rates/daily-treasury-rates.csv/{year}/all"
        "?type=daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv")

def main():
    OUT.mkdir(exist_ok=True)
    records = []
    for year in (2024, 2025, 2026):
        url = BASE.format(year=year)
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as reply:
            data = reply.read()
            status = reply.status
        header = next(csv.reader(data.decode("utf-8-sig").splitlines()))
        assert {"Date", "3 Mo"} <= set(header), header
        file = OUT / f"treasury_curve_{year}.csv"
        file.write_bytes(data)
        records.append((file.name, datetime.now(timezone.utc).isoformat(), url, status,
                        len(data.splitlines()) - 1, hashlib.sha256(data).hexdigest()))
    with (OUT / "download_log.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("file", "retrieved_utc", "url", "http_status", "rows", "sha256"))
        writer.writerows(records)

if __name__ == "__main__":
    main()
