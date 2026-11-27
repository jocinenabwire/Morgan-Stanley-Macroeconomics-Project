#!/usr/bin/env python3
"""Write the human-readable coverage and harmonization report."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


data = read("peer_capital_markets_training.csv")
avail = read("availability.csv")
cov = read("feature_coverage.csv")
checks = read("spot_check_validation.csv")
spot_rows = read("spot_checks.csv")
numeric_checks = sum(bool(r["release_value_usd_bn"]) for r in spot_rows)
banks = ("GS", "JPM", "BAC", "C")
metrics = ("ib", "equity")
counts = {}
for bank in banks:
    for metric in metrics:
        rr = [r for r in data if r["bank"] == bank and r["metric"] == metric]
        counts[(bank, metric)] = (sum(bool(r["amount_usd_bn"]) for r in rr),
                                  sum(r["status"] == "spot_checked_match" for r in rr),
                                  sum(r["status"] == "spot_checked_match_rounded" for r in rr))

lines = [
    "# D01 peer capital-markets release panel",
    "",
    "Built 2026-11-27 from the Forecasts workspace. No model was fit. The output is an earnings-release candidate panel, not a harmonized estimation-ready dataset.",
    "",
    "## Scope and method",
    "",
    "- Periods: 2014Q1–2024Q2, four peers (GS, JPM, BAC, C), metrics IB and Equities. The 2014Q1–2024Q2 leading quarter was checked before parsing each mixed-period CSV record. SEC requests used `User-Agent: research@example.org`; source exhibits are referenced by exact URL and not copied into the output.",
    "- Release dates/accessions reuse `research_regimes_20261126/peer_release_panel/`. For a cited exhibit, SEC acceptance is documentary evidence the exhibit was public by the acceptance timestamp. Issuer-public timestamps remain unverified.",
    "- The reused release register has 167/168 located peer quarters in this training scope. Citi 2021Q1 is the single exhibit-confirmation gap; both target metrics remain blank there.",
    "- The IB layer reuses the existing first-pass exhibit parser candidates where present. BAC uses only explicit firmwide-fee amounts in the release narrative where found; its supplement’s YTD Global Markets IB fees are not substituted for a standalone firmwide value.",
    "- Equities candidates are selected from exact issuer row labels in the original release exhibits. BAC text parsing preserves the source’s displayed unit and net-DVA exclusion. Values remain marked unverified unless separately source-checked below.",
    "- `peer_xbrl_panel/peer_revenue_quarterly.csv` contributes only an optional first-filed 10-Q `investment_banking_revenue` companyfacts cross-check (`xbrl_form`, accession, filed date, tag, and method are retained). It never fills the earnings-release value. The cross-check is consolidated / standard-taxonomy and may not match a segment line.",
    "",
    "## Value coverage",
    "",
    "The 336 rows in `peer_capital_markets_training.csv` cover 4 banks × 42 quarters × 2 metrics. Candidate means a numeric release value was located; it does not certify a stable issuer definition.",
    "",
    "| Bank | Series | Numeric candidates | Exact spot-checks | Rounded spot-checks | Missing |",
    "|---|---|---:|---:|---:|---:|",
]
for bank in banks:
    for metric in metrics:
        n, s, r = counts[(bank, metric)]
        lines.append(f"| {bank} | {metric} | {n}/42 | {s} | {r} | {42-n} |")

lines += ["", "Quarter-level status codes: `C` candidate, unverified; `S` source checked; `R` source checked at rounded precision; `-` no admitted amount.", "",
          "| Quarter | GS IB | GS Equity | JPM IB | JPM Equity | BAC IB | BAC Equity | C IB | C Equity |",
          "|---|---|---|---|---|---|---|---|---|"]
idx = {(r["bank"], r["fiscal_quarter"], r["metric"]): r for r in data}
for q in sorted({r["fiscal_quarter"] for r in data}):
    cells = []
    for b in banks:
        for m in metrics:
            r = idx[(b, q, m)]
            code = {"spot_checked_match": "S", "spot_checked_match_rounded": "R"}.get(r["status"], "C" if r["amount_usd_bn"] else "-")
            cells.append(code)
    lines.append(f"| {q} | " + " | ".join(cells) + " |")

lines += ["", "## Same-clock release coverage", "",
          "Q is indexed by the MS origin quarter. For each bank and metric, `availability.csv` selects the latest completed peer fiscal quarter whose original release was public by the origin quarter-end at 23:59:59 New York. `peer_fiscal_quarter` shows the selected source quarter. If a source-quarter row is missing, an earlier source quarter may be carried as the latest release. The fixed-roster joint column uses the latest common source quarter with both IB and Equities. No 10-Q/K supplement has been substituted in this first pass.",
          "",
          "EVE uses 23:59:59 New York on the day before the MS 8-K acceptance date for that quarter. This is provisional pending D00's MS clock confirmation; MS issuer-public times were not independently confirmed in this D01 task.",
          "",
          "| Clock | Bank-quarter-metric releases eligible | Quarters with ≥2 banks IB | Quarters with ≥2 banks joint IB + Equity |",
          "|---|---:|---:|---:|"]
for clock in ("Q", "EVE"):
    ac = [r for r in avail if r["clock"] == clock]
    cc = [r for r in cov if r["clock"] == clock]
    lines.append(f"| {clock} | {sum(int(r['eligible']) for r in ac)}/336 | {sum(int(r['ib_at_least_two']) for r in cc)}/42 | {sum(int(r['joint_at_least_two']) for r in cc)}/42 |")

lines += ["", "### 2014–2016 EVE detail", "",
          "| Quarter | IB peer count | Joint same-bank IB + Equity count | IB-eligible banks | Joint banks |",
          "|---|---:|---:|---|---|"]
for r in cov:
    if r["clock"] == "EVE" and "2014Q1" <= r["fiscal_quarter"] <= "2016Q4":
        lines.append(f"| {r['fiscal_quarter']} | {r['ib_n']} | {r['joint_n']} | {r['ib_eligible_banks'] or '—'} | {r['same_bank_joint_eligible'] or '—'} |")

lines += ["", "In this early window, the EVE counts reflect both release ordering and extraction coverage. 2014Q1 has three peers passing the cutoff (JPM, BAC, Citi); in 2015Q2–Q3 four IB rows pass but only Citi has a paired IB-and-Equities candidate because other Equity rows are missing from the current extraction. By 2016Q4 only JPM's IB row passes the date cutoff. These gaps are timing or source extraction limits, not zero revenues."]

lines += ["", "## Spot checks", "",
          f"`spot_checks.csv` contains {numeric_checks} numeric checks (including three rounded BofA narrative amounts) plus explicit non-admission checks for source gaps. `spot_check_validation.csv` reconciles them to this output. Numeric matches: {sum(r['reconciliation']=='match' for r in checks)}/{numeric_checks}; the non-admitted rows are correctly missing if recorded as such.",
          "",
          "Checks compare row values and current-quarter columns in SEC HTML release exhibits. Q4 2014 to Q1 2015 boundaries were checked across GS/JPM/C; adjacent comparators reproduce the prior quarter and annual totals are not substituted. BofA's available Q4/Q1 IB values are rounded narrative amounts; its Equity row was not extracted for those quarters. Citi's older-first trend rows use the last quarterly amount for the current quarter. JPM consolidated fee rows differ from CIB financial-highlight amounts (for example 2014Q1 $1,420m versus $1,444m); only the registered consolidated line is used.",
          "",
          "## Harmonization, gaps, and exclusions", "",
          "- IB is not one identical accounting line: GS reports investment-banking business-line totals/fees; JPM's selected line is the consolidated income-statement fee row while separate CIB financial-highlight values differ; BAC's explicit firmwide amount may exclude self-led deals and is rounded when stated; Citi's segment and fee/product lines differ. `source_definitions.csv` retains these distinctions.",
          "- Equities definitions also differ. GS Equities is the aggregate business line; JPM and Citi use Equity Markets; BAC uses Equities sales-and-trading revenue excluding net DVA. Do not substitute GS market-making or JPM gross revenue-sharing lines for the registered target.",
          "- BAC's original missing cells were extraction gaps. A subset of exact Equities rows and 12 rounded explicit IB fee narratives were recovered; remaining blanks are not zeros. A 1H24 $3.1bn YTD figure was not backdated into 2Q24. No BAC 10-Q data were used to fill release rows.",
          "- Citi 2021Q1's release exhibit is not confirmed by the inherited register, so both target metrics remain missing. Other missing values reflect a no-row, ambiguous-row, or table-extraction gap recorded in `exclusion_register.csv`.",
          "- Candidate values outside the spot-check set are unverified. Definition changes, signs, source basis, and all table columns still require row-by-row review before modeling; the coverage is not a completed comparability certification.",
          "- `availability.csv` records actual minute distance from each source acceptance time to Q/EVE cutoff. Same-day values count only when the SEC acceptance is before the cutoff. A later 10-Q/K does not become an earlier release observation. Feature-coverage counts indicate clock-available candidate values, not that bank definitions are already comparable.",
          "",
          "## Reproduction and checksums", "",
          "Run `python3 build_peer_capital_markets.py`, then `python3 apply_spot_checks.py`, then `python3 write_coverage.py`. The build script uses Python, pandas, BeautifulSoup, the lxml HTML parser, and SEC `Archives` exhibits. `checksums.sha256` covers the produced data, audit, report, and script files.",
          ""]
(HERE / "coverage.md").write_text("\n".join(lines), encoding="utf-8")
print(f"wrote coverage.md; check outcomes={len(checks)}")
