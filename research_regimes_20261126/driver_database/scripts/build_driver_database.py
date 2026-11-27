#!/usr/bin/env python3
"""Build the quarterly candidate-driver database from the repo's existing snapshots.

No network access is used. Raw snapshots are copied into this deliverable's raw/ folder.
Run from any directory: python3 scripts/build_driver_database.py
"""
from __future__ import annotations
import hashlib
import math
import shutil
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]
RAW = OUT / "raw"
RAW.mkdir(parents=True, exist_ok=True)

# Existing, locally archived snapshots; no source file is edited.
SOURCES = {
    "GDPC1": "research_diagnosis_20261126/data_public/GDPC1.csv",
    "NASDAQCOM": "research_diagnosis_20261126/data_public/NASDAQCOM.csv",
    "SP500": "research_diagnosis_20261126/data_public/SP500.csv",
    "NFCICREDIT": "research_diagnosis_20261126/data_public/NFCICREDIT.csv",
    "JTSJOL": "research_diagnosis_20261126/data_public/JTSJOL.csv",
    "UNEMPLOY": "research_diagnosis_20261126/data_public/UNEMPLOY.csv",
    "ECI_FINANCE_WAGES": "research_diagnosis_20261126/data_public/CIU202520A000000I.csv",
    "CPIAUCSL": "research_diagnosis_20261126/data_public/CPIAUCSL.csv",
    "CRE_YOY": "research_diagnosis_20261126/data_public/COMREPUSQ159N.csv",
    "DGS10": "research_drivers_20261126/haiku_episode_angle/data_public/DGS10.csv",
    "DGS3MO": "research_drivers_20261126/haiku_episode_angle/data_public/DGS3MO.csv",
    "FEDFUNDS": "research_drivers_20261126/haiku_episode_angle/data_public/FEDFUNDS.csv",
    "VIXCLS": "research_drivers_20261126/haiku_episode_angle/data_public/VIXCLS.csv",
    "BAA10Y": "research_drivers_20261126/haiku_episode_angle/data_public/BAA10Y.csv",
    "Z1_EQUITY_ISSUANCE": "research_drivers_20261126/haiku_episode_angle/data_public/BOGZ1FU103164155Q.csv",
    "GDPPOT": "handoff/data_splits/training_macro/output_gap_indicators/GDPPOT.csv",
    "NROU": "handoff/data_splits/training_macro/output_gap_indicators/NROU.csv",
    "UNRATE": "handoff/data_splits/training_macro/output_gap_indicators/UNRATE.csv",
    "PAYEMS": "handoff/data_splits/training_macro/output_gap_indicators/PAYEMS.csv",
    "BUSLOANS": "handoff/data_splits/training_macro/cycle_indicators/BUSLOANS.csv",
    "PHILLY_GDP_VINTAGE": "research_training_20261122/followup/philadelphia_real_gdp_2024Q2.csv",
    "SPF_TBILL": "research_regimes_20261126/extended_regimes/inputs/spf_treasury_median_extended.csv",
    "MS_BALANCE_SHEET": "Morgan_Stanley_Balance_Sheet.csv",
    "MS_FEE_ASSETS": "research_regimes_20261126/fee_assets_data/fee_based_assets_quarterly.csv",
}

copied: dict[str, Path] = {}
for sid, rel in SOURCES.items():
    src = ROOT / rel
    if src.exists():
        dest = RAW / f"{sid}.csv"
        shutil.copyfile(src, dest)
        copied[sid] = dest
if (RAW / "KC_USTAR.csv").exists():
    copied["KC_USTAR"] = RAW / "KC_USTAR.csv"

def read_series(sid: str, col: str | None = None) -> pd.Series:
    if sid not in copied:
        return pd.Series(dtype=float)
    d = pd.read_csv(copied[sid])
    date_col = "observation_date" if "observation_date" in d.columns else None
    if sid == "PHILLY_GDP_VINTAGE":
        d = d[d["Vintage"].astype(str).str.contains("2024 Q2")].copy()
        q = pd.PeriodIndex(d["Quarter"].str.replace(" ", ""), freq="Q-DEC")
        return pd.Series(pd.to_numeric(d["Real_GDP"], errors="coerce").to_numpy(), index=q).dropna()
    if sid == "SPF_TBILL":
        q = pd.PeriodIndex(d["Year"].astype(str) + "Q" + d["Quarter"].astype(str), freq="Q-DEC")
        return pd.Series(pd.to_numeric(d["TBILL6"], errors="coerce").to_numpy(), index=q).dropna()
    col = col or sid
    if date_col is None or col not in d:
        return pd.Series(dtype=float)
    dates = pd.to_datetime(d[date_col], errors="coerce")
    vals = pd.to_numeric(d[col], errors="coerce")
    x = pd.Series(vals.to_numpy(), index=dates).dropna()
    x.index = x.index.to_period("Q-DEC")
    return x.groupby(level=0).mean()

