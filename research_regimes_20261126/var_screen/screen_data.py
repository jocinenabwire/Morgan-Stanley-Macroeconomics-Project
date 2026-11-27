"""Quarterly input preparation and information timing for the VAR screen."""


from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import math
from pathlib import Path
import re

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
START = pd.Period("2009Q1", freq="Q")
CUTOFF = pd.Timestamp("2024-06-30")
PILOT_CUTOFF = pd.Timestamp("2016-12-31")
END = CUTOFF.to_period("Q")
BANK_CALENDAR = pd.period_range(START, END, freq="Q")
OUTCOMES = Path("data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv")
LINES = Path("research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv")
REQUIRED_META = ("variable_id", "category", "transformation_applied",
                 "real_time_vintage_available", "publication_lag_quarters")
ANCHORS = ("term_spread", "output_gap", "gdp_growth", "ms_total_assets")
EQUITY_LEVELS = {"sp500_log_level": "sp500_return_qoq", "nasdaq_log_level": "nasdaq_return_qoq"}
CANDIDATE_ALIASES = {**EQUITY_LEVELS, "gdp_level_log": "gdp_growth_qoq_ann",
                     "bank_loans_log": "bank_loans_growth_qoq_ann"}


def dates(values):
    labels = values.astype("string").str.strip()
    is_quarter = labels.str.fullmatch(r"\d{4}\s*[- ]?\s*[Qq][1-4]", na=False)
    result = pd.to_datetime(labels.where(~is_quarter), format="mixed", errors="raise")
    if is_quarter.any():
        quarter = labels[is_quarter].str.replace(r"[\s-]", "", regex=True).str.upper()
        result.loc[is_quarter] = pd.PeriodIndex(quarter, freq="Q").to_timestamp(how="end").normalize()
    if result.isna().any():
        raise ValueError("A date field contains empty values")
    return result


def strictly_numeric(series):
    result = pd.to_numeric(series.replace({".": np.nan}), errors="raise")
    if np.isinf(result.to_numpy(dtype=float)).any():
        raise ValueError(f"Infinite value in {series.name}")
    return result


def load_bank(repo):
    train = pd.read_csv(repo / OUTCOMES)
    lines = pd.read_csv(repo / LINES)

    def restrict(table):
        dates_ = dates(table["Date"]).dt.normalize()
        table = table.loc[dates_.between(START.start_time, CUTOFF)].copy()
        table.index = dates_.loc[table.index].dt.to_period("Q")
        if table.index.has_duplicates or set(table.index) != set(BANK_CALENDAR):
            raise ValueError("Bank input must have exactly one row per training quarter")
        return table.reindex(BANK_CALENDAR)

    train, lines = restrict(train), restrict(lines)
    matches = {"NIR": "Total noninterest income", "NIE": "Total noninterest expense",
               "PPNR": "PPNR", "NII": "Net interest income"}
    for key, col in matches.items():
        np.testing.assert_allclose(train[col] / 1e6, lines[key], atol=1e-6, rtol=0)
    np.testing.assert_allclose(train["PPNR"], train[matches["NII"]] + train[matches["NIR"]]
                               - train[matches["NIE"]], atol=1, rtol=0)
    asset = lines["Total_assets_pit"]
    bank = pd.DataFrame({key: train[matches[key]] / 1e6 for key in ("NIR", "NIE", "PPNR")})
    bank["C888"] = lines["NIR_IB_advisory_AM_C888"]
    if not np.isfinite(bank.to_numpy()).all() or not (np.isfinite(asset).all() and asset.gt(0).all()):
        raise ValueError("Nonfinite bank ratio numerator or invalid asset denominator")
    return bank.div(asset, axis=0) * 10_000


def normalized(value):
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")


def anchor_for(row, role):
    explicit = normalized(row.get("anchor_role", ""))
    name = normalized(row["variable_id"])
    if explicit == role:
        return 0
    if role == "term_spread":
        matches = ("term_spread" in name or "10y3m" in name or name in
                   {"t10y2y", "t10y3m", "t10yff", "t10y3m_qmean", "yield_curve_slope",
                    "spread_10y_3m", "spread_2y_10y"})
    elif role == "output_gap":
        matches = "output_gap" in name or "gdp_gap" in name or name in {"gap_cbo", "cbo_gap"}
    elif role == "gdp_growth":
        if name in {"gdp_growth_qoq_ann", "a191rl1q225sbea", "gdpc1_qoq"}:
            return 1
        matches = re.fullmatch(r"(?:real_)?gdp_growth(?:_(?:qoq|yoy)(?:_ann)?)?|gdp_dlog|gdpc1_growth", name)
        return 2 if matches else None
    else:
        matches = ("total_assets" in name and "banking_system" not in name
                   or name in {"bhck2170", "ms_assets", "ms_assets_log_diff"})
    return 1 if matches else None


