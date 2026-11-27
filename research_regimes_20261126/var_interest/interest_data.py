"""Load, reconcile and transform quarterly FR Y-9C and rate observations."""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DRIVERS = ROOT / "research_drivers_20261126"
PUBLIC = DRIVERS / "haiku_episode_angle/data_public"
DATABASE = HERE.parent / "driver_database"
TREASURY = HERE.parent / "var_decomposition/data_public"
FOLLOWUP = ROOT / "research_training_20261122/followup"
CUTOFF = pd.Period("2024Q2")
LAST = pd.Period("2026Q3")
RATES = ("short", "slope", "basis")
BALANCE = ("asset_growth", "depository_bal", "loans", "securities", "trading_assets",
           "reverse_repo", "deposits", "repo", "other_borrowed", "trading_liab",
           "sub_debt", "liabilities")
GROSS = ("II", "IE")
PAIRS = (("deposits", "loans"), ("deposits", "securities"),
         ("deposits", "other_borrowed"), ("trading_assets", "trading_liab"),
         ("reverse_repo", "repo"), ("deposits", "asset_growth"))
EPISODES = {"2015–18 hikes": ("2015Q4", "2018Q4"), "2019–20 cuts": ("2019Q3", "2020Q2"),
            "2022–23 hikes": ("2022Q1", "2023Q3"), "2024Q3–2026Q3 (descriptive)": ("2024Q3", "2026Q3")}

FLOWS = {
    "tot_int_income": "4107", "tot_int_expense": "4073", "NII": "4074",
    "ii_trading_assets": "4069", "ii_fed_funds_repo": "4020", "ii_depository_bal": "4115",
    "ii_ust_agency": "B488", "ii_mbs": "B489", "ii_other_sec": "4060", "ii_other": "4518",
    "ii_residential_loans": "4435", "ii_other_real_estate_loans": "4436",
    "ii_other_domestic_loans": "F821", "ii_foreign_loans": "4059", "ii_leases": "4065",
    "ie_other_dom_dep": "6761", "ie_foreign_dep": "4172", "ie_fed_funds_repo": "4180",
    "ie_other_borrowed": "4185", "ie_sub_debt": "4397", "ie_other": "4398",
    "ie_time_low": "HK03", "ie_time_high": "HK04",
}
STOCKS = {
    "total_assets": "2170", "total_liabilities": "2948",
    "dep_int_bearing_domestic": "BHDM6636", "dep_int_bearing_foreign": "BHFN6636",
    "trading_assets_bs": "3545", "trading_liab_bs": "3548", "loans_hfi": "B528",
    "reverse_repos": "B989", "repos_bs": "B995", "other_borrowed_bs": "3190",
    "afs_secs": "1773", "htm_secs": "D961", "sub_debt_bs": "4062",
    "depository_dom": "0395", "depository_for": "0397",
}
SRC = ROOT / "y9c_source/Morgan_Stanley_Y9C_2009Q1_2026Q3_source.csv"
AGG = ROOT / "research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv"
BUCKET = PUBLIC / "ms_lines_quarterly_2009Q1_2024Q2.csv"
BENCHMARK = DRIVERS / "hypothesis_tests/forecasts_long.csv"
DAMP_CHECK = FOLLOWUP / "net_interest_forecasts.csv"
SPF = ROOT / "data_splits/spf_training/spf_treasury_vintages.csv"
SPREAD = FOLLOWUP / "spf_yield_spreads.csv"
FEDFUNDS_POST = HERE / "fedfunds_2024q3_2026q3.csv"
RATE_FILES = [PUBLIC / f"{rate}.csv" for rate in ("DGS3MO", "DGS10", "FEDFUNDS")]
TREASURY_FILES = [TREASURY / f"treasury_curve_{year}.csv" for year in (2024, 2025, 2026)]
INPUTS = [SRC, AGG, BUCKET, BENCHMARK, DAMP_CHECK, SPF, SPREAD, FEDFUNDS_POST,
          DATABASE / "drivers_long.csv", DATABASE / "drivers_meta.csv", *RATE_FILES, *TREASURY_FILES]


def indexed(path, date):
    frame = pd.read_csv(path)
    frame.index = pd.PeriodIndex(pd.to_datetime(frame.pop(date)), freq="Q", name="quarter")
    return frame.sort_index()


def mismatch(source, ref, name, checks, tol=1e-7, enforce=True):
    source = source.reindex(ref.index)
    joint = source.notna() & ref.notna()
    error = (source[joint] - ref[joint]).abs()
    missing = int((source.notna() != ref.notna()).sum())
    maximum = error.max()
    checks.append(dict(check=name, matched=int(joint.sum()), missing_disagreement=missing,
                       discrepancies=int((error > tol).sum()), max_abs_difference=maximum))
    if enforce and (missing or (error > tol).any()):
        raise ValueError(f"Reconciliation failed: {checks[-1]}")