def q_series(sid: str, col: str | None = None, how: str = "mean") -> pd.Series:
    """Quarterly mean or last nonmissing observation in quarter for FRED daily/monthly data."""
    if sid in ("PHILLY_GDP_VINTAGE", "SPF_TBILL"):
        return read_series(sid, col)
    if sid not in copied:
        return pd.Series(dtype=float)
    if sid == "KC_USTAR":
        d = pd.read_csv(copied[sid], header=1)
        dtcol, col = "Date", (col or "Point Estimate.1")
    else:
        d = pd.read_csv(copied[sid])
        dtcol, col = "observation_date", (col or sid)
    if dtcol not in d or col not in d:
        return pd.Series(dtype=float)
    dt = pd.to_datetime(d[dtcol], errors="coerce")
    vals = pd.to_numeric(d[col], errors="coerce")
    x = pd.DataFrame({"q": dt.dt.to_period("Q-DEC"), "date": dt, "v": vals}).dropna()
    if how == "end":
        x = x.sort_values("date").groupby("q", as_index=False).tail(1)
        return pd.Series(x.v.to_numpy(), index=pd.PeriodIndex(x.q, freq="Q-DEC"))
    return x.groupby("q").v.mean()

quarters = pd.period_range("2005Q1", "2026Q3", freq="Q-DEC")
dates = [p.end_time.normalize().strftime("%Y-%m-%d") for p in quarters]

# Extend the GDP history before the modern FRED snapshot with the latest local SPF vintage.
gdp_current = q_series("GDPC1")
gdp_hist = read_series("PHILLY_GDP_VINTAGE")
gdp = gdp_hist[gdp_hist.index < pd.Period("2008Q1", freq="Q-DEC")].combine_first(gdp_current)
pot = q_series("GDPPOT")

def hp_endpoint_gap(x: pd.Series, lam: float = 1600.0) -> pd.Series:
    """Recursive HP endpoint gap; each t is filtered using observations through t only."""
    z = np.log(x.dropna().sort_index().astype(float).to_numpy())
    idx = x.dropna().sort_index().index
    out = np.full(len(z), np.nan)
    for t in range(15, len(z)):
        a = z[:t+1]
        n = len(a)
        trend = solve_hp_trend(a, lam)
        out[t] = 100.0 * (a[-1] - trend[-1])
    return pd.Series(out, index=idx)

def solve_hp_trend(z: np.ndarray, lam: float) -> np.ndarray:
    """Solve the HP normal equations by directly constructing the five-band matrix."""
    n = len(z)
    a = np.eye(n)
    v = (1.0, -2.0, 1.0)
    for i in range(n-2):
        for r in range(3):
            for c in range(3):
                a[i+r, i+c] += lam * v[r] * v[c]
    return np.linalg.solve(a, z)

def hp_full_gap(x: pd.Series, lam: float = 1600.0) -> pd.Series:
    z = np.log(x.dropna().sort_index().astype(float).to_numpy())
    idx = x.dropna().sort_index().index
    n = len(z)
    trend = solve_hp_trend(z, lam)
    return pd.Series(100.0 * (z-trend), index=idx)

def hamilton_gap(x: pd.Series, h: int = 8, p: int = 4, min_obs: int = 40) -> pd.Series:
    """Recursive Hamilton h=8,p=4 residual; coefficient estimates use only prior outcomes."""
    z = np.log(x.dropna().sort_index().astype(float))
    idx = z.index
    out = pd.Series(np.nan, index=idx)
    for j in range(h+p+min_obs, len(z)):
        # For each historical target k<j, use lags k-h through k-h-p+1.
        targets = np.arange(h+p-1, j)
        X = np.column_stack([np.ones(len(targets))] + [z.iloc[targets-h-l].to_numpy() for l in range(p)])
        y = z.iloc[targets].to_numpy()
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        xt = np.array([1.0] + [z.iloc[j-h-l] for l in range(p)], dtype=float)
        out.iloc[j] = 100.0 * (z.iloc[j] - xt @ beta)
    return out

# Daily/monthly series are aggregated as documented; quarter stocks use last observation.
rate3 = q_series("DGS3MO")
rate10 = q_series("DGS10")
rate2 = pd.Series(dtype=float)  # no local DGS2 snapshot; left unavailable rather than fetched over an unverified route
ff = q_series("FEDFUNDS")
gdp_log = np.log(gdp)
gdp_qoq = 400.0 * gdp_log.diff()
gdp_yoy = 100.0 * (gdp_log - gdp_log.shift(4))
pot_growth = 400.0 * np.log(pot).diff()
gdp_qoq_common = gdp_qoq.reindex(quarters)
gap_cbo_pct = 100.0 * (gdp / pot - 1.0)
gap_cbo_log = 100.0 * (np.log(gdp) - np.log(pot))
gap_hp_rec = hp_endpoint_gap(gdp)
gap_hp_full = hp_full_gap(gdp)
gap_hamilton = hamilton_gap(gdp)
gap_growth_trend = gdp_qoq - gdp_qoq.rolling(40, min_periods=40).mean()
gap_growth_potential = gdp_qoq - pot_growth

