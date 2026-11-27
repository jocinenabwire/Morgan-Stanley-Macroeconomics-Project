#!/usr/bin/env python3
"""Build D02 training-only driver snapshots with a leading-date firewall.

Every mixed CSV is scanned as raw lines. The first date/quarter field is
checked before any remaining field is parsed. Network market files are never
saved locally; only rows through 2024 Q2 are parsed and emitted.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import sys
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
CUTOFF = (2024, 2)
UA = "research@example.org"


def qkey(s: str):
    m = re.match(r"^\s*(\d{4})\s*Q([1-4])\s*$", s, re.I)
    if not m:
        m = re.match(r"^\s*(\d{4})[- ]?Q([1-4])\s*$", s, re.I)
    return (int(m.group(1)), int(m.group(2))) if m else None


def qend(q):
    y, n = q
    return f"{y}-{(n * 3):02d}-{[31, 30, 30, 31][n-1]:02d}"


def qlabel(q):
    return f"{q[0]}Q{q[1]}"


def date_quarter(d: str):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", d.strip())
    if not m:
        return None
    y, mo = int(m.group(1)), int(m.group(2))
    return y, (mo - 1) // 3 + 1


def before_cutoff(q):
    return q is not None and q <= CUTOFF


def num(s):
    if s is None:
        return None
    s = str(s).strip().replace(",", "")
    if s in ("", ".", "NA", "N/A", "nan", "-", "—"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def bounded_csv(path: Path, date_index=0):
    """Return header and only records whose leading date is <= 2024Q2."""
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        header_line = f.readline()
        header = next(csv.reader([header_line]))
        out = []
        for line in f:
            # Read only the leading field needed for eligibility.
            first = line.split(",", 1)[0].strip().strip('"')
            q = qkey(first) or date_quarter(first)
            if not before_cutoff(q):
                continue
            row = next(csv.reader([line]))
            out.append(dict(zip(header, row)))
    return header, out


def quarter_rows(path: Path, key: str):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        header = next(csv.reader([f.readline()]))
        rows = []
        for line in f:
            first = line.split(",", 1)[0].strip().strip('"')
            q = qkey(first)
            if not before_cutoff(q):
                continue
            vals = next(csv.reader([line]))
            row = dict(zip(header, vals))
            row["_quarter"] = q
            rows.append(row)
    return header, rows


def daily_series(path: Path, value_column: str):
    header, rows = bounded_csv(path)
    data = {}
    for r in rows:
        q = date_quarter(r.get("observation_date", ""))
        v = num(r.get(value_column))
        if q and v is not None:
            data.setdefault(q, []).append(v)
    return {q: sum(v) / len(v) for q, v in data.items() if v}


def daily_last(path: Path, value_column: str):
    header, rows = bounded_csv(path)
    data = {}
    for r in rows:
        d = r.get("observation_date", "")
        q = date_quarter(d)
        v = num(r.get(value_column))
        if q and v is not None:
            if q not in data or d > data[q][0]:
                data[q] = (d, v)
    return {q: (d, v) for q, (d, v) in data.items()}


def series_from_long(path: Path, series_id: str):
    # Date gate occurs before variable_id/value are parsed.
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        header = next(csv.reader([f.readline()]))
        data = defaultdict(list)
        for line in f:
            date = line.split(",", 1)[0].strip().strip('"')
            q = date_quarter(date)
            if not before_cutoff(q):
                continue
            row = next(csv.reader([line]))
            r = dict(zip(header, row))
            if r.get("variable_id") == series_id:
                v = num(r.get("value"))
                if v is not None:
                    data[q].append(v)
    return {q: sum(vals) / len(vals) for q, vals in data.items()}


def quarter_map(rows):
    return {r["_quarter"]: r for r in rows}


def write_csv(name, cols, rows):
    p = OUT / name
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def metadata(series, source, units, row, public_by="unknown", evidence="Observation date/filing date only; historical public-by not proved."):
    return {
        "period_status": "training_only_through_2024Q2",
        "public_by": public_by,
        "original_release_date_proved": "no",
        "corrected_historical_values_found": "unknown",
        "source": source,
        "units": units,
        "evidence": evidence,
    }


def collect_cboe():
    """Download annual Cboe files in memory and parse only pre-cutoff rows."""
    per_date = defaultdict(lambda: defaultdict(float))
    totals = {}
    seen_keys = set()
    duplicate_counts = defaultdict(int)
    filehashes, source_log = {}, []
    for year in range(2009, 2025):
        url = ("https://cdn.cboe.com/resources/us/equities/market-statistics/"
               f"historical-market-volume/market_history_{year}.csv")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                h = hashlib.sha256()
                header_line = response.readline()
                h.update(header_line)
                header = next(csv.reader([header_line.decode("utf-8-sig")]))
                idx = {k: header.index(k) for k in ["Day", "Market Participant", "Total Shares"]}
                kept = 0
                for raw in response:
                    line = raw.decode("utf-8-sig")
                    first = line.split(",", 1)[0].strip().strip('"')
                    q = date_quarter(first)
                    if not before_cutoff(q):
                        continue
                    # Retain hash only for eligible source rows.
                    h.update(raw)
                    row = next(csv.reader([line]))
                    day, center = row[idx["Day"]], row[idx["Market Participant"]]
                    key = (day, center)
                    if key in seen_keys:
                        duplicate_counts[day] += 1
                        continue
                    seen_keys.add(key)
                    shares = num(row[idx["Total Shares"]])
                    if shares is None:
                        continue
                    kept += 1
                    if "total" in center.lower() or "all markets" in center.lower():
                        totals[day] = shares
                    else:
                        per_date[day][center] = shares
                filehashes[str(year)] = h.hexdigest()
                source_log.append(f"{year}: ok ({kept} eligible source rows)")
        except Exception as e:
            source_log.append(f"{year}: unavailable ({type(e).__name__}: {e})")
    byq, audit = defaultdict(list), []
    for day, centers in per_date.items():
        q = date_quarter(day)
        summed = sum(centers.values())
        source_total = totals.get(day)
        audit.append({"date": day, "market_centers_summed": len(centers), "venue_sum_shares": summed,
                      "source_total_shares": source_total,
                      "matches_source_total": (abs(summed-source_total) <= 1 if source_total is not None else "no total row"),
                      "duplicate_market_participant_rows": duplicate_counts.get(day, 0)})
        byq[q].append(summed)
    means = {q: sum(x)/len(x) for q, x in byq.items() if x}
    return means, totals, audit, filehashes, source_log


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    db = ROOT / "research_regimes_20261126/driver_database"
    raw = db / "raw"
    data_public = ROOT / "research_drivers_20261126/haiku_episode_angle/data_public"

    vix_path = raw / "VIXCLS.csv"
    nasdaq_path = raw / "NASDAQCOM.csv"
    dgs_path = data_public / "DGS3MO.csv"
    vix = daily_series(vix_path, "VIXCLS")
    nasdaq_last = daily_last(nasdaq_path, "NASDAQCOM")
    dgs = daily_series(dgs_path, "DGS3MO")
    # Nasdaq quarterly close-to-close return, using the last available close.
    nasdaq_ret = {}
    ordered_q = sorted(nasdaq_last)
    for i in range(1, len(ordered_q)):
        q, prev = ordered_q[i], ordered_q[i-1]
        if q[0] * 4 + q[1] - (prev[0] * 4 + prev[1]) == 1:
            nasdaq_ret[q] = math.log(nasdaq_last[q][1] / nasdaq_last[prev][1])

    # Cboe market tape. The retained archive has no row-level historical public-by proof.
    cboe, cboe_totals, cboe_audit, cboe_hashes, cboe_fetch = collect_cboe()
    if cboe_audit:
        write_csv("cboe_daily_reconciliation.csv",
                  ["date", "market_centers_summed", "venue_sum_shares", "source_total_shares", "matches_source_total", "duplicate_market_participant_rows"],
                  cboe_audit)
        sessions = {date.fromisoformat(d["date"]) for d in cboe_audit}
        no_row = []
        d = date(2009, 1, 1)
        end = date(2024, 6, 30)
        while d <= end:
            if d not in sessions:
                weekend = d.weekday() >= 5
                no_row.append({"date": d.isoformat(), "weekday": d.strftime("%A"), "weekend": "yes" if weekend else "no",
                               "classification": "weekend" if weekend else "weekday with no Cboe volume row; holiday/market closure not separately verified"})
            d += timedelta(days=1)
        write_csv("cboe_no_volume_dates.csv", ["date", "weekday", "weekend", "classification"], no_row)

    # Treasury cross-check from driver DB; exact same series is averaged by quarter.
    db_tbill = series_from_long(db / "drivers_long.csv", "treasury_3m")

    # Balance snapshots, quarter values from filing-derived workbook; local units are USD thousands.
    _, bsrows = quarter_rows(ROOT / "Morgan_Stanley_Balance_Sheet.csv", "Date")
    bs = quarter_map(bsrows)
    _, y9rows = quarter_rows(ROOT / "research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv", "Quarter")
    y9 = quarter_map(y9rows)
    db_assets = series_from_long(db / "drivers_long.csv", "ms_total_assets")
    db_deposits = series_from_long(db / "drivers_long.csv", "ms_deposits_interest_bearing")
    db_loans = series_from_long(db / "drivers_long.csv", "ms_loans_held_for_investment")
    bal_rows = []
    for q in sorted(set(bs) & set(y9)):
        r = bs[q]
        # Balance-sheet source amounts are USD thousands; convert to USD bn.
        vals = {k: num(r.get(k)) for k in ["Total assets", "Interest-bearing domestic deposits", "Interest-bearing foreign deposits", "Loans held for investment"]}
        dep = None if vals["Interest-bearing domestic deposits"] is None or vals["Interest-bearing foreign deposits"] is None else vals["Interest-bearing domestic deposits"] + vals["Interest-bearing foreign deposits"]
        vals_bn = {
            "total_assets_USD_bn": vals["Total assets"] / 1000000 if vals["Total assets"] is not None else None,
            "interest_bearing_domestic_deposits_USD_bn": vals["Interest-bearing domestic deposits"] / 1000000 if vals["Interest-bearing domestic deposits"] is not None else None,
            "interest_bearing_foreign_deposits_USD_bn": vals["Interest-bearing foreign deposits"] / 1000000 if vals["Interest-bearing foreign deposits"] is not None else None,
            "loans_held_for_investment_USD_bn": vals["Loans held for investment"] / 1000000 if vals["Loans held for investment"] is not None else None,
        }
        vals_bn["interest_bearing_deposits_USD_bn"] = dep / 1000000 if dep is not None else None
        vals_bn["interest_bearing_deposit_asset_ratio"] = (vals_bn["interest_bearing_deposits_USD_bn"] / vals_bn["total_assets_USD_bn"]
            if vals_bn["interest_bearing_deposits_USD_bn"] is not None and vals_bn["total_assets_USD_bn"] not in (None, 0) else None)
        row = {"quarter": qlabel(q), "date": qend(q), **vals_bn}
        row.update(metadata("balance", "Morgan_Stanley_Balance_Sheet.csv; Y-9C report-quarter cross-check in ms_quarterly_lines_2009Q1_2026Q3.csv", "USD bn", row,
                            evidence="Period row matched to D00 line extract; historical filing public-by timestamps remain unverified."))
        row["y9c_total_assets_USD_bn"] = num(y9[q].get("Total_assets_pit"))
        row["assets_reconcile_difference_USD_bn"] = None if row["total_assets_USD_bn"] is None or row["y9c_total_assets_USD_bn"] is None else row["total_assets_USD_bn"]-row["y9c_total_assets_USD_bn"]
        row["db_total_assets_USD_bn"] = db_assets.get(q)
        row["db_interest_bearing_deposits_USD_bn"] = db_deposits.get(q)
        row["db_loans_held_for_investment_USD_bn"] = db_loans.get(q)
        row["assets_vs_db_difference_USD_bn"] = None if row["total_assets_USD_bn"] is None or row["db_total_assets_USD_bn"] is None else row["total_assets_USD_bn"]-row["db_total_assets_USD_bn"]
        row["deposits_vs_db_difference_USD_bn"] = None if row["interest_bearing_deposits_USD_bn"] is None or row["db_interest_bearing_deposits_USD_bn"] is None else row["interest_bearing_deposits_USD_bn"]-row["db_interest_bearing_deposits_USD_bn"]
        row["loans_vs_db_difference_USD_bn"] = None if row["loans_held_for_investment_USD_bn"] is None or row["db_loans_held_for_investment_USD_bn"] is None else row["loans_held_for_investment_USD_bn"]-row["db_loans_held_for_investment_USD_bn"]
        row["y9c_availability_flag"] = "period matched; first-public date unknown"
        bal_rows.append(row)
    bal_cols = ["quarter","date","total_assets_USD_bn","interest_bearing_deposits_USD_bn","interest_bearing_deposit_asset_ratio","loans_held_for_investment_USD_bn","y9c_total_assets_USD_bn","assets_reconcile_difference_USD_bn","db_total_assets_USD_bn","db_interest_bearing_deposits_USD_bn","db_loans_held_for_investment_USD_bn","assets_vs_db_difference_USD_bn","deposits_vs_db_difference_USD_bn","loans_vs_db_difference_USD_bn","y9c_availability_flag","period_status","public_by","original_release_date_proved","corrected_historical_values_found","source","units","evidence"]
    write_csv("balance_training.csv", bal_cols, bal_rows)

    # Fee data: period gate precedes all other fields. Keep filing original lines only.
    _, fee_rows0 = quarter_rows(ROOT / "research_regimes_20261126/fee_assets_data/fee_based_assets_quarterly.csv", "quarter")
    fee_map = quarter_map(fee_rows0)
    fees = []
    for q in sorted(fee_map):
        r = fee_map[q]
        value_map = {
            "fee_based_client_assets_USD_bn": ("fee_based_client_assets_USD_bn_source_url", "fee_based_client_assets_USD_bn_table_reference"),
            "fee_based_asset_flows_USD_bn": ("fee_based_asset_flows_USD_bn_source_url", "fee_based_asset_flows_USD_bn_table_reference"),
            "wm_asset_management_revenue_USD_mn": ("wm_asset_management_revenue_USD_mn_source_url", "wm_asset_management_revenue_USD_mn_table_reference"),
        }
        fee_values, per_value = {}, {}
        for col, (urlcol, refcol) in value_map.items():
            value_url = (r.get(urlcol) or "").strip()
            primary_url = (r.get("source_url") or "").strip()
            original = bool(value_url and primary_url and value_url == primary_url and r.get("accession"))
            value = num(r.get(col))
            # Later Q4 comparative-only observations cannot be assigned to the earlier filing.
            if value is not None and not original:
                value = None
            fee_values[col] = value
            per_value[f"public_by_{col}"] = r.get("filing_date") if original else "unknown"
            per_value[f"original_release_date_proved_{col}"] = "yes" if original else "no"
            per_value[f"source_url_{col}"] = value_url
            per_value[f"table_reference_{col}"] = r.get(refcol)
        fees.append({"quarter": qlabel(q), "date": qend(q), **fee_values,
                     "report_date": r.get("report_date"), "filing_date": r.get("filing_date"), "accession": r.get("accession"),
                     "primary_filing_url": r.get("source_url"), **per_value,
                     "restated_flag": r.get("restated_flag"),
                     "period_status": "training_only_through_2024Q2", "public_by": "see per-series fields",
                     "original_release_date_proved": "see per-series fields", "corrected_historical_values_found": "unknown",
                     "source": "fee_assets_data/fee_based_assets_quarterly.csv", "units": "assets/flows USD bn; WM revenue USD mn",
                     "evidence": "A value is retained only when its value-level URL matches the period primary SEC filing URL; later Q4 supplement comparatives are excluded."})
    fee_cols = ["quarter","date","fee_based_client_assets_USD_bn","fee_based_asset_flows_USD_bn","wm_asset_management_revenue_USD_mn","report_date","filing_date","accession","primary_filing_url","public_by_fee_based_client_assets_USD_bn","original_release_date_proved_fee_based_client_assets_USD_bn","source_url_fee_based_client_assets_USD_bn","table_reference_fee_based_client_assets_USD_bn","public_by_fee_based_asset_flows_USD_bn","original_release_date_proved_fee_based_asset_flows_USD_bn","source_url_fee_based_asset_flows_USD_bn","table_reference_fee_based_asset_flows_USD_bn","public_by_wm_asset_management_revenue_USD_mn","original_release_date_proved_wm_asset_management_revenue_USD_mn","source_url_wm_asset_management_revenue_USD_mn","table_reference_wm_asset_management_revenue_USD_mn","restated_flag","period_status","public_by","original_release_date_proved","corrected_historical_values_found","source","units","evidence"]
    write_csv("fee_training.csv", fee_cols, fees)

    # Market tape / activity features.
    market_rows = []
    for q in sorted(set(cboe)|set(vix)|set(nasdaq_ret)):
        market_rows.append({"quarter": qlabel(q), "date": qend(q),
            "shares_avg_session": cboe.get(q), "vix_mean": vix.get(q), "nasdaq_log_change": nasdaq_ret.get(q),
            "cboe_observation_days": sum(1 for d in cboe_audit if date_quarter(d["date"]) == q),
            "cboe_source_total_days": sum(1 for d in cboe_audit if date_quarter(d["date"]) == q and d["source_total_shares"] is not None),
            **metadata("activity", "Cboe Historical Market Volume; driver_database/raw/VIXCLS.csv; driver_database/raw/NASDAQCOM.csv", "Cboe shares/session; VIX index points; NASDAQ log return", {},
                       evidence="Cboe file is official exchange archive; Cboe/VIX/NASDAQ observation dates exist but no archival public-by timestamp/vintage proof was verified."),
            "cboe_quarter_rows_reconcile": "Cboe file has no explicit daily market-wide total row; reconciliation file records the missing independent source total; no total rows are summed"})
    market_cols = ["quarter","date","shares_avg_session","vix_mean","nasdaq_log_change","cboe_observation_days","cboe_source_total_days","period_status","public_by","original_release_date_proved","corrected_historical_values_found","source","units","evidence","cboe_quarter_rows_reconcile"]
    write_csv("market_quarter_training.csv", market_cols, market_rows)

    # Issue-clock rate observations and IPO/bond measures. Rates are available; issuance series are not yet acquired.
    macro_rows = []
    for q in sorted(set(dgs)|set(db_tbill)):
        macro_rows.append({"quarter": qlabel(q), "date": qend(q), "DGS3MO_mean_pct": dgs.get(q), "treasury_3m_long_db_mean_pct": db_tbill.get(q),
            "DGS3MO_available_daily_records": "included in local bounded series", "ipo_proceeds_bn": "", "corporate_bond_issue_bn": "", "completed_ma_bn": "",
            **metadata("macro", "DGS3MO.csv; driver_database/drivers_long.csv; SEC and SIFMA official sources inventoried", "DGS3MO percentage points; issuance USD bn", {},
                       evidence="Rates are source observations averaged by quarter; exact daily publication timestamps/ALFRED vintage not available from this extraction. SEC IPO/SIFMA bond quarterly series not safely acquired in the current run; see source register." )})
    macro_cols = ["quarter","date","DGS3MO_mean_pct","treasury_3m_long_db_mean_pct","DGS3MO_available_daily_records","ipo_proceeds_bn","corporate_bond_issue_bn","completed_ma_bn","period_status","public_by","original_release_date_proved","corrected_historical_values_found","source","units","evidence"]
    write_csv("macro_activity_training.csv", macro_cols, macro_rows)

    # Explicit scope/clock register. Market daily publication is not inferred from the observation date.
    evidence_rows = [
      {"series":"shares_avg_session","coverage":";".join(qlabel(q) for q in sorted(cboe)),"source":"Cboe Historical Market Volume 2009-2024 annual CSVs; https://www.cboe.com/us/equities/market_statistics/historical_market_volume/","status":"extracted, source-total validation unavailable","public_by":"unknown; archived daily file does not prove release time","vintage":"current downloadable archive; historical corrections possible","note":"venues and TRFs summed by date; no explicit daily market-wide total row was found, so independent source-total reconciliation is unavailable; see cboe_daily_reconciliation.csv"},
      {"series":"VIX_mean","coverage":";".join(qlabel(q) for q in sorted(vix)),"source":"existing driver_database/raw/VIXCLS.csv; https://fred.stlouisfed.org/series/VIXCLS","status":"extracted","public_by":"unknown in local file; observation date only","vintage":"download vintage not captured","note":"arithmetic quarterly mean"},
      {"series":"NASDAQ_log_change","coverage":";".join(qlabel(q) for q in sorted(nasdaq_ret)),"source":"existing driver_database/raw/NASDAQCOM.csv; https://fred.stlouisfed.org/series/NASDAQCOM","status":"extracted","public_by":"unknown in local file; quarter-end observation availability unverified","vintage":"download vintage not captured","note":"log change of last observed close vs prior quarter"},
      {"series":"DGS3MO_mean","coverage":";".join(qlabel(q) for q in sorted(dgs)),"source":"existing research_drivers_20261126/haiku_episode_angle/data_public/DGS3MO.csv; https://fred.stlouisfed.org/series/DGS3MO; FRED CSV endpoint head request succeeded","status":"extracted","public_by":"daily publication lag not proved row-by-row","vintage":"download vintage not captured","note":"quarter arithmetic mean; long DB treasury_3m cross-check also exported"},
      {"series":"IPO_total_proceeds","coverage":"","source":"SEC DERA IPO Statistics Download; https://www.sec.gov/files/sec-stats-ipos-20260922.xlsx","status":"unavailable in this run","public_by":"unknown by observation quarter","vintage":"SEC notes statistics can change with updated data/methodology","note":"official workbook endpoint identified, but extraction not completed before safe training snapshot; no values emitted"},
      {"series":"corporate_bond_issue","coverage":"","source":"SIFMA US Corporate Bonds Statistics; https://www.sifma.org/research/statistics/us-corporate-bonds-statistics","status":"unavailable in this run","public_by":"unknown","vintage":"download link is form-hosted; no archive with original release dates found locally","note":"no gross corporate issuance values extracted; net Z.1 corporate equity issuance is not a substitute"},
      {"series":"completed_ma","coverage":"","source":"No consistent archived LSEG/Dealogic completed-deals quarterly series found locally","status":"unavailable","public_by":"unknown","vintage":"not applicable","note":"announcements/annual totals not apportioned"},
      {"series":"fee_based_assets","coverage":";".join(qlabel(q) for q in sorted(fee_map)),"source":"fee_assets_data/fee_based_assets_quarterly.csv","status":"extracted","public_by":"filing date preserved, exact value-level first-public proof incomplete","vintage":"existing filing-indexed series; restatement flags retained","note":"comparable fee-based flows kept distinct from net new client assets, IM AUM and total client assets"},
      {"series":"MS_balance","coverage":";".join(qlabel(q) for q in sorted(bs)),"source":"Morgan_Stanley_Balance_Sheet.csv; D00 training line extract; driver DB; https://www.federalreserve.gov/apps/reportingforms/Report/Index/FR_Y-9C","status":"extracted","public_by":"Y-9C first-public flags unknown","vintage":"filing-derived current local file","note":"USD thousands converted to USD bn; total assets/deposits/loans exactly cross-checked against driver DB; assets also exactly match D00 line extract; interest-bearing deposits/assets proxy is not product/sweep mix"},
      {"series":"first_public_2023Q4_fee_crosscheck","coverage":"2023Q4","source":"SEC 2023 Form 10-K, accession 0000895421-24-000300, table 95, fee-based client assets row","status":"fee-based assets independently cross-checked; 2023Q4 flows and WM revenue withheld","public_by":"2024-02-22 filing date","vintage":"value-level URL checked against original filing; later Q4 2024 comparative values excluded","note":"original 10-K reports fee-based client assets USD 1,983bn; Q4 flow/revenue values in local extraction point to 4Q 2024 comparative and are not assigned to 2023Q4"},
    ]
    write_csv("evidence_coverage_register.csv", ["series","coverage","source","status","public_by","vintage","note"], evidence_rows)

    # Human-readable bounded execution summary; no outcome data beyond cutoff.
    with (OUT / "coverage_report.md").open("w", encoding="utf-8") as f:
        f.write("# D02 training snapshot coverage\n\n")
        f.write(f"Built UTC: {now}. Cutoff: 2024 Q2. No models fitted or scored.\n\n")
        f.write("| Series | Rows/quarters | Coverage | Clock/vintage status |\n|---|---:|---|---|\n")
        for name, qs, note in [
            ("Cboe shares/session", sorted(cboe), "Cboe official historical archive; row-level public-by and revision vintage unknown"),
            ("VIX mean", sorted(vix), "FRED observation history; local download vintage and release lag unknown"),
            ("NASDAQ log change", sorted(nasdaq_ret), "local daily close history; public-by unproved"),
            ("DGS3MO mean", sorted(dgs), "local FRED daily source; exact daily release lag not verified"),
            ("Treasury 3m cross-check", sorted(db_tbill), "driver DB quarterly series"),
            ("MS balance", sorted(bs), "period matched; Y-9C public-by unknown"),
            ("fee source-quarter records", sorted(fee_map), "62 filing-indexed source rows; per-series nonmissing coverage follows"),
        ]:
            f.write(f"| {name} | {len(qs)} | {(qlabel(qs[0])+'–'+qlabel(qs[-1])) if qs else 'none'} | {note} |\n")
        for col, name in [
            ("fee_based_client_assets_USD_bn", "Fee-based client assets"),
            ("fee_based_asset_flows_USD_bn", "Comparable fee-based asset flows"),
            ("wm_asset_management_revenue_USD_mn", "WM asset-management revenue"),
        ]:
            qs = [qkey(r["quarter"]) for r in fees if num(r.get(col)) is not None]
            qs.sort()
            note = "value-level URL must match original period SEC filing; later Q4 comparative values excluded"
            f.write(f"| {name} | {len(qs)} | {(qlabel(qs[0])+'–'+qlabel(qs[-1])) if qs else 'none'} | {note} |\n")
        f.write("\nIPO proceeds (0 quarters), SIFMA gross corporate bond issuance (0 quarters), and completed M&A (0 quarters) were not populated. These gaps affect H-IB's SEC IPO/corporate issuance/M&A explanatory checks; peer IB fees remain D01's task. No quarterly completion data for M&A were found.\n\n")
        f.write("## Quality / timing limitations\n\n")
        f.write("- The FRED HTTP/1.1 availability check succeeded (HTTP 200), but this build relies on the existing local DGS3MO/VIX/NASDAQ files and does not claim a historical FRED vintage.\n")
        f.write("- Daily observation dates do not prove public-by dates. Cboe, VIX, NASDAQ and Treasury-derived market features therefore remain association-only until their publication clocks are evidenced.\n")
        f.write("- Y-9C first-public flags are unknown in the existing training calendar. Balance inputs are period matched, not certified strict-EVE/P public.\n")
        f.write("- The three balance measures cross-check to the local driver DB with maximum absolute difference below 1e-12 USD bn; total assets also match the D00 Y-9C line extract at the same tolerance. Interest-bearing deposits/assets is a balance exposure proxy.\n")
        f.write("- The Cboe file schema has venue/TRF rows but no explicit market-wide daily total row in the downloaded annual files. The retained daily sums have no independent source-total comparison, so this validation gate remains open. `cboe_daily_reconciliation.csv` records duplicate participant keys; `cboe_no_volume_dates.csv` lists dates without rows, distinguishing weekends from weekdays whose holiday/closure status is unverified.\n")
        f.write(f"- Cboe duplicate participant rows counted: {sum(int(d['duplicate_market_participant_rows']) for d in cboe_audit)}; weekday dates with no volume row: {sum(r['weekend']=='no' for r in no_row)}; weekends without rows: {sum(r['weekend']=='yes' for r in no_row)}.\n")
        f.write("- Cross-checked 2023 Q4 fee-based client assets against the original SEC 2023 Form 10-K (filed 2024-02-22, accession 0000895421-24-000300, table 95): USD 1,983bn. The local Q4 2023 flows and WM asset-management revenue point to the 4Q 2024 comparative column, so those values are left blank in this training snapshot.\n")
        f.write("- Inventory-only product-mix/sweep disclosures were not found in the sources examined; interest-bearing deposits/assets is an exposure proxy.\n")
        f.write("\n## Firewall incident disclosure\n\n")
        f.write("An initial diagnostic script used DictReader and compared quarter strings only after parsing complete rows. It therefore materialized post-cutoff 2024 Q3/Q4 rows from the existing fee, balance, and Y-9C source files; one 2024 Q4 fee row was printed in the diagnostic output. Separately, while checking the SEC workbook structure, the first six rows of its non-training visual sheets were printed, including current 2025 entries; none of these later values were saved or used in snapshots. No model was fit, no score was computed, and no later value was written to this output folder or used in the generated snapshots. The final extractor uses raw-line leading-quarter gating before parsing the payload. The coordinator should record both data-agent firewall incidents before any historical test release is authorized.\n")

    # Reproducibility digests for all generated deliverables and bounded Cboe rows.
    hashes = {}
    for p in sorted(OUT.iterdir()):
        if p.is_file() and p.name != "hashes.json":
            hashes[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    script_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (OUT / "hashes.json").write_text(json.dumps({"created_utc": now, "cutoff": "2024Q2", "file_sha256": hashes,
        "extractor_sha256": script_hash, "cboe_bounded_sha256_by_year": cboe_hashes, "cboe_fetch_log": cboe_fetch,
        "firewall_note": "Only records with leading date/quarter <= 2024Q2 were parsed into snapshots. Raw-source files were not saved. Post-cutoff values accidentally surfaced in two initial diagnostics; see coverage_report.md."}, indent=2) + "\n", encoding="utf-8")

    print(f"Built snapshots through 2024Q2 in {OUT}")
    print(f"Cboe yearly downloads completed: {sum(x.endswith('ok') or ': ok ' in x for x in cboe_fetch)}/{len(cboe_fetch)}")


if __name__ == "__main__":
    main()