def load_bank(checks):
    raw = indexed(SRC, "ReportDate")
    assert raw.index.equals(pd.period_range("2009Q1", LAST, name="quarter"))
    assert raw.RSSD_ID.eq(2162966).all()

    def extract(mapping):
        source = {name: key if key.startswith("BH") else "BHCK" + key
                  for name, key in mapping.items()}
        return raw[list(source.values())].rename(columns={v: k for k, v in source.items()})

    levels = extract(FLOWS)
    changes = levels.groupby(levels.index.year).diff()
    first = levels.index.quarter == 1
    changes.loc[first] = levels.loc[first]
    # Some Y-9C buckets switch from blank to reported mid-year. Match the old
    # extraction convention in the detailed buckets while retaining blank time expenses.
    gap = levels.notna() & changes.isna()
    for name in levels.columns.difference(["ie_time_low", "ie_time_high"]):
        changes.loc[gap[name], name] = levels.loc[gap[name], name]
    bank = changes.join(extract(STOCKS))
    earlier = indexed(BUCKET, "date")
    for name in sorted(set(earlier.columns) & set(bank.columns)):
        mismatch(bank[name], earlier[name], f"raw-to-bucket {name}", checks, enforce=False)

    # Keep the original source for training exposures where supplied. All aggregate
    # series must independently agree with the diagnosis panel across the full span.
    for name in set(earlier.columns) & set(bank.columns):
        bank.loc[earlier.index, name] = earlier[name]
    aggregates = indexed(AGG, "Date")
    for code, label in [("tot_int_income", "II"), ("tot_int_expense", "IE"),
                        ("NII", "NII"), ("total_assets", "Total_assets_pit")]:
        mismatch(bank[code] / 1e6, aggregates[label], f"full aggregate {label}", checks)
    mismatch(bank.tot_int_income - bank.tot_int_expense, bank.NII, "quarterly interest identity", checks)
    bank = bank / 1e6
    bank["ii_loans"] = bank[["ii_residential_loans", "ii_other_real_estate_loans",
                             "ii_other_domestic_loans", "ii_foreign_loans", "ii_leases"]].sum(axis=1)
    bank["ie_deposit_partial"] = bank.ie_other_dom_dep + bank.ie_foreign_dep
    bank["ie_time"] = bank.ie_time_low + bank.ie_time_high
    bank["ie_deposit_reported"] = bank.ie_deposit_partial + bank.ie_time
    balance = bank.dep_int_bearing_domestic + bank.dep_int_bearing_foreign
    avg_deposits = (balance + balance.shift()) / 2
    for coverage in ("partial", "reported"):
        bank[f"deposit_cost_{coverage}_pct"] = bank[f"ie_deposit_{coverage}"] / avg_deposits * 400
    bank["ie_residual_after_partial_deposit_and_wholesale"] = (
        bank.tot_int_expense - bank.ie_deposit_partial - bank.ie_fed_funds_repo
        - bank.ie_other_borrowed - bank.ie_sub_debt - bank.ie_other
    )
    ii_details = ["ii_trading_assets", "ii_fed_funds_repo", "ii_depository_bal",
                  "ii_ust_agency", "ii_mbs", "ii_other_sec", "ii_other", "ii_loans"]
    bank["ii_unmapped"] = bank.tot_int_income - bank[ii_details].sum(axis=1)
    bank["trading_yield_pct"] = bank.ii_trading_assets / (
        (bank.trading_assets_bs + bank.trading_assets_bs.shift()) / 2
    ) * 400
    return bank


def load_rates(checks):
    rates = pd.concat([indexed(path, "observation_date").groupby(level=0).mean()
                       for path in RATE_FILES], axis=1)
    drivers = indexed(DATABASE / "drivers_long.csv", "date")
    meta = pd.read_csv(DATABASE / "drivers_meta.csv")
    seen = set(drivers.loc[drivers.value.notna(), "variable_id"])
    audit = meta.assign(has_values=meta.variable_id.isin(seen))
    comparison = {"treasury_3m": "DGS3MO", "treasury_10y": "DGS10", "fed_funds_rate": "FEDFUNDS"}
    for driver, raw in comparison.items():
        series = drivers.loc[drivers.variable_id.eq(driver), "value"].dropna().loc[:CUTOFF]
        mismatch(rates[raw], series, f"database-vs-daily/monthly {driver}", checks, enforce=False)

    treasury = pd.concat([indexed(path, "Date")[["3 Mo", "10 Yr"]]
                          for path in TREASURY_FILES]).groupby(level=0).mean()
    treasury.columns = ["DGS3MO", "DGS10"]
    for column in treasury:
        mismatch(rates[column], treasury.loc["2024Q1":CUTOFF, column],
                 f"Treasury splice overlap {column}", checks, enforce=False)
    fed = indexed(FEDFUNDS_POST, "observation_date")
    assert fed.groupby(level=0).size().eq(3).all() and fed.notna().all().all()
    post = treasury.join(fed.groupby(level=0).mean()).loc[CUTOFF + 1:LAST]
    rates = pd.concat([rates.loc[:CUTOFF], post]).rename(
        columns={"DGS3MO": "short", "DGS10": "long", "FEDFUNDS": "fed_funds"})
    rates["slope"] = rates.long - rates.short
    rates["basis"] = rates.fed_funds - rates.short
    assert rates.notna().all().all()
    return rates, audit