def monthly_or_daily(sid: str, col: str | None = None, how: str = "mean"):
    return q_series(sid, col, how)

unrate = q_series("UNRATE")
nrou = q_series("NROU")
unemp_count = q_series("UNEMPLOY")
openings = q_series("JTSJOL")
payems = q_series("PAYEMS")
eci = q_series("ECI_FINANCE_WAGES", "CIU202520A000000I")
kc_ustar = q_series("KC_USTAR", "Point Estimate.1")
cpi = q_series("CPIAUCSL")
core_cpi = pd.Series(dtype=float)
nasdaq = q_series("NASDAQCOM", how="end")
sp500 = q_series("SP500", how="end")
vix = q_series("VIXCLS")
baa = q_series("BAA10Y")
nfci_credit = q_series("NFCICREDIT")
cre_yoy = q_series("CRE_YOY", "COMREPUSQ159N")
bank_loans = q_series("BUSLOANS")
issuance = q_series("Z1_EQUITY_ISSUANCE", "BOGZ1FU103164155Q") / 4000.0  # annual rate in USD millions -> quarterly flow, USD bn
spf = read_series("SPF_TBILL")

def log_growth(x: pd.Series, annualize: bool = False, lag: int = 1) -> pd.Series:
    d = np.log(x.where(x > 0)) - np.log(x.where(x > 0)).shift(lag)
    return (400.0 if annualize else 100.0) * d

cpi_qoq = 400.0 * np.log(cpi).diff()
cpi_yoy = 100.0 * (np.log(cpi) - np.log(cpi.shift(4)))
eci_yoy = 100.0 * (np.log(eci) - np.log(eci.shift(4)))
payems_yoy = 100.0 * (np.log(payems) - np.log(payems.shift(4)))
openings_per_unemployed = np.log(openings / unemp_count)
nasdaq_ret = 100.0 * (np.log(nasdaq) - np.log(nasdaq.shift(1)))
sp500_ret = 100.0 * (np.log(sp500) - np.log(sp500.shift(1)))
vix_change = vix.diff()
nfci = pd.Series(dtype=float)
baa_q = baa

# Daily realized S&P volatility: annualized stdev of daily log returns within each quarter.
sp500_raw = pd.read_csv(copied["SP500"])
sp500_raw["observation_date"] = pd.to_datetime(sp500_raw.observation_date)
sp500_raw["SP500"] = pd.to_numeric(sp500_raw.SP500, errors="coerce")
sp500_raw = sp500_raw.dropna().sort_values("observation_date")
sp500_raw["r"] = np.log(sp500_raw.SP500).diff()
sp500_raw["q"] = sp500_raw.observation_date.dt.to_period("Q-DEC")
rv = sp500_raw.groupby("q").r.std() * math.sqrt(252.0) * 100.0

# Morgan Stanley reported quarter-end balance-sheet items; source file is USD thousands.
bs = pd.read_csv(copied["MS_BALANCE_SHEET"])
bs["q"] = bs.Date.astype(str).str.replace(" ", "", regex=False).map(lambda x: pd.Period(x, freq="Q-DEC"))
bs = bs.set_index("q").drop(columns="Date").apply(pd.to_numeric, errors="coerce") / 1e6  # USD bn
fee = pd.read_csv(copied["MS_FEE_ASSETS"])
fee["q"] = fee.quarter.astype(str).str.replace(" ", "", regex=False).map(lambda x: pd.Period(x, freq="Q-DEC"))
fee = fee.set_index("q")

def bscol(col: str) -> pd.Series:
    return bs[col]
def feecol(col: str) -> pd.Series:
    return pd.to_numeric(fee[col], errors="coerce")

def q_union(*s):
    z = pd.PeriodIndex([], freq="Q-DEC")
    for x in s:
        z = z.union(pd.PeriodIndex(x.index, freq="Q-DEC"))
    return z

# Metadata are intentionally one row per tested variable; unavailable candidate series
# remain explicit all-missing rows so screeners cannot mistake them for observed zeros.
FED = "https://fred.stlouisfed.org/series/"
LIT_FED = "https://www.federalreserve.gov/supervisionreg/files/pre-provision-net-revenue-models.pdf"
LIT_FED_2023 = "https://www.federalreserve.gov/publications/2023-june-supervisory-stress-test-methodology-descriptions-supervisory-models.htm"
LIT_BORIO = "https://www.bis.org/publ/work514.htm"
LIT_TRADING = "https://www.federalreserve.gov/econres/notes/feds-notes/trading-activities-at-systemically-important-banks-part-3-what-drives-trading-performance-20170710.html"
LIT_STIROH = "https://www.newyorkfed.org/research/staff_reports/sr154.html"
LIT_COVAS = "https://www.federalreserve.gov/pubs/feds/2013/201355/"
LIT_ALBERTAZZI = "https://www.bancaditalia.it/pubblicazioni/temi-discussione/2006/2006-0601/index.html?com.dotmarketing.htmlpage.language=1"
LIT_HAMILTON = "https://www.aeaweb.org/articles?id=10.1257/jep.32.3.71"