def transform_for(row):
    explicit = normalized(row.get("screen_transform", ""))
    allowed = {"as_is", "diff", "log_diff_pct"}
    if explicit:
        return explicit if explicit in allowed else None

    name = normalized(row["variable_id"])
    stored = normalized(row["transformation_applied"])
    category = normalized(row["category"])
    if category == "ms_balance_sheet" and normalized(row.get("units", "")) == "usd_billions":
        return "diff" if stored == "log" else "log_diff_pct"
    stored_identifiers = f"{stored}_{name}"
    if re.search(r"(diff|dlog|log_return|growth|change|_yoy|_qoq|_mom|_return|_ret_|_ratio|_share|_gap|spread|_pct_gdp|_per_assets)", stored_identifiers):
        return "as_is"
    if any(anchor_for(row, role) is not None for role in ("term_spread", "output_gap", "gdp_growth")):
        return "as_is"
    if (name in {"gdpc1", "gdppot", "real_gdp", "gdp_real", "gdp", "nominal_gdp",
                 "bhck2170", "bhck3545", "bhdm6636", "bhfn6636", "ms_aum"}
            or re.search(r"(gdp.*level|level.*gdp|assets|deposits|_aum|liabilities|receivables|repo_balance)",
                         name)):
        return "diff" if re.search(r"(^|_)log($|_)", stored) else "log_diff_pct"
    if (re.search(r"(fedfunds|effr|sofr|^dgs\d|^tb3ms|^gs\d|^tbil|federal_funds|treasury_rate|treasury_yield)",
                  name) or category in {"rate", "rates", "interest_rate", "interest_rates"}):
        return "diff"
    if (re.search(r"(vix|nfci|^anfci|^stlfsi|^kcfs|^unrate|^nrou|unemployment_rate|"
                  r"volatility|stress|uncertainty|sentiment|conditions|_oas$)", name)
            or stored in {"as_is", "ratio", "share", "gap", "spread"}
            or category in {"volatility", "expectations"}):
        return "as_is"
    if (re.search(r"(^sp500|nasdaq|^djia|^wilshire|^cpi|^pcepi|^payems|^unemploy|^busloans)", name)
            or stored in {"log", "log_level", "logged_level"}):
        return "diff" if "log" in stored else "log_diff_pct"
    return None


@dataclass
class Driver:
    metadata: dict
    transform: str | None
    lag: int | None
    data: pd.DataFrame
    dated: bool
    vintage_flag: bool
    revision_status: str
    exclusion_reason: str | None = None
    transform_note: str = ""

    def snapshot(self, date, cap=CUTOFF):
        if self.lag is None or self.transform is None or self.data.empty or self.exclusion_reason:
            return np.full(len(BANK_CALENDAR), np.nan)
        last_observation = date - self.lag
        available = self.data.loc[self.data["quarter"] <= last_observation]
        if self.dated:
            as_of = min(date.end_time.normalize() + pd.Timedelta(days=60), cap)
            available = available.loc[available["vintage_date"].le(as_of)]
            available = available.drop_duplicates("quarter", keep="last")
        if available.empty:
            return np.full(len(BANK_CALENDAR), np.nan)
        start = min(START - 1, available["quarter"].min())
        values = available.set_index("quarter")["value"].reindex(
            pd.period_range(start, last_observation, freq="Q"))
        if self.transform == "diff":
            values = values.diff()
        elif self.transform == "log_diff_pct":
            values = np.log(values.where(values.gt(0))).diff() * 100
        return values.shift(periods=self.lag, freq="Q").reindex(BANK_CALENDAR).to_numpy()


def equity_metadata_check(name, data, by_id, default):
    """Use the companion return series to distinguish mislabeled levels from log levels."""
    peer = by_id.get(EQUITY_LEVELS.get(name))
    if peer is None or data.empty or data["quarter"].duplicated().any() or peer["quarter"].duplicated().any():
        return default, ""
    prices = data.set_index("quarter")["value"].sort_index()
    prices = prices.reindex(pd.period_range(prices.index.min(), prices.index.max(), freq="Q"))
    observed = peer.set_index("quarter")["value"]
    overlap = pd.concat([100*np.log(prices.where(prices.gt(0))).diff(), observed], axis=1).dropna()
    if len(overlap) >= 8 and np.allclose(overlap.iloc[:, 0], overlap.iloc[:, 1], rtol=1e-8, atol=1e-8):
        return "log_diff_pct", "Companion returns confirm the values are unlogged index closes."
    return default, ""


