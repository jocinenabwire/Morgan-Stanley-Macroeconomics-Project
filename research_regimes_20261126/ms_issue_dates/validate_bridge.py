#!/usr/bin/env python3
"""Check unit/source completeness and the SEC-to-Y-9C residual arithmetic."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


rows = read(OUT / "fee_banking_bridge_quarterly.csv")
observed = 0
mismatches = []
for r in rows:
    y = r.get("fr_y9c_bhckc888_value", "")
    sec = r.get("consolidated_investment_banking_revenue_value", "")
    res = r.get("c888_less_consolidated_sec_investment_banking_value", "")
    if y and sec and res:
        observed += 1
        expected = float(y) - float(sec)
        if abs(expected - float(res)) > 0.001:
            mismatches.append((r["quarter"], expected, float(res)))

metrics = [
    "wm_asset_management_revenue", "wm_transactional_revenue", "wm_fee_based_client_assets",
    "wm_reported_fee_based_asset_fee_rate", "im_asset_management_and_related_fees", "im_aum",
    "is_investment_banking_revenue", "is_advisory_revenue", "is_equity_underwriting_revenue",
    "is_fixed_income_underwriting_revenue", "consolidated_investment_banking_revenue",
    "consolidated_asset_management_revenue", "consolidated_commissions_and_fees_revenue",
    "fr_y9c_bhckc888", "c888_less_consolidated_sec_investment_banking",
]
missing_urls = []
for r in rows:
    for metric in metrics:
        if r.get(metric + "_value") not in (None, "") and not r.get(metric + "_source_url"):
            missing_urls.append((r["quarter"], metric))

q4_rows = [r for r in rows if r["quarter"].endswith("Q4") or " Q4" in r["quarter"]]
q4_derived = sum("Derived Q4" in r.get("consolidated_investment_banking_revenue_document_type", "") for r in q4_rows)
calendar = read(OUT / "issue_date_calendar.csv")
vintages = read(OUT / "fee_vintage_register.csv")
unknown_y9c = sum(r["proposed_cutoff_status"].startswith("UNKNOWN") for r in calendar)
release_missing = sum(not r.get("target_8k_release_public_by_date") for r in calendar)
matched_vintages = sum(r["comparison_status"].startswith("Exact match") for r in vintages if r.get("later_comparative_value"))

result = {
    "quarter_rows": len(rows),
    "residual_rows_checked": observed,
    "residual_mismatches": mismatches,
    "populated_metrics_missing_source_url": missing_urls,
    "q4_rows": len(q4_rows),
    "q4_consolidated_investment_banking_derived_rows": q4_derived,
    "calendar_rows": len(calendar),
    "historical_y9c_cutoffs_unknown": unknown_y9c,
    "quarters_without_sec_8k_exhibit_date": release_missing,
    "fee_vintage_rows": len(vintages),
    "matched_first_vs_later_vintages": matched_vintages,
}
print(result)
if mismatches or missing_urls or len(rows) != 50 or len(calendar) != 50 or release_missing or matched_vintages != 10:
    raise SystemExit(1)