defs = []
def add(vid, name, cat, source, series, url, freq, agg, trans, units, vintage, lag, reason, lit, s):
    defs.append(dict(variable_id=vid, name=name, category=cat, source=source, series_id=series, url=url,
                     native_frequency=freq, quarterly_aggregation=agg, transformation_applied=trans,
                     units=units, real_time_vintage_available=vintage, publication_lag_quarters=lag,
                     literature_reason=reason, literature_source_url=lit, _series=s))

for vid, nm, sid, s, lag, reason, lit in [
 ("fed_funds_rate", "Effective federal funds rate", "FEDFUNDS", ff, 0, "Policy-rate level affects deposit and wholesale funding costs and deposit betas.", LIT_BORIO),
 ("treasury_3m", "3-month Treasury constant-maturity yield", "DGS3MO", rate3, 0, "Short Treasury rates proxy floating-rate benchmarks and liability repricing; Fed PPNR uses Treasury yields in interest lines.", LIT_FED),
 ("treasury_2y", "2-year Treasury constant-maturity yield", "DGS2", rate2, 0, "Intermediate maturity captures repricing expectations and term-structure conditions; no local raw snapshot was available.", LIT_FED),
 ("treasury_10y", "10-year Treasury constant-maturity yield", "DGS10", rate10, 0, "Long Treasury yields affect asset yields and term structure; Fed PPNR documentation identifies Treasury yields as core interest-line drivers.", LIT_FED),
 ("spread_10y_3m", "10-year minus 3-month Treasury yield", "DGS10-DGS3MO", rate10-rate3, 0, "Yield-curve slope is associated with bank profitability and net interest margins.", LIT_BORIO),
 ("spread_2y_10y", "10-year minus 2-year Treasury yield", "DGS10-DGS2", rate10-rate2, 0, "Alternative term-spread proxy for profitability and market expectations; unavailable without a DGS2 snapshot.", LIT_BORIO),
]: add(vid,nm,"rates","Federal Reserve / FRED",sid,FED+sid,"daily/monthly","mean","none" if "spread_" not in vid else "diff","percent or percentage points","yes",lag,reason,lit,s)

for vid,nm,s,trans,unit,reason,lit in [
 ("gdp_level_log","Log real GDP level",gdp_log,"log","log chained 2017 USD bn","Firm revenues, operating costs and fee demand scale with real economic activity.",LIT_FED_2023),
 ("gdp_growth_qoq_ann","Real GDP growth, quarter-on-quarter annualized",gdp_qoq,"diff","percent annual rate","Fed PPNR models include real GDP growth for several noninterest components; cyclical activity also shifts bank profits.",LIT_FED),
 ("gdp_growth_yoy","Real GDP growth, year-on-year",gdp_yoy,"pct_change","percent year-on-year","Year-on-year growth is a less noisy activity proxy for recurring revenues and expenses.",LIT_ALBERTAZZI),
]: add(vid,nm,"real_activity","BEA GDP via FRED; pre-2008 history from Philadelphia Fed real-time GDP vintage","GDPC1",FED+"GDPC1","quarterly","end",trans,unit,"yes",1,reason,lit,s)

for vid,nm,s,unit,reason,lit in [
 ("gdp_gap_cbo_pct","CBO potential GDP output gap, percent of potential",gap_cbo_pct,"percent of potential","CBO potential GDP provides the standard estimate of cyclical slack; Fed stress-testing work uses GDP-based gaps/activity measures.",LIT_FED_2023),
 ("gdp_gap_cbo_log","CBO output gap, log difference",gap_cbo_log,"log points x 100","Log deviation from CBO potential is a scale-consistent output-gap alternative.",LIT_FED_2023),
 ("gdp_gap_hp_recursive","Recursive one-sided HP output gap, lambda=1600",gap_hp_rec,"log points x 100","An endpoint-only HP estimate supplies a transparent, no-future-observation measure of cyclical slack.",LIT_HAMILTON),
 ("gdp_gap_hp_fullsample","Two-sided full-sample HP output gap, lambda=1600",gap_hp_full,"log points x 100","Conventional HP benchmark for output-cycle sensitivity; full-sample values use future GDP and must be treated as ex-post only.",LIT_HAMILTON),
 ("gdp_gap_hamilton_8_4","Recursive Hamilton (2018) GDP gap, h=8,p=4",gap_hamilton,"log points x 100","Hamilton proposes a regression-based alternative to HP detrending; local project work has also examined this gap in NIR models.",LIT_HAMILTON),
 ("gdp_growth_dev_trailing10y","GDP growth deviation from trailing 10-year mean",gap_growth_trend,"percentage points","Growth relative to a trailing 40-quarter mean isolates cyclical acceleration while using no future GDP.",LIT_ALBERTAZZI),
 ("gdp_growth_minus_potential","GDP growth minus CBO potential growth",gap_growth_potential,"percentage points","Growth relative to potential growth separates cyclical growth from estimated capacity growth.",LIT_FED_2023),
]: add(vid,nm,"output_gap","BEA GDP / CBO potential GDP; recursive transforms built from local GDP histories","GDPC1;GDPPOT",FED+"GDPC1", "quarterly","end","gap method",unit,"no",1,reason,lit,s)

