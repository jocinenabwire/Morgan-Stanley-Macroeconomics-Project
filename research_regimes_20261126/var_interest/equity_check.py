"""Matched equity-index augmentation tests for interest and PPNR."""

from dataclasses import replace
import hashlib
import json

import numpy as np
import pandas as pd
from scipy.stats import f
from statsmodels.stats.multitest import multipletests

import screen_var_model as screen
from interest_data import (
    CUTOFF, DATABASE, HERE, ROOT, GROSS, BALANCE, RATES, AGG, indexed, rate_path,
)
from interest_model import (
    Spec, arrays, equation_stats, estimator, fit_system, levels, predict, response_metrics, seasonal,
)

EQUITY = ("DJIA", "Fed total stock", "S&P 500", "Nasdaq")
DATA = HERE / "data"
DJIA = DATA / "djia_quarterly_2008q4_2024q2.csv"
OVERLAP = DATA / "djia_fred_overlap.csv"
FED = ROOT / "2025-Table_1A_Historic_Domestic.csv"
DJIA_YAHOO = DATA / "djia_yahoo_daily.json"
SP500_YAHOO = DATA / "sp500_yahoo_daily.json"
SP500_FRED = DATABASE / "raw/SP500.csv"


def quarters(series):
    return pd.PeriodIndex(series.str.replace(" ", "", regex=False), freq="Q")


def yahoo_close(path, ticker):
    chart = json.loads(path.read_text())["chart"]["result"][0]
    assert chart["meta"]["symbol"] == ticker
    dates = pd.to_datetime(chart["timestamp"], unit="s", utc=True).tz_convert(
        "America/New_York").tz_localize(None).normalize()
    close = pd.Series(chart["indicators"]["quote"][0]["close"], index=dates).dropna().sort_index()
    return close.groupby(close.index.to_period("Q")).last().loc["2008Q4":CUTOFF]