def load_drivers(path):
    meta = pd.read_csv(path / "drivers_meta.csv", dtype=str, keep_default_na=False)
    long = pd.read_csv(path / "drivers_long.csv", dtype={"variable_id": str})
    for frame, required in ((meta, REQUIRED_META), (long, ("date", "variable_id", "value"))):
        missing = set(required) - set(frame.columns)
        if missing:
            raise ValueError(f"Missing driver columns {sorted(missing)}")
    invalid_meta = meta["variable_id"].isna() | meta["variable_id"].str.strip().eq("")
    if invalid_meta.any() or meta["variable_id"].duplicated().any():
        raise ValueError("Driver metadata contains missing or duplicate variable IDs")
    raw_date = dates(long["date"]).dt.normalize()
    after = raw_date.gt(CUTOFF)
    long = long.loc[~after].copy()
    invalid_long = long["variable_id"].isna() | long["variable_id"].str.strip().eq("")
    if invalid_long.any():
        raise ValueError("A training driver variable_id is missing")
    missing_meta = set(long["variable_id"]) - set(meta["variable_id"])
    if missing_meta:
        raise ValueError(f"Training driver observations have no metadata {sorted(missing_meta)}")
    long["quarter"] = raw_date.loc[~after].dt.to_period("Q")
    long["value"] = strictly_numeric(long["value"])
    long = long.loc[long["value"].notna()].copy()
    if "vintage_date" in long:
        present = long["vintage_date"].notna() & long["vintage_date"].astype(str).str.strip().ne("")
        long.loc[present, "vintage_date"] = dates(long.loc[present, "vintage_date"]).dt.normalize().astype(str)
        long["vintage_date"] = pd.to_datetime(long["vintage_date"], format="mixed", errors="raise")
        long = long.loc[long["vintage_date"].isna() | long["vintage_date"].le(CUTOFF)]
    if long.duplicated(["variable_id", "quarter"] + (["vintage_date"] if "vintage_date" in long else [])).any():
        raise ValueError("Driver observations must be unique per variable, quarter and supplied vintage")
    by_id = {name: group for name, group in long.groupby("variable_id", sort=False)}
    drivers = {}
    for row in meta.sort_values("variable_id").to_dict("records"):
        name = row["variable_id"]
        data = by_id.get(name, long.iloc[:0])
        dated = "vintage_date" in data and data["vintage_date"].notna().any()
        if dated:
            if data["vintage_date"].isna().any():
                raise ValueError(f"{name} mixes dated and undated values")
            data = data.sort_values("vintage_date")
        lag_ = pd.to_numeric(row["publication_lag_quarters"], errors="coerce")
        lag = math.ceil(lag_) if np.isfinite(lag_) and lag_ >= 0 else None
        vintage_flag = normalized(row["real_time_vintage_available"]) in {"true", "yes", "1", "y", "available"}
        revision_documentation = normalized(row.get("revision_risk", ""))
        if dated:
            status = "as_of_driver_records"
        elif revision_documentation in {"rare", "rarely_revised", "low", "unrevised", "none"}:
            status = "low_revision_risk_by_metadata"
        elif vintage_flag:
            status = "vintages_flagged_but_not_replayed"
        else:
            status = "current_snapshot_revision_exposed"
        transform = transform_for(row)
        note = ""
        if (name in EQUITY_LEVELS and normalized(row["transformation_applied"]) == "log"
                and not row.get("screen_transform", "")):
            transform, note = equity_metadata_check(name, data, by_id, transform)
        exclusion = ("two_sided_filter_uses_future_gdp" if normalized(name) == "gdp_gap_hp_fullsample"
                     else None)
        drivers[name] = Driver(row, transform, lag, data, dated, vintage_flag, status, exclusion, note)
    return drivers, int(after.sum())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def make_standin(repo, out):
    episode = Path("research_drivers_20261126/haiku_episode_angle/data_public")
    gap = Path("data_splits/training_macro/output_gap_indicators")
    diagnosis = Path("research_diagnosis_20261126/data_public")
    y9c_path = Path("y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv")
    fee_path = Path("research_regimes_20261126/fee_assets_data/fee_based_assets_quarterly.csv")
    observations, metadata, inputs = [], [], set()
    out.mkdir(parents=True, exist_ok=True)

    def read(path):
        inputs.add(path)
        return pd.read_csv(repo / path)

    def fred(folder, name, aggregation):
        frame = read(folder / f"{name}.csv")
        quarters = dates(frame.iloc[:, 0]).dt.to_period("Q")
        return strictly_numeric(frame[name]).groupby(quarters).agg(aggregation)

    def add(name, values, category, applied, model_transform, lag, source, anchor="", risk="unknown"):
        values = values.replace([np.inf, -np.inf], np.nan).dropna()
        values = values.loc[values.index >= pd.Period("2008Q1", freq="Q")]
        observations.append(pd.DataFrame({
            "date": values.index.to_timestamp(how="end").normalize(),
            "variable_id": name, "value": values.to_numpy(),
        }))
        metadata.append({
            "variable_id": name, "category": category, "transformation_applied": applied,
            "screen_transform": model_transform, "real_time_vintage_available": False,
            "publication_lag_quarters": lag, "revision_risk": risk, "anchor_role": anchor,
            "source_file_and_series": source,
        })

    rate3 = fred(episode, "DGS3MO", "mean")
    rate10 = fred(episode, "DGS10", "mean")
    add("treasury_3m", rate3, "rates", "quarterly mean rate level", "diff", 0,
        str(episode / "DGS3MO.csv"), risk="rare")
    add("treasury_10y", rate10, "rates", "quarterly mean rate level", "diff", 0,
        str(episode / "DGS10.csv"), risk="rare")
    add("fed_funds", fred(episode, "FEDFUNDS", "mean"), "rates", "quarterly mean rate level",
        "diff", 0, str(episode / "FEDFUNDS.csv"), risk="rare")
    add("term_spread_10y_3m", rate10 - rate3, "rates", "10-year minus 3-month quarterly means",
        "as_is", 0, f"{episode / 'DGS10.csv'} | {episode / 'DGS3MO.csv'}",
        anchor="term_spread", risk="rare")

    gdp = fred(gap, "GDPC1", "last")
    potential = fred(gap, "GDPPOT", "last")
    add("gdp_real_level", gdp, "activity", "real GDP level", "log_diff_pct", 1,
        str(gap / "GDPC1.csv"))
    add("gdp_growth_yoy", 100 * np.log(gdp).diff(4), "activity", "100 × four-quarter log difference",
        "as_is", 1, str(gap / "GDPC1.csv"), anchor="gdp_growth")
    add("cbo_output_gap", 100 * (gdp / potential - 1), "activity", "100 × (real GDP / potential − 1)",
        "as_is", 1, f"{gap / 'GDPC1.csv'} | {gap / 'GDPPOT.csv'}", anchor="output_gap")
    add("unemployment_gap", fred(gap, "UNRATE", "mean") - fred(gap, "NROU", "last"),
        "activity", "quarterly mean unemployment less CBO natural rate", "as_is", 1,
        f"{gap / 'UNRATE.csv'} | {gap / 'NROU.csv'}")
    add("nasdaq_return", 100 * np.log(fred(episode, "NASDAQCOM", "last")).diff(),
        "markets", "100 × quarterly log return from quarter-end closes", "as_is", 0,
        str(episode / "NASDAQCOM.csv"), risk="rare")
    add("vix", fred(episode, "VIXCLS", "mean"), "markets", "quarterly mean level", "as_is", 0,
        str(episode / "VIXCLS.csv"), risk="rare")
    add("baa_spread", fred(episode, "BAA10Y", "mean"), "credit", "quarterly mean Baa−10y spread",
        "as_is", 0, str(episode / "BAA10Y.csv"), risk="rare")
    add("nfci_credit", fred(diagnosis, "NFCICREDIT", "mean"), "credit", "quarterly mean level",
        "as_is", 1, str(diagnosis / "NFCICREDIT.csv"))

    bank = read(y9c_path)
    if not bank["RSSD_ID"].eq(2162966).all():
        raise ValueError("Stand-in balance sheet contains the wrong RSSD ID")
    bank.index = dates(bank["ReportDate"]).dt.to_period("Q")
    for name, values, item, anchor in (
        ("ms_total_assets", bank["BHCK2170"], "BHCK2170", "ms_total_assets"),
        ("ms_deposits", bank["BHDM6636"] + bank["BHFN6636"], "BHDM6636 + BHFN6636", ""),
        ("ms_trading_assets", bank["BHCK3545"], "BHCK3545", ""),
    ):
        add(name, values / 1e6, "balance_sheet", "FR Y-9C quarter-end level, USD bn",
            "log_diff_pct", 1, f"{y9c_path} | {item}", anchor=anchor)

    fee = read(fee_path)
    fee.index = dates(fee["report_date"]).dt.to_period("Q")
    add("ms_fee_based_assets", fee["fee_based_client_assets_USD_bn"], "balance_sheet",
        "quarter-end level, USD bn", "log_diff_pct", 1,
        f"{fee_path} | fee_based_client_assets_USD_bn")

    long = pd.concat(observations).sort_values(["variable_id", "date"])
    after = long["date"].gt(CUTOFF)
    long.loc[~after].to_csv(out / "drivers_long.csv", index=False)
    long.loc[after].to_csv(out / "post_cutoff_rows.csv", index=False)
    pd.DataFrame(metadata).sort_values("variable_id").to_csv(out / "drivers_meta.csv", index=False)
    pd.DataFrame([{"file": str(path), "sha256": sha(repo / path)}
                  for path in sorted(inputs)]).to_csv(out / "source_manifest.csv", index=False)