for vid,nm,s,series,source,url,freq,trans,unit,lag,reason,lit in [
 ("unemployment_rate","Civilian unemployment rate",unrate,"UNRATE","BLS via FRED",FED+"UNRATE","monthly","none","percent of labor force",1,"Labor-market slack and cyclical stress relate to loan demand, wealth-management flows and operating costs.",LIT_FED_2023),
 ("natural_unemployment_rate_cbo","CBO noncyclical rate of unemployment",nrou,"NROU","CBO via FRED",FED+"NROU","quarterly","none","percent",1,"A natural-rate benchmark makes the cyclical unemployment gap interpretable; this is CBO, not a Fed-produced series.",LIT_ALBERTAZZI),
 ("unemployment_gap_cbo","Unemployment rate minus CBO noncyclical rate",unrate-nrou,"UNRATE-NROU","BLS / CBO via FRED",FED+"UNRATE","monthly + quarterly","diff","percentage points",1,"A slack gap can affect demand for financial services and cost pressures; subtract CBO NROU from unemployment.",LIT_ALBERTAZZI),
 ("natural_unemployment_rate_kcfed","Kansas City Fed model-based natural unemployment rate u*",kc_ustar,"KC Fed model-based u*","Federal Reserve Bank of Kansas City", "https://www.kansascityfed.org/data-and-trends/kansas-city-fed-model-based-natural-rate-of-interest-and-natural-unemployment-rate/", "monthly", "none", "percent", 1, "The KC Fed publishes a monthly model-based u*; it is a direct alternative benchmark for labor-market slack, but is model-based and not an official FOMC estimate.", "https://www.kansascityfed.org/economic-bulletin/introducing-new-monthly-estimates-of-the-natural-rate-of-interest-and-natural-unemployment-rate/"),
 ("unemployment_gap_kcfed","Unemployment rate minus Kansas City Fed model-based u*",unrate-kc_ustar,"UNRATE-KC u*","BLS and Kansas City Fed", "https://fred.stlouisfed.org/series/UNRATE", "monthly", "diff", "percentage points", 1, "A direct unemployment gap against a Fed-bank model-based u* tests whether estimated labor slack adds information beyond the CBO NROU gap.", "https://www.kansascityfed.org/data-and-trends/kansas-city-fed-model-based-natural-rate-of-interest-and-natural-unemployment-rate/"),
 ("payrolls_growth_yoy","Nonfarm payroll employment growth, year-on-year",payems_yoy,"PAYEMS","BLS via FRED",FED+"PAYEMS","monthly","pct_change","percent year-on-year",1,"Employment growth provides a second real-activity and labor-demand measure for bank revenue and compensation.",LIT_FED_2023),
 ("finance_wage_growth_yoy","Financial activities ECI wages growth, year-on-year",eci_yoy,"CIU202520A000000I","BLS ECI via FRED",FED+"CIU202520A000000I","quarterly","pct_change","percent year-on-year",1,"Financial-sector wage inflation directly proxies compensation-cost pressure for a broker-dealer and bank holding company.",LIT_FED),
 ]:
    vintage = "no" if vid in ("natural_unemployment_rate_kcfed", "unemployment_gap_kcfed") else "yes"
    add(vid,nm,"labor",source,series,url,freq,"mean" if freq=="monthly" else "end",trans,unit,vintage,lag,reason,lit,s)

add("cpi_inflation_qoq_ann","Headline CPI inflation, quarter-on-quarter annualized", "prices", "BLS CPI via FRED", "CPIAUCSL", FED+"CPIAUCSL", "monthly", "mean", "diff", "percent annual rate", "yes", 1, "Inflation changes nominal wage and operating expense growth and can interact with nominal revenues.", LIT_ALBERTAZZI, cpi_qoq)
add("core_cpi_inflation_yoy","Core CPI inflation, year-on-year", "prices", "BLS CPI via FRED", "CPILFESL", FED+"CPILFESL", "monthly", "mean", "pct_change", "percent year-on-year", "yes", 1, "Core inflation isolates persistent cost pressure; no local CPILFESL raw snapshot was available.", LIT_ALBERTAZZI, core_cpi)

