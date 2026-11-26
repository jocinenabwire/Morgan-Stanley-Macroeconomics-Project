# Converts FFIEC YTD (cumulative) income-statement lines into quarterly flows.
# Balance-sheet items (point-in-time) are left unchanged.
# Usage: python3 -I decumulate_ms_lines.py <ytd_csv> <quarterly_csv>
import csv, sys
BS = {"total_assets", "total_liabilities", "dep_time_le250k", "dep_time_gt250k", "dep_int_bearing_domestic",
      "dep_int_bearing_foreign", "trading_assets_bs", "trading_liab_bs", "loans_hfi", "reverse_repos",
      "repos_bs", "other_borrowed_bs", "afs_secs", "htm_secs"}
rows = list(csv.DictReader(open(sys.argv[1])))
fields = list(rows[0].keys())
out = []
prev = {}  # (year) -> last YTD values
for r in rows:
    y, m = r["date"][:4], r["date"][5:7]
    rec = {"date": r["date"]}
    for k in fields[1:]:
        v = r[k]
        if k in BS or v == "":
            rec[k] = v
            continue
        x = float(v)
        if m == "03":
            q = x
        else:
            base = prev.get((y, k), 0.0)
            q = x - base
        rec[k] = str(int(round(q)))
        prev[(y, k)] = x if m != "12" else 0.0  # reset after Dec-YTD so next year starts at 0
    out.append(rec)
with open(sys.argv[2], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader(); w.writerows(out)
print("quarterly rows:", len(out))
