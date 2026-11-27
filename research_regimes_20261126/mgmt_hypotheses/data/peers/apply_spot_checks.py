#!/usr/bin/env python3
"""Reconcile the manually reviewed source spot-checks to the panel values."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANEL = HERE / "peer_capital_markets_training.csv"
CHECKS = HERE / "spot_checks.csv"
OUT = HERE / "spot_check_validation.csv"


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


panel = read_csv(PANEL)
checks = read_csv(CHECKS)
index = {(r["bank"], r["fiscal_quarter"], r["metric"]): r for r in panel}
audit = []
for check in checks:
    key = (check["bank"], check["fiscal_quarter"], check["metric"])
    row = index.get(key)
    expected = check["release_value_usd_bn"]
    if check["check_result"] == "not_admitted":
        result = "correctly_missing" if row and not row["amount_usd_bn"] else "review_required"
    elif not row:
        result = "missing_panel_row"
    elif not expected:
        result = "missing_check_value"
    elif not row["amount_usd_bn"]:
        result = "checked_value_missing_from_panel"
    else:
        result = "match" if abs(float(row["amount_usd_bn"]) - float(expected)) < 0.000001 else "panel_disagreement"
        if result == "match":
            row["status"] = "spot_checked_match_rounded" if "rounded" in check["check_result"] else "spot_checked_match"
    audit.append({"bank": key[0], "fiscal_quarter": key[1], "metric": key[2],
                  "expected_release_value_usd_bn": expected,
                  "panel_value_usd_bn": row["amount_usd_bn"] if row else "",
                  "check_result": check["check_result"], "reconciliation": result,
                  "source_url": check["source_url"], "source_table_row": check["table_page_row"]})

write_csv(PANEL, panel, list(panel[0].keys()))
write_csv(OUT, audit, list(audit[0].keys()))
print(f"spot checks={len(audit)}; numeric matches={sum(a['reconciliation']=='match' for a in audit)}; "
      f"not-admitted gaps={sum(a['reconciliation']=='correctly_missing' for a in audit)}")
for row in audit:
    print(row["bank"], row["fiscal_quarter"], row["metric"], row["reconciliation"])