for vid,nm,s,sid,trans,unit,reason in [
 ("sp500_log_level","S&P 500 log quarter-end level",sp500,"SP500","log","log index points","Fed PPNR models feature stock returns for noninterest revenues and expenses; the level is retained for cointegration/scale alternatives."),
 ("sp500_return_qoq","S&P 500 quarter-on-quarter log return",sp500_ret,"SP500","pct_change","percent per quarter","Equity-market returns proxy valuation, asset-management fees, issuance windows and market activity."),
 ("nasdaq_log_level","NASDAQ Composite log quarter-end level",nasdaq,"NASDAQCOM","log","log index points","Equity levels proxy market valuation and fee-based asset bases; Fed models use equity market conditions."),
 ("nasdaq_return_qoq","NASDAQ Composite quarter-on-quarter log return",nasdaq_ret,"NASDAQCOM","pct_change","percent per quarter","Market returns can move asset-management fees and investment-banking conditions; Fed PPNR documentation identifies returns among relevant factors."),
]: add(vid,nm,"equity","NASDAQ / S&P via FRED",sid,FED+sid,"daily","end",trans,unit,"yes",0,reason,LIT_FED,s)

add("vix_quarterly_mean","CBOE VIX quarterly mean", "volatility", "CBOE VIX via FRED", "VIXCLS", FED+"VIXCLS", "daily", "mean", "none", "index points", "yes", 0, "Implied volatility is a direct market-stress proxy; Fed's bank trading-revenue study documents sensitivity to volatility.", LIT_TRADING, vix)
add("sp500_realized_vol_q","S&P 500 realized volatility, annualized within quarter", "volatility", "S&P 500 via FRED; author calculation", "SP500 daily log returns", FED+"SP500", "daily", "mean", "none", "percent annualized", "yes", 0, "Realized equity volatility captures market conditions relevant to trading revenue and operating expenses.", LIT_TRADING, rv)

add("baa_corporate_spread","Moody's Baa minus 10-year Treasury spread", "credit", "Moody's / Treasury via FRED", "BAA10Y", FED+"BAA10Y", "daily", "mean", "none", "percentage points", "yes", 0, "Corporate spreads proxy credit conditions; Federal Reserve PPNR models include corporate spreads in some income and expense equations.", LIT_FED, baa_q)
add("nfci_credit_subindex","Chicago Fed NFCI credit subindex", "credit", "Federal Reserve Bank of Chicago via FRED", "NFCICREDIT", FED+"NFCICREDIT", "weekly", "mean", "none", "index points", "yes", 1, "Credit tightening captures broad funding and borrower stress; it can affect fee activity and financing costs.", LIT_COVAS, nfci_credit)
add("high_yield_oas","ICE BofA US High Yield Index OAS", "credit", "ICE BofA / FRED", "BAMLH0A0HYM2", FED+"BAMLH0A0HYM2", "daily", "mean", "none", "percentage points", "yes", 0, "High-yield spreads proxy risk appetite and market stress relevant to trading and underwriting; no local raw snapshot was available.", LIT_FED, pd.Series(dtype=float))
add("nfci_broad","Chicago Fed National Financial Conditions Index", "financial_conditions", "Federal Reserve Bank of Chicago via FRED", "NFCI", FED+"NFCI", "weekly", "mean", "none", "index points", "yes", 1, "Broad financial conditions summarize risk, credit and leverage conditions that may influence bank and broker-dealer activity.", LIT_COVAS, nfci)

add("cre_prices_yoy","Commercial real estate price growth, year-on-year", "housing_cre", "Moody's Analytics via FRED", "COMREPUSQ159N", FED+"COMREPUSQ159N", "quarterly", "end", "none", "percent year-on-year", "no", 1, "Commercial real estate conditions proxy collateral values, lending and stress-related revenue channels.", LIT_FED_2023, cre_yoy)
add("house_prices_log","S&P CoreLogic Case-Shiller national home price log index", "housing_cre", "S&P Dow Jones Indices via FRED", "CSUSHPISA", FED+"CSUSHPISA", "monthly", "mean", "log", "log index points", "yes", 1, "House-price cycles influence mortgage-related activity and broad balance-sheet conditions; no local CSUSHPISA raw snapshot was available.", LIT_FED_2023, pd.Series(dtype=float))
add("wti_oil_log","WTI crude oil log price", "commodities_fx", "EIA via FRED", "DCOILWTICO", FED+"DCOILWTICO", "daily", "mean", "log", "log USD per barrel", "yes", 0, "Energy prices proxy macro shocks and inflation/cost pressure; candidate only, no local raw snapshot was available.", LIT_ALBERTAZZI, pd.Series(dtype=float))
add("broad_dollar_log","Real broad trade-weighted dollar log index", "commodities_fx", "Federal Reserve via FRED", "DTWEXBGS", FED+"DTWEXBGS", "daily", "mean", "log", "log index points", "yes", 0, "Dollar movements may affect global capital-markets activity and foreign-currency asset values; no local raw snapshot was available.", LIT_FED_2023, pd.Series(dtype=float))