def quarter_keys(frame):
    return pd.PeriodIndex(frame.Year.astype(str) + "Q" + frame.Quarter.astype(str), freq="Q")


def benchmarks(bank):
    forecasts = pd.read_csv(BENCHMARK)
    forecasts = forecasts.loc[forecasts.target.eq("NII")].copy()
    forecasts["origin"] = pd.PeriodIndex(forecasts.origin.str.replace(" ", ""), freq="Q")
    forecasts["target_quarter"] = forecasts.origin + forecasts.lead
    assert forecasts.target_quarter.max() <= CUTOFF
    np.testing.assert_allclose(bank.NII.reindex(forecasts.target_quarter), forecasts.actual, atol=1e-10)
    repeat = forecasts.loc[forecasts.model.eq("NII_REP")]
    np.testing.assert_allclose(bank.NII.reindex(repeat.origin), repeat.forecast, atol=1e-10)
    original = pd.read_csv(DAMP_CHECK)
    damp = original.loc[original.Model.eq("SPF short / 25% margin changes")].copy()
    damp["origin"] = pd.PeriodIndex(damp.Origin.str.replace(" ", ""), freq="Q")
    right = forecasts.loc[forecasts.model.eq("NII_DAMP")].set_index(["origin", "lead"]).forecast
    left = damp.set_index(["origin", "Lead"]).Forecast_NII
    assert len(left) == len(right) == 180
    np.testing.assert_allclose(left.reindex(right.index), right, atol=1e-10)
    wide = forecasts.pivot(index=["origin", "lead"], columns="model", values="forecast")
    assert len(wide) == 180 and wide.notna().all().all()
    return wide.rename(columns={"NII_REP": "repeat", "NII_DAMP": "damped",
                                "NII_D": "ensemble", "NII_V10": "V10"})


def spf_levels():
    spf = pd.read_csv(SPF)
    spread = pd.read_csv(SPREAD)
    spf.index = quarter_keys(spf)
    spread.index = quarter_keys(spread)
    return spf.join(spread.filter(regex="^SPR"))


def rate_path(origin, observed, vintages, condition, horizon):
    current = observed.loc[origin, list(RATES)].to_numpy()
    path = np.tile(current, (horizon, 1))
    if condition == "spf":
        vintage = vintages.loc[origin]
        assert pd.Period(vintage.Released, freq="Q") <= origin
        for i in range(1, horizon + 1):
            suffix = str(i + 2) if i <= 4 else "ABCD"[(origin + i).year - origin.year]
            path[i - 1, :2] = vintage[["TBILL" + suffix, "SPR" + suffix]]
    return np.diff(np.vstack([current, path]), axis=0)


def make_data(bank, rates, denominator="average", margin_form="change", afs_only=False):
    ta = bank.total_assets
    base = {"average": (ta + ta.shift()) / 2, "quarter_end": ta, "lagged": ta.shift()}[denominator]
    margins = bank[["tot_int_income", "tot_int_expense", "NII"]].rename(
        columns={"tot_int_income": "II", "tot_int_expense": "IE"}).mul(40000 / base, axis=0)
    stocks = pd.DataFrame({
        "deposits": bank.dep_int_bearing_domestic + bank.dep_int_bearing_foreign,
        "loans": bank.loans_hfi,
        "securities": bank.afs_secs if afs_only else bank.afs_secs + bank.htm_secs.fillna(0),
        "trading_assets": bank.trading_assets_bs, "trading_liab": bank.trading_liab_bs,
        "reverse_repo": bank.reverse_repos, "repo": bank.repos_bs,
        "other_borrowed": bank.other_borrowed_bs, "liabilities": bank.total_liabilities,
        "depository_bal": bank.depository_dom + bank.depository_for, "sub_debt": bank.sub_debt_bs,
    })
    balances = stocks.mul(100 / ta, axis=0).diff()
    balances["asset_growth"] = 100 * np.log(ta).diff()
    interest = margins.diff() if margin_form == "change" else margins
    x = rates[list(RATES)].diff().join(balances).join(interest)
    levels = stocks.mul(100 / ta, axis=0).join(margins).join(rates)
    return x.loc[bank.index], levels, base