def market_data(write):
    archived = pd.read_csv(DJIA)
    archived.index = quarters(archived.pop("quarter"))
    overlap = indexed(OVERLAP, "observation_date").dropna().groupby(level=0).last()
    djia_yahoo = yahoo_close(DJIA_YAHOO, "^DJI")
    comparable = archived.join(djia_yahoo.rename("Yahoo")).join(overlap)
    comparable["difference_MMAC_Yahoo"] = comparable.close - comparable.Yahoo
    comparable["difference_FRED_Yahoo"] = comparable.DJIA - comparable.Yahoo
    assert comparable.Yahoo.notna().all() and comparable.difference_MMAC_Yahoo.abs().max() < 2
    assert comparable.difference_FRED_Yahoo.abs().max() < .005
    write("djia_source_overlap", comparable, index=True)
    djia = overlap.DJIA.combine_first(djia_yahoo)
    sp500_fred = indexed(SP500_FRED, "observation_date").dropna().groupby(level=0).last().SP500.loc[:CUTOFF]
    sp500_yahoo = yahoo_close(SP500_YAHOO, "^GSPC")
    common = sp500_yahoo.reindex(sp500_fred.index) - sp500_fred
    assert common.abs().max() < .005
    write("sp500_source_overlap", pd.DataFrame({"FRED": sp500_fred, "Yahoo": sp500_yahoo,
                                               "difference": common}), index=True)
    sp500 = sp500_fred.combine_first(sp500_yahoo)

    compare = archived.join(overlap, how="inner").rename(columns={"close": "MMAC_Stooq", "DJIA": "FRED_SP"})
    compare["difference"] = compare.MMAC_Stooq - compare.FRED_SP
    assert len(compare) >= 25 and compare.difference.abs().max() < 2

    fed = pd.read_csv(FED)
    fed = fed.loc[fed["Scenario Name"].eq("Actual")].copy()
    fed.index = quarters(fed.Date)
    broad = fed["Dow Jones Total Stock Market Index (Level)"].loc[archived.index]
    drivers = indexed(DATABASE / "drivers_long.csv", "date")
    wide = drivers.reset_index().pivot(index="quarter", columns="variable_id", values="value")
    equity = pd.DataFrame({"DJIA": 100 * np.log(djia.round(2)).diff(),
                           "Fed total stock": 100 * np.log(broad).diff(),
                           "S&P 500": 100 * np.log(sp500.round(2)).diff(), "Nasdaq": wide.nasdaq_return_qoq})
    equity = equity.reindex(pd.period_range("2009Q1", CUTOFF, name="quarter"))
    assert equity.notna().all().all()
    write("equity_inputs_2009q1_2024q2", equity, index=True)

    data_paths = [DJIA, OVERLAP, DATA / "djia_mmac.rda", DJIA_YAHOO, SP500_YAHOO, SP500_FRED, FED,
                  HERE / "screen_var_model.py", DATABASE / "drivers_long.csv",
                  HERE.parent / "var_screen/full_v2/results_single.csv", AGG]
    write("equity_input_manifest", [dict(path=str(p.relative_to(ROOT)),
                                        sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in data_paths])
    return equity, wide.baa_corporate_spread


def f_test(x, actual, residual, remove):
    if not remove:
        return np.full(actual.shape[1], np.nan)
    reduced = np.delete(x, remove, axis=1)
    coefficients, _ = estimator(reduced, actual, None, None)
    restricted = actual - np.einsum("ni,ij->nj", reduced, coefficients)
    sse0 = (restricted ** 2).sum(axis=0)
    sse = (residual ** 2).sum(axis=0)
    df = x.shape[0] - x.shape[1]
    statistic = np.maximum(sse0 - sse, 0) / len(remove) / (sse / df)
    return f.sf(statistic, len(remove), df)


def interest(equity, frame, margin, rates, bank, saved, vintages):
    fits, forecast = [], []
    anchors = (
        Spec((), ("NII",), "endog"), Spec((), GROSS, "endog"), Spec(("deposits",), GROSS, "endog"),
        Spec(BALANCE, GROSS, "endog", prior=.30),
        Spec(BALANCE, GROSS, "exog", prior=.15, variant="tight"),
    )
    sample = frame.loc[:CUTOFF].join(equity).dropna()
    for parent in anchors:
        for index in ("", *EQUITY):
            spec = replace(parent, market=index)
            y, d, z = arrays(spec, sample)
            fit = fit_system(spec, y, d, z)
            p = np.full(len(spec.outputs), np.nan)
            shares = p.copy()
            if index:
                _, _, variance, _ = response_metrics(fit)
                idx = spec.states.index(index)
                shares = variance[1, :, idx]
                if not spec.prior:
                    p = f_test(fit.x, fit.y @ spec.projection, fit.residual @ spec.projection, [4 + idx])
            for row, pval, share in zip(equation_stats(fit), p, shares):
                fits.append({**row, "system": parent.name, "index": index or "No equity",
                             "p_value": pval, "equity_fevd_h4": share, "root": fit.root})
            for origin in saved.index.get_level_values(0).unique():
                history = sample.loc[:origin].tail(32)
                assert len(history) == 32 and history.index.max() == origin
                y, d, z = arrays(spec, history)
                fit = fit_system(spec, y, d, z)
                quarters_ = pd.period_range(origin + 1, periods=9, freq="Q")
                assert quarters_[-1] <= CUTOFF
                conditions = ("endogenous",) if z is None else ("flat", "spf")
                for condition in conditions:
                    future = None if z is None else rate_path(origin, rates, vintages, condition, 9)
                    path = predict(fit, y, seasonal(quarters_), z, future)
                    start = margin.loc[origin, list(spec.outputs)].to_numpy()
                    amount = levels(path, spec, start) * bank.total_assets.loc[origin] / 40000
                    for j, outcome in enumerate(spec.outputs):
                        observed = {"II": "tot_int_income", "IE": "tot_int_expense", "NII": "NII"}[outcome]
                        for h, t in enumerate(quarters_, 1):
                            benchmark = saved.loc[(origin, h), "ensemble"] if outcome == "NII" else np.nan
                            forecast.append(dict(system=parent.name, index=index or "No equity",
                                                 condition=condition, outcome=outcome, bridge="USD bn",
                                                 origin=str(origin), target=str(t), h=h,
                                                 actual=bank.loc[t, observed], forecast=amount[h-1, j],
                                                 repeat=bank.loc[origin, observed], ensemble=benchmark,
                                                 root=fit.root))
    return fits, forecast


def ppnr(equity, credit, frame, bank):
    fits, forecasts = [], []
    b = indexed(AGG, "Date").loc[:CUTOFF].rename(columns={"NIR_IB_advisory_AM_C888": "C888"})
    transformed = b[["PPNR", "NIR", "NIE", "C888"]].mul(10000 / b.Total_assets_pit, axis=0)
    np.testing.assert_allclose(b.PPNR, bank.loc[b.index, "NII"] + b.NIR - b.NIE, atol=1e-10)
    drivers = frame[["short", "slope"]].join(credit.rename("Baa")).join(equity)
    forms = [
        ("PPNR direct", (), ("PPNR",), ("PPNR",), np.eye(1)),
        ("PPNR rates and credit", ("short", "slope", "Baa"), ("PPNR",), ("PPNR",), np.eye(1)),
        ("Noninterest joint", (), ("NIR", "NIE"), ("NIR", "NIE", "NNI"), np.array([[1, 0], [0, 1], [1, -1]])),
        ("Fees C888", (), ("C888",), ("C888",), np.eye(1)),
    ]
    origins = pd.period_range("2017Q1", "2023Q2", freq="Q")
    for system, controls, bank_states, outcomes, projection in forms:
        for index in ("", *EQUITY):
            macro = list(controls) + ([index] if index else [])
            concat = drivers[macro].join(transformed[list(bank_states)]).dropna()
            y = concat.to_numpy()
            d = screen.seasonal(concat.index)
            fit = screen.fit_var(y, d, 1, len(macro))
            fitted_target = fit.y[fit.rows, len(macro):] @ projection.T
            errors = fit.residuals[:, len(macro):] @ projection.T
            r2 = 1 - (errors ** 2).sum(axis=0) / ((fitted_target - fitted_target.mean(axis=0)) ** 2).sum(axis=0)
            adj = 1 - (1 - r2) * (len(errors) - 1) / (len(errors) - fit.x.shape[1])
            p = f_test(fit.x, fitted_target, errors, [4 + macro.index(index)] if index else [])
            variance = (screen.impulse_paths(fit, projection)[:4] ** 2).sum(axis=0)
            shares = (variance[:, macro.index(index)] / variance.sum(axis=1) if index else np.full(len(outcomes), np.nan))
            for j, outcome in enumerate(outcomes):
                fits.append(dict(system=system, index=index or "No equity", outcome=outcome,
                                 n=len(errors), r2=r2[j], adj_r2=adj[j], p_value=p[j],
                                 equity_fevd_h4=shares[j], root=screen.root_radius(fit)))
            for origin in origins:
                hist = concat.loc[:origin]
                fit = screen.fit_var(hist.to_numpy(), screen.seasonal(hist.index), 1, len(macro))
                dates = pd.period_range(origin + 1, periods=4, freq="Q")
                assert dates[-1] <= CUTOFF
                result = screen.recursive_path(fit.coefficients, fit.y, screen.seasonal(dates), 1)
                result = result[:, len(macro):] @ projection.T
                actual = transformed.loc[dates, list(bank_states)].to_numpy() @ projection.T
                origin_margin = transformed.loc[origin, list(bank_states)].to_numpy() @ projection.T
                for h in (1, 4):
                    t = dates[h-1]
                    for j, outcome in enumerate(outcomes):
                        row = dict(system=system, index=index or "No equity", condition="endogenous",
                                   outcome=outcome, origin=str(origin), target=str(t), h=h,
                                   root=screen.root_radius(fit))
                        forecasts.append({**row, "bridge": "quarterly asset bp", "actual": actual[h-1, j],
                                          "repeat": origin_margin[j], "forecast": result[h-1, j]})
                        if outcome == "PPNR":
                            forecasts.append({**row, "bridge": "USD bn", "actual": b.PPNR.loc[t],
                                              "repeat": b.PPNR.loc[origin],
                                              "forecast": result[h-1, j] * b.Total_assets_pit.loc[origin] / 10000})
    return fits, forecasts


def corrected(records):
    frame = pd.DataFrame(records)
    rows = frame.p_value.notna()
    for method in ("bh", "by"):
        frame.loc[rows, f"q_{method}"] = multipletests(frame.loc[rows, "p_value"], method=f"fdr_{method}")[1]
    return frame


def score(records, interest_side):
    forecasts = pd.DataFrame(records)
    keys = ["system", "condition", "outcome", "bridge", "origin", "h"]
    parents = forecasts.loc[forecasts["index"].eq("No equity"), keys + ["forecast"]].rename(
        columns={"forecast": "parent_forecast"})
    data = forecasts.merge(parents, on=keys, validate="many_to_one")
    data["error"] = data.forecast - data.actual
    for ref in ("parent_forecast", "repeat"):
        data[f"{ref}_error"] = data[ref] - data.actual
    if "ensemble" in data:
        data["ensemble_error"] = data.ensemble - data.actual
    summary, sensitivity = [], []
    ids = ["system", "index", "condition", "outcome", "bridge"]
    for group_name, group in data.groupby(ids):
        identifiers = dict(zip(ids, group_name))
        assert group.origin.nunique() == (20 if interest_side else 26)
        end = [("h1–9", group)] if interest_side else []
        for scope, batch in [("h1", group[group.h.eq(1)]), ("h4", group[group.h.eq(4)]), *end]:
            mse = (batch.error ** 2).mean()
            summary.append({**identifiers, "scope": scope, "n": len(batch),
                            "rmse": np.sqrt(mse), "mae": batch.error.abs().mean(),
                            "r2_vs_parent": 1 - mse / (batch.parent_forecast_error ** 2).mean(),
                            "r2_vs_repeat": 1 - mse / (batch.repeat_error ** 2).mean(),
                            "r2_vs_ensemble": (1 - mse / (batch.ensemble_error**2).mean()
                                               if "ensemble_error" in batch else np.nan),
                            "wins_vs_parent": int((batch.error.abs() < batch.parent_forecast_error.abs()).sum()),
                            "unstable_origins": batch.loc[batch.root.ge(1), "origin"].nunique()})
            if identifiers["index"] in EQUITY:
                for year in batch.target.str[:4].unique():
                    kept = batch[~batch.target.str.startswith(year)]
                    rel = 1 - (kept.error ** 2).sum() / (kept.parent_forecast_error ** 2).sum()
                    sensitivity.append({**identifiers, "scope": scope, "excluded_target_year": year,
                                        "n": len(kept), "r2_vs_parent": rel})
    return data, pd.DataFrame(summary), sensitivity


def run_equity(write, bank, rates, frame, margin, saved, vintages, base_forecasts):
    data, credit = market_data(write)
    for kind, func in [
        ("interest", lambda: interest(data, frame, margin, rates, bank, saved, vintages)),
        ("ppnr", lambda: ppnr(data, credit, frame, bank)),
    ]:
        fits, records = func()
        predictions, scores, leaveouts = score(records, kind == "interest")
        if kind == "interest":
            repeat = predictions[predictions["index"].eq("No equity") & predictions.outcome.eq("NII")]
            core = base_forecasts[base_forecasts.bridge.eq("frozen")].rename(columns={"model": "system"})
            keys = ["system", "condition", "origin", "h"]
            matched = repeat.merge(core[keys + ["forecast_NII"]], on=keys, validate="one_to_one")
            assert len(matched) == len(repeat)
            np.testing.assert_allclose(matched.forecast, matched.forecast_NII, atol=1e-10, rtol=0)
        else:
            old = pd.read_csv(HERE.parent / "var_screen/full_v2/results_single.csv")
            subset = old.loc[old.candidates.isin(["sp500_return_qoq", "nasdaq_return_qoq"])
                             & old.bank_form.eq("level") & old.lags.eq(1)].copy()
            subset["index"] = subset.candidates.map({"sp500_return_qoq": "S&P 500", "nasdaq_return_qoq": "Nasdaq"})
            prior = subset.rename(columns={"target": "outcome", "oos_r2_h1_common": "h1",
                                           "oos_r2_h4_common": "h4"}).melt(
                id_vars=["index", "outcome"], value_vars=["h1", "h4"], var_name="scope",
                value_name="prior_screen_r2_vs_repeat")
            scores = scores.merge(prior, on=["index", "outcome", "scope"], how="left", validate="many_to_one")
            exact = scores.loc[scores.system.ne("PPNR rates and credit") & scores.bridge.eq("quarterly asset bp")
                               & scores.prior_screen_r2_vs_repeat.notna()]
            assert len(exact) == 10
            np.testing.assert_allclose(exact.r2_vs_repeat, exact.prior_screen_r2_vs_repeat, atol=1e-10, rtol=0)
            scores.loc[scores.system.eq("PPNR rates and credit") | scores.bridge.eq("USD bn"),
                       "prior_screen_r2_vs_repeat"] = np.nan
        if kind == "interest":
            interest_scores = scores
        write(f"equity_{kind}_fit", corrected(fits))
        write(f"equity_{kind}_forecasts", predictions)
        write(f"equity_{kind}_scores", scores)
        write(f"equity_{kind}_sensitivity", leaveouts)
    print("DJIA and three equity comparators tested on matched interest and PPNR origins.", flush=True)
    return interest_scores, scores