add("bank_loans_log","Loans and leases at all commercial banks, log quarterly mean", "liquidity_funding", "Federal Reserve H.8 via FRED", "BUSLOANS", FED+"BUSLOANS", "monthly", "mean", "log", "log USD millions", "yes", 1, "Aggregate credit supply and loan growth proxy banking-system balance-sheet demand and funding conditions.", LIT_COVAS, np.log(bank_loans.where(bank_loans>0)))
add("bank_loans_growth_qoq_ann","Loans and leases at all commercial banks growth, q/q annualized", "liquidity_funding", "Federal Reserve H.8 via FRED", "BUSLOANS", FED+"BUSLOANS", "monthly", "mean", "diff", "percent annual rate", "yes", 1, "Aggregate loan growth is a balance-sheet expansion control; Fed and banking literature relate balance-sheet composition to PPNR.", LIT_FED, log_growth(bank_loans, annualize=True))
add("bank_deposits_growth_yoy","Deposits at all commercial banks growth, year-on-year", "liquidity_funding", "Federal Reserve H.8 via FRED", "DPSACBW027SBOG", FED+"DPSACBW027SBOG", "weekly", "mean", "pct_change", "percent year-on-year", "yes", 1, "System-wide deposit growth is relevant to funding quantities and competition for deposit balances; no local raw snapshot was available.", LIT_BORIO, pd.Series(dtype=float))
add("money_market_fund_assets_log","Money market mutual fund assets, log", "liquidity_funding", "Federal Reserve Financial Accounts via FRED", "MMMFFAQ027S", FED+"MMMFFAQ027S", "quarterly", "end", "log", "log USD millions", "yes", 1, "Money-market fund assets proxy cash competition and short-term funding migration; no local raw snapshot was available.", LIT_BORIO, pd.Series(dtype=float))
add("corporate_equity_issuance_flow","Net corporate equity issuance, quarterly flow", "issuance_activity", "Federal Reserve Financial Accounts / Z.1 via FRED", "BOGZ1FU103164155Q", FED+"BOGZ1FU103164155Q", "quarterly", "sum", "none", "USD billions per quarter", "yes", 1, "Equity issuance is a plausible investment-banking fee-cycle indicator; local project evidence finds limited incremental value conditional on equity prices.", LIT_FED, issuance)
add("spf_tbill_4q_ahead","SPF median 3-month Treasury bill forecast, four quarters ahead", "expectations", "Philadelphia Fed Survey of Professional Forecasters", "TBILL6", "https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters", "quarterly survey", "end", "none", "percent", "yes", 0, "Survey expectations provide an ex-ante rates path for NII and deposit repricing; release dates are recorded in the source table.", LIT_BORIO, spf)

# Balance-sheet drivers: local Y-9C-derived history in USD billions, published as quarter-end stocks.
bs_defs = [
 ("ms_total_assets","Morgan Stanley total assets","Total assets","balance-sheet scale shifts modelled PPNR levels and the asset denominator."),
 ("ms_total_liabilities","Morgan Stanley total liabilities","Total liabilities","Liability scale and composition affect funding costs and balance-sheet risk."),
 ("ms_equity_capital","Morgan Stanley equity capital, assets minus liabilities","Total assets - Total liabilities","Capital/equity capacity relates to business scale, leverage and risk-taking."),
 ("ms_interest_bearing_balances","Morgan Stanley interest-bearing balances, US plus foreign","Interest-bearing balances US + foreign","Cash and interest-bearing balances are relevant earning assets in supervisory PPNR models."),
 ("ms_deposits_interest_bearing","Morgan Stanley interest-bearing deposits, domestic plus foreign","Interest-bearing domestic deposits + foreign deposits","Deposit balances and composition affect interest expense and deposit beta; Fed guidance emphasizes current liability positions."),
 ("ms_loans_held_for_investment","Morgan Stanley loans held for investment","Loans held for investment","Loan balances are core interest-earning assets and scale controls for interest income."),
 ("ms_trading_assets","Morgan Stanley trading assets","Trading assets","Trading asset positions are direct exposures for trading interest income and market-sensitive revenues."),
 ("ms_trading_liabilities","Morgan Stanley trading liabilities","Trading liabilities","Trading liabilities are interest-expense and funding exposures in Fed PPNR component models."),
 ("ms_repos","Morgan Stanley repurchase agreements","Repos","Repo balances proxy secured wholesale funding and interest expense exposure."),
 ("ms_reverse_repos","Morgan Stanley reverse repurchase agreements","Reverse repos","Reverse repos proxy secured lending and interest-earning asset exposure."),
 ("ms_securities_afs","Morgan Stanley available-for-sale securities","Available-for-sale securities","AFS securities are interest-earning assets and market-sensitive balance-sheet exposures."),
 ("ms_securities_htm","Morgan Stanley held-to-maturity securities","Held-to-maturity securities","HTM securities are interest-earning assets and a balance-sheet composition control."),
 ("ms_other_borrowed_money","Morgan Stanley other borrowed money","Other borrowed money","Other borrowings proxy wholesale funding and NII expense exposure."),
 ("ms_subordinated_debt","Morgan Stanley subordinated debt","Subordinated debt","Subordinated debt is a distinct interest-expense/funding liability in supervisory component definitions."),
]
for vid,nm,col,reason in bs_defs:
    if vid=="ms_equity_capital": s=bs["Total assets"]-bs["Total liabilities"]
    elif vid=="ms_interest_bearing_balances": s=bs["Interest-bearing balances US"]+bs["Interest-bearing balances foreign"]
    elif vid=="ms_deposits_interest_bearing": s=bs["Interest-bearing domestic deposits"]+bs["Interest-bearing foreign deposits"]
    else: s=bs[col]
    series=col
    add(vid,nm,"ms_balance_sheet","Morgan Stanley FR Y-9C consolidated balance-sheet local extract (USD thousands converted to USD bn)",series,"https://www.federalreserve.gov/apps/reportingforms/Report/Index/FR_Y-9C","quarterly","end","none","USD billions","yes",1,reason,LIT_FED,s)
