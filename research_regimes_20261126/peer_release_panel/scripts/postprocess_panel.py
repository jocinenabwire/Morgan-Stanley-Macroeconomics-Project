#!/usr/bin/env python3
"""Add plausibility flags and a value_status to peer_release_panel.csv (run after build_panel_v2.py).

A value is flagged when it is negative for a size line, or lies outside 0.4x-2.5x the median of the
same bank-series across all located quarters (the bank-series needs at least 8 values). Flagged values
stay in the file, with value_status = candidate_outlier_excluded_pending_review, and are not used.
Unflagged values are candidate_unverified until a spot-check against the cited exhibit sets them to
spot_checked_match (see CHANGELOG.md; spot-check results are recorded there, not inferred here).
"""
import csv
import statistics
import sys
from pathlib import Path

SIZE_SERIES = {"net_interest_revenue", "noninterest_revenue", "noninterest_expense", "investment_banking_fees"}
SPOT_CHECKED = {  # (bank, fiscal_quarter, series) -> note; each was read against the cited exhibit row
    ("MS", "2024Q4", "net_interest_revenue"): "T19R15 'Net interest' 2,552, first (4Q24) column; = interest income 13,491 - interest expense 10,939 in the same table",
    ("MS", "2024Q4", "investment_banking_fees"): "T19R6 'Investment banking' 1,791, 4Q24 column, consolidated quarter table",
    ("GS", "2024Q4", "net_interest_revenue"): "T27R12 'Net interest income' 2,345, 4Q24 column (current quarter first)",
    ("JPM", "2024Q4", "noninterest_revenue"): "T4R16 'Noninterest revenue' 19,418, 4Q24 first column",
    ("C", "2024Q4", "net_interest_revenue"): "supplement T15R7 trend, 5th column = 4Q24 13,733; NII + NIR 5,848 = total revenue 19,581 (earnings release T2R2)",
    ("C", "2024Q4", "noninterest_expense"): "supplement T15R33 trend 5th column = 4Q24 13,186; = earnings release T2R3 'Total operating expenses' 4Q24",
    ("GS", "2019Q2", "noninterest_expense"): "T30R24 'Total operating expenses' 6,120, current quarter first",
    ("MS", "2016Q2", "noninterest_revenue"): "T35R10 'Total non-interest revenues' 7,996, current quarter first",
    ("JPM", "2014Q1", "net_interest_revenue"): "supplement T11R18 'Net interest income' 10,667, 1Q14 first column",
}


def main(out_dir: Path):
    path = out_dir / "peer_release_panel.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    fields = list(rows[0].keys())
    for extra in ("plausibility_flag", "value_status", "spot_check_note"):
        if extra not in fields:
            fields.append(extra)
    groups = {}
    for r in rows:
        if r["reported_value"] not in ("", None):
            groups.setdefault((r["bank"], r["series"]), []).append(float(r["reported_value"]))
    medians = {k: statistics.median(v) for k, v in groups.items() if len(v) >= 8}
    for r in rows:
        r["plausibility_flag"] = ""
        r["spot_check_note"] = ""
        key = (r["bank"], r["fiscal_quarter"], r["series"])
        if r["reported_value"] in ("", None):
            r["value_status"] = "missing"
            continue
        v = float(r["reported_value"])
        m = medians.get((r["bank"], r["series"]))
        if r["series"] in SIZE_SERIES and v < 0:
            r["plausibility_flag"] = "negative_size_line"
        elif m and (v / m < 0.4 or v / m > 2.5):
            r["plausibility_flag"] = f"outside_0.4x_2.5x_bank_median({m:.0f})"
        if r["plausibility_flag"]:
            r["value_status"] = "candidate_outlier_excluded_pending_review"
        elif key in SPOT_CHECKED:
            r["value_status"] = "spot_checked_match"
            r["spot_check_note"] = SPOT_CHECKED[key]
        else:
            r["value_status"] = "candidate_unverified"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    import collections
    print(collections.Counter(r["value_status"] for r in rows), file=sys.stderr)


if __name__ == "__main__":
    main(Path(__file__).resolve().parents[1])
