# T0 line-mapping check. Compares Y-9C line items (training file, USD thousands)
# with SEC consolidated non-interest revenue lines from filings dated before June 2024.
# SEC figures are USD millions, typed from the source documents (see t0_line_mapping.md).
import csv, os, sys

REPO = "/Users/vorosbenjamin/Desktop/Codex Agents/Morgan-Stanley-Macroeconomics-Project"
Y9C = os.path.join(REPO, "research_drivers_20261126/haiku_episode_angle/data_public/ms_lines_quarterly_2009Q1_2024Q2.csv")

# SEC consolidated income statement, USD millions. Sources:
#  1Q23 and 1Q22: Form 10-Q for quarter ended 31 Mar 2023, "Consolidated Income Statement" (local extract
#     research_drivers_20261126/haiku_episode_angle/data_public/published_sources_text/MS_10Q_2023Q1_extracted.txt, lines ~3755-3762).
#  2Q24: line values as quoted in research_drivers_20261126/NII_drivers.md and the task brief (Form 10-Q for quarter ended
#     30 Jun 2024, segment table; not re-fetched, SEC returned HTTP 403 to curl).
SEC = {
    "2022-03-31": dict(IB=1758, Trading=3983, Investments=75, CommFees=1416, AssetMgmt=5119, Other=234, NIR=12585),
    "2023-03-31": dict(IB=1330, Trading=4477, Investments=145, CommFees=1239, AssetMgmt=4728, Other=252, NIR=12171),
    "2024-06-30": dict(IB=1735, Trading=4131, Investments=None, CommFees=1183, AssetMgmt=5424, Other=None, NIR=None),
}

rows = {r["date"]: r for r in csv.DictReader(open(Y9C))}
out = []
for d in ["2022-03-31", "2023-03-31", "2024-06-30"]:
    y = rows[d]
    v = lambda k: float(y[k]) / 1000.0  # USD millions
    s = SEC[d]
    rec = dict(quarter=d, C888_IB_adv=v("nir_investment_banking"), C886_brokerage=v("nir_brokerage"),
               A220_trading=v("nir_trading"), fid_4070=v("nir_fiduciary"), other_Y9C=v("nir_other"),
               Y9C_NIR=v("tot_nonint_income"))
    rec.update({"SEC_" + k: s[k] for k in s})
    rec["C888_minus_SEC_IB"] = rec["C888_IB_adv"] - s["IB"]
    rec["C888_minus_SEC_IB_minus_AM"] = None
    rec["share_AM_in_C888"] = (rec["C888_IB_adv"] - s["IB"]) / s["AssetMgmt"]
    rec["C888_plus_C886_minus_SEC_IB_AM_Comm"] = rec["C888_IB_adv"] + rec["C886_brokerage"] - (s["IB"] + s["AssetMgmt"] + s["CommFees"])
    rec["A220_minus_SEC_Trading"] = rec["A220_trading"] - s["Trading"]
    rec["Y9C_NIR_minus_SEC_NIR"] = (rec["Y9C_NIR"] - s["NIR"]) if s["NIR"] else None
    out.append(rec)

keys = list(out[0].keys())
for r in out:
    print({k: (round(r[k], 3) if isinstance(r[k], float) else r[k]) for k in keys})
with open(os.path.join(REPO, "research_drivers_20261126/hypothesis_tests/t0_line_mapping_values.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=keys)
    w.writeheader()
    for r in out:
        w.writerow({k: (round(r[k], 4) if isinstance(r[k], float) else r[k]) for k in keys})