add("ms_fee_based_client_assets","Morgan Stanley fee-based client assets", "ms_balance_sheet", "Morgan Stanley quarterly earnings releases and filings; local extraction ledger", "fee_based_client_assets_USD_bn", "https://www.morganstanley.com/about-us-ir", "quarterly", "end", "none", "USD billions", "yes", 1, "Fee-based client assets scale wealth-management recurring asset-management fees; firm-specific stock is a direct PPNR denominator/driver.", LIT_FED_2023, feecol("fee_based_client_assets_USD_bn"))

# Normalize dates and emit a complete date x variable grid, retaining missing values as blanks.
rows=[]; meta=[]
for d in defs:
    s=d.pop("_series")
    if not isinstance(s, pd.Series): s=pd.Series(dtype=float)
    s=s.copy()
    try: s.index=pd.PeriodIndex(s.index, freq="Q-DEC")
    except Exception: pass
    s=s.groupby(level=0).last().reindex(quarters)
    missing=int(s.isna().sum())
    present=s.dropna()
    d["coverage_start"]=present.index.min().end_time.normalize().strftime("%Y-%m-%d") if len(present) else ""
    d["coverage_end"]=present.index.max().end_time.normalize().strftime("%Y-%m-%d") if len(present) else ""
    d["missing_quarters"]=missing
    meta.append(d)
    for q,dt,val in zip(quarters,dates,s.to_numpy()):
        rows.append({"date":dt,"variable_id":d["variable_id"],"value":"" if pd.isna(val) else float(val)})

long=pd.DataFrame(rows, columns=["date","variable_id","value"])
long.to_csv(OUT/"drivers_long.csv", index=False, na_rep="")
metadata=pd.DataFrame(meta)
required=["variable_id","name","category","source","series_id","url","native_frequency","quarterly_aggregation","transformation_applied","units","real_time_vintage_available","publication_lag_quarters","literature_reason","literature_source_url","coverage_start","coverage_end","missing_quarters"]
metadata[required].to_csv(OUT/"drivers_meta.csv", index=False)

post=[]
for dt in dates:
    if dt > "2024-06-30":
        for d in defs:
            post.append({"date":dt,"variable_id":d["variable_id"],"after_2024Q2":True})
pd.DataFrame(post,columns=["date","variable_id","after_2024Q2"]).to_csv(OUT/"post_cutoff_rows.csv",index=False)

# Hash raw snapshots exactly as bundled; the timestamp is when this bundle copied the inputs.
build_ts=datetime.now(timezone.utc).isoformat(timespec="seconds")
dl=[]
for sid,path in copied.items():
    if sid in ("MS_BALANCE_SHEET","MS_FEE_ASSETS","PHILLY_GDP_VINTAGE","SPF_TBILL"):
        url={"MS_BALANCE_SHEET":"https://www.ffiec.gov/nicpubweb/nicweb/HCSDownload.aspx", "MS_FEE_ASSETS":"https://www.morganstanley.com/about-us-ir", "PHILLY_GDP_VINTAGE":"https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/real-time-data-set-for-macroeconomists", "SPF_TBILL":"https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters"}[sid]
    elif sid == "KC_USTAR":
        url="https://kcresearch-share.kansascityfed.org/kc-mbnr/KCFed_ModelBased_Rstar_Ustar.csv"
    else:
        col=sid if sid not in ("ECI_FINANCE_WAGES","CRE_YOY","Z1_EQUITY_ISSUANCE") else {"ECI_FINANCE_WAGES":"CIU202520A000000I","CRE_YOY":"COMREPUSQ159N","Z1_EQUITY_ISSUANCE":"BOGZ1FU103164155Q"}[sid]
        url=FED+col
    dl.append({"series":sid,"url":url,"timestamp":build_ts,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
pd.DataFrame(dl,columns=["series","url","timestamp","sha256"]).to_csv(OUT/"download_log.csv",index=False)

# Coverage and shape diagnostics.
coverage=metadata[["variable_id","category","coverage_start","coverage_end","missing_quarters"]].copy()
coverage.to_csv(OUT/"coverage_by_variable.csv",index=False)
print(f"Built {len(defs)} variables, {len(long)} long rows, {len(copied)} bundled raw inputs at {OUT}")
