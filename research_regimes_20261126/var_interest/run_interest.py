#!/usr/bin/env python3
"""Run the interest VAR experiment from reconciled inputs to CSVs and figures."""

import hashlib
import os
import sys
import warnings
from dataclasses import asdict, replace

from interest_data import (
    HERE, ROOT, CUTOFF, RATES, BALANCE, GROSS, PAIRS, EPISODES, INPUTS,
    load_bank, load_rates, make_data, benchmarks, spf_levels, rate_path,
)

# Keep backend artifacts inside the requested output folder.
os.environ["MPLCONFIGDIR"] = str(HERE / ".mpl")
os.environ["MPLBACKEND"] = "Agg"
sys.dont_write_bytecode = True

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests
from statsmodels.tsa.stattools import adfuller, kpss
from statsmodels.tools.sm_exceptions import InterpolationWarning

from interest_model import (
    Spec, arrays, bootstrap, equation_stats, fit_system, historical, levels, predict,
    response_metrics, seasonal, tests, moving_average,
)

SCORES = HERE / "results"
FIGURES = HERE / "figures"
DRAW_HORIZONS = (1, 4, 8)
DEPOSIT = ("deposits",)
VERSION = "main"


def write(name, rows, index=False):
    table = rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    table.to_csv(SCORES / f"{name}.csv", index=index, float_format="%.12g")
    return table


def specifications():
    for mode in ("endog", "exog"):
        for bs in [(), *[(name,) for name in BALANCE], *PAIRS]:
            for bank in [("NII",), GROSS]:
                yield Spec(bs, bank, mode)
        full = Spec(BALANCE, GROSS, mode, prior=.30)
        yield full
        for label, changes in [
            ("tight", dict(prior=.15)), ("loose", dict(prior=.60)),
            ("lag2", dict(lag=2)), ("levels", dict(margin="level")),
            ("lagged_assets", dict(denominator="lagged")),
            ("end_assets", dict(denominator="quarter_end")), ("afs_only", dict(afs=True)),
        ]:
            yield replace(full, variant=label, **changes)
        anchor = Spec(DEPOSIT, GROSS, mode)
        yield replace(anchor, variant="lag2", lag=2)
        yield replace(anchor, variant="levels", margin="level")


def headline(spec):
    return spec.variant == VERSION and spec.bank == GROSS and (spec.prior or spec.balances == DEPOSIT)


def in_sample(spec, fit, fitted_frame, margin_levels):
    output = list(equation_stats(fit))
    y = fit.y @ spec.projection
    fitted = (fit.y - fit.residual) @ spec.projection
    if spec.margin == "change":
        last_observed = margin_levels[list(spec.outputs)].shift().loc[fitted_frame.index[spec.lag:]].to_numpy()
        y = y + last_observed
        fitted = fitted + last_observed
    level_r2 = 1 - ((y - fitted) ** 2).sum(axis=0) / ((y - y.mean(axis=0)) ** 2).sum(axis=0)
    for row, level in zip(output, level_r2):
        n = row["n"]
        row.update(model=spec.name, root=fit.root, first_target=str(fitted_frame.index[spec.lag]),
                   last_target=str(fitted_frame.index[-1]), margin_form=spec.margin,
                   conditional_level_r2=level,
                   conditional_level_adj_r2=1 - (1 - level) * (n - 1) / (n - fit.eff_df))
    return output


def shock_output(fit, bands=None, group_bands=None):
    spec = fit.spec
    irf_rows, fevd_rows, movement_rows = [], [], []
    for order in ("baseline", "alternate", "funding_first"):
        if order == "funding_first" and len(spec.balances) <= 1:
            continue
        irfs, movements, shares, groups = response_metrics(fit, order)
        for shock, path in irfs.items():
            external = spec.mode == "exog" and shock in RATES
            names = RATES if external else spec.states
            moving = dict(zip(names, movements[shock]))
            movement_rows.append(dict(
                model=spec.name, order=order, shock=shock, short_pp=moving.get("short", 0),
                ten_year_pp=moving.get("short", 0) + moving.get("slope", 0),
                fed_funds_pp=moving.get("short", 0) + moving.get("basis", 0),
                slope_pp=moving.get("slope", 0), deposit_share_pp=moving.get("deposits", np.nan),
                effect_type="path" if external else "innovation"))
            for h in range(len(path)):
                for j, outcome in enumerate(spec.outputs):
                    ci = bands[shock][:, h, j] if bands and order == "baseline" else (np.nan, np.nan)
                    irf_rows.append(dict(model=spec.name, order=order, outcome=outcome, shock=shock,
                                         lead=h, response_bp=path[h, j], lo95=ci[0], hi95=ci[1],
                                         effect_type="path" if external else "innovation"))
        for i, horizon in enumerate(DRAW_HORIZONS):
            for j, outcome in enumerate(spec.outputs):
                for group, share in zip(spec.states, shares[i, j]):
                    fevd_rows.append(dict(model=spec.name, order=order, outcome=outcome, horizon=horizon,
                                          shock=group, share=share, type="individual"))
                for k, group in enumerate(("rates", "balance", "bank")):
                    ci = group_bands[:, i, j, k] if group_bands is not None and order == "baseline" else (np.nan, np.nan)
                    fevd_rows.append(dict(model=spec.name, order=order, outcome=outcome, horizon=horizon,
                                          shock=group, share=groups[i, j, k], lo95=ci[0],
                                          hi95=ci[1], type="block"))
    return irf_rows, fevd_rows, movement_rows


def rate_irf_rows(fit):
    spec = fit.spec
    for order in ("baseline", "alternate"):
        if spec.mode != "endog":
            continue
        impact = fit.impact(order)
        paths = moving_average(fit, impact, 9).cumsum(axis=0)
        for shock in ("short", "slope"):
            i = spec.states.index(shock)
            coordinate_path = paths[:, :len(RATES), i] / impact[i, i]
            short, slope, basis = coordinate_path.T
            for h in range(len(paths)):
                yield dict(model=spec.name, order=order, shock=shock, lead=h,
                           short_bp=100 * short[h], ten_year_bp=100 * (short + slope)[h],
                           fed_funds_bp=100 * (short + basis)[h], slope_bp=100 * slope[h])


def historical_rows(fit, frame, margin_levels, order="baseline"):
    spec = fit.spec
    for episode, (first, last) in EPISODES.items():
        date, actual, baseline, conditional, contributions = historical(
            fit, frame, margin_levels, pd.Period(first), pd.Period(last), order)
        for t, quarter in enumerate(date):
            for j, outcome in enumerate(spec.outputs):
                row = dict(model=spec.name, order=order, episode=episode, quarter=str(quarter), outcome=outcome,
                           actual_bp=actual[t, j], baseline_bp=baseline[t, j],
                           actual_less_baseline_bp=actual[t, j] - baseline[t, j])
                pieces = dict(zip(spec.states, contributions[t, j]))
                row.update({f"shock_{key}": value for key, value in pieces.items()})
                row["rate_effect"] = (sum(pieces.get(x, 0) for x in RATES)
                                      + conditional[t, j] - baseline[t, j])
                row["balance_effect"] = sum(pieces[n] for n in spec.balances)
                row["bank_effect"] = sum(pieces[n] for n in spec.bank)
                np.testing.assert_allclose(row["actual_less_baseline_bp"],
                                           row["rate_effect"] + row["balance_effect"] + row["bank_effect"],
                                           atol=1e-8)
                yield row


def episode_evidence(bank, levels_table):
    data = bank.join(levels_table[["short", "long", "slope", "fed_funds"]]).copy()
    denominator = (data.total_assets + data.total_assets.shift()) / 2
    data = data.join(levels_table[["II", "IE"]].rename(columns={"II": "II_margin", "IE": "IE_margin"}))
    data["NII_margin"] = data.II_margin - data.IE_margin
    data["deposits_share_pct"] = levels_table.deposits
    data["wholesale_expense"] = data.ie_fed_funds_repo + data.ie_other_borrowed + data.ie_sub_debt
    result = []
    for label, (first, last) in EPISODES.items():
        start, end = pd.Period(first) - 1, pd.Period(last)
        a, b = data.loc[start], data.loc[end]
        for column in data:
            margin_name = column.startswith(("ii_", "ie_")) or column in ("wholesale_expense",)
            result.append(dict(episode=label, start=str(start), end=str(end), series=column,
                               start_value=a[column], end_value=b[column], change=b[column] - a[column],
                               change_in_annualized_asset_bp=(
                                   40000 * (b[column] / denominator[end] - a[column] / denominator[start])
                                   if margin_name else np.nan)))
    return result


def endpoint_bridge(bank):
    exposures = {
        "NII": ("NII", bank.total_assets),
        "reported deposit interest expense": ("ie_deposit_reported",
                                              bank.dep_int_bearing_domestic + bank.dep_int_bearing_foreign),
        "trading asset interest income": ("ii_trading_assets", bank.trading_assets_bs),
    }
    for label, (first, last) in EPISODES.items():
        dates = [pd.Period(first) - 1, pd.Period(last)]
        for outcome, (column, stock) in exposures.items():
            balances = ((stock + stock.shift()) / 2).loc[dates].to_numpy()
            flows = bank.loc[dates, column].to_numpy()
            if not np.isfinite(flows).all():
                continue
            rates = flows / balances
            size_effect = np.diff(balances).item() * rates.mean()
            rate_effect = np.diff(rates).item() * balances.mean()
            np.testing.assert_allclose(size_effect + rate_effect, np.diff(flows).item(), atol=1e-10)
            yield dict(episode=label, outcome=outcome, first=str(dates[0]), last=str(dates[1]),
                       flow_change_bn=np.diff(flows).item(), balance_effect_bn=size_effect,
                       implied_rate_effect_bn=rate_effect, start_avg_balance_bn=balances[0],
                       end_avg_balance_bn=balances[1], start_implied_annual_pct=400 * rates[0],
                       end_implied_annual_pct=400 * rates[1])


def dollars(path, spec, y_path, asset_history, origin):
    assets = asset_history.loc[origin]
    frozen = path * assets / 40000
    result = {"frozen": frozen}
    if "asset_growth" in spec.states:
        forecast_assets = assets * np.exp(np.cumsum(y_path[:, spec.states.index("asset_growth")]) / 100)
        lag = np.r_[assets, forecast_assets[:-1]]
        denominator = {"average": (lag + forecast_assets) / 2, "quarter_end": forecast_assets,
                       "lagged": lag}[spec.denominator]
        result["projected"] = path * denominator[:, None] / 40000
    return result


def roll(spec, frame, margin_levels, rates, bank, saved, vintages, fc_rows, rate_rows, root_rows):
    conditions = ("endogenous",) if spec.mode == "endog" else ("flat", "spf")
    for origin in saved.index.get_level_values(0).unique():
        hmax = int(saved.loc[origin].index.max())
        future = pd.period_range(origin + 1, periods=hmax, freq="Q")
        assert future[-1] <= CUTOFF
        window = frame.loc[:origin].tail(32)
        assert len(window) == 32 and window.index.max() == origin
        y, d, z = arrays(spec, window)
        fit = fit_system(spec, y, d, z)
        root_rows.append(dict(model=spec.name, origin=str(origin), first_row=str(window.index.min()),
                              effective_df=fit.eff_df, root=fit.root))
        start = margin_levels.loc[origin, list(spec.outputs)].to_numpy()
        targets = bank.loc[future, ["tot_int_income", "tot_int_expense", "NII"]].to_numpy()
        origin_gross = bank.loc[origin, ["tot_int_income", "tot_int_expense"]].to_numpy()
        for condition in conditions:
            step = (rate_path(origin, rates, vintages, condition, hmax)
                    if spec.mode == "exog" else None)
            path = predict(fit, y, seasonal(future), z, step)
            margin_path = levels(path, spec, start)
            if spec.mode == "endog":
                step = path[:, :len(RATES)]
            observed = rates.loc[origin, list(RATES)].to_numpy()
            rate_predictions = observed + step.cumsum(axis=0)
            if headline(spec) or (spec.variant == VERSION and not spec.balances and spec.bank == GROSS):
                for horizon, quarter in enumerate(future, 1):
                    for rate, weights in [("short", [1, 0, 0]), ("long", [1, 1, 0]),
                                          ("fed_funds", [1, 0, 1]), ("slope", [0, 1, 0])]:
                        rate_rows.append(dict(model=spec.name, condition=condition, origin=str(origin),
                                              target=str(quarter), h=horizon, rate=rate,
                                              forecast=rate_predictions[horizon - 1] @ weights,
                                              repeat=observed @ weights, actual=rates.loc[quarter, rate]))
            for bridge, forecasts in dollars(margin_path, spec, path, bank.total_assets, origin).items():
                for horizon, quarter in enumerate(future, 1):
                    forecast = forecasts[horizon - 1]
                    actual = targets[horizon - 1]
                    comps = forecast[:2] if len(spec.bank) == 2 else [np.nan, np.nan]
                    bench = saved.loc[(origin, horizon)]
                    if len(spec.bank) == 2:
                        np.testing.assert_allclose(comps[0] - comps[1], forecast[-1], atol=1e-10)
                    fc_rows.append(dict(model=spec.name, condition=condition, bridge=bridge, origin=str(origin),
                                        root=fit.root, target=str(quarter), h=horizon, actual_NII=actual[-1], forecast_NII=forecast[-1],
                                        actual_II=actual[0], forecast_II=comps[0], repeat_II=origin_gross[0],
                                        actual_IE=actual[1], forecast_IE=comps[1], repeat_IE=origin_gross[1],
                                        forecast_NII_margin_bp=margin_path[horizon - 1, -1],
                                        actual_NII_margin_bp=margin_levels.loc[quarter, "NII"],
                                        repeat_NII_margin_bp=start[-1], **bench.to_dict()))


def squared(values):
    return np.mean(values ** 2)


def evaluation_block(group, scope, label):
    error = group.forecast_NII - group.actual_NII
    out = dict(scope=scope, excluded=label, cells=len(group), origins=group.origin.nunique(),
               mae=np.mean(np.abs(error)), rmse=np.sqrt(squared(error)), bias=error.mean())
    for name in ("repeat", "damped", "ensemble", "V10"):
        ref = group[name] - group.actual_NII
        out[f"r2_vs_{name}"] = 1 - squared(error) / squared(ref)
        out[f"wins_vs_{name}"] = int((error.abs() < ref.abs()).sum())
        out[f"origin_wins_vs_{name}"] = int((error.abs().groupby(group.origin).mean()
                                           < ref.abs().groupby(group.origin).mean()).sum())
        out[f"ties_vs_{name}"] = int(np.isclose(error.abs(), ref.abs(), atol=1e-12, rtol=0).sum())
    if group.forecast_NII_margin_bp.notna().all():
        error_bp = group.forecast_NII_margin_bp - group.actual_NII_margin_bp
        ref_bp = group.repeat_NII_margin_bp - group.actual_NII_margin_bp
        out["margin_r2_vs_repeat"] = 1 - squared(error_bp) / squared(ref_bp)
    return out


def forecast_scores(fc, small_set):
    output, leaveout = [], []
    for keys, g in fc.groupby(["model", "condition", "bridge"], sort=False):
        model, condition, bridge = keys
        identity = dict(model=model, condition=condition, bridge=bridge)
        assert g.origin.nunique() == 20 and len(g) == 180
        for scope, subset in [("h1", g[g.h.eq(1)]), ("h4", g[g.h.eq(4)]),
                              ("h1–4", g[g.h.le(4)]), ("h1–9", g)]:
            output.append({**identity, **evaluation_block(subset, scope, "")})
            if model in small_set and bridge == "frozen":
                for omit in subset.origin.unique():
                    kept = subset[~subset.origin.eq(omit)]
                    leaveout.append({**identity, **evaluation_block(kept, scope, str(omit))})
                for omit in subset.target.str[:4].unique():
                    kept = subset[~subset.target.str.startswith(omit)]
                    leaveout.append({**identity, **evaluation_block(kept, scope, "target_year=" + omit)})
    return output, leaveout


def offset_stats(a, b):
    gross_total = squared(a) + squared(b)
    offset = 2 * (a * b).mean()
    net = squared(a - b)
    np.testing.assert_allclose(net, gross_total - offset, atol=1e-8)
    return dict(n=len(a), corr=np.corrcoef(a, b)[0, 1], mse_II=squared(a), mse_IE=squared(b),
                twice_cross_product=offset, fraction_gross_offset=offset / gross_total, mse_NII=net)


def gross_offsets(forecasts, fitted_offsets):
    out = list(fitted_offsets)
    for keys, group in forecasts.dropna(subset=["forecast_II"]).groupby(["model", "condition", "bridge"]):
        model, condition, bridge = keys
        for scope, subset in [("h1", group[group.h.eq(1)]), ("h4", group[group.h.eq(4)]),
                              ("h1–9", group)]:
            a = subset.forecast_II - subset.actual_II
            b = subset.forecast_IE - subset.actual_IE
            out.append(dict(model=model, condition=condition, bridge=bridge, scope=scope,
                            units="USD bn", **offset_stats(a, b)))
    group = forecasts[(forecasts.model == "VAR:rates_only:joint:main") & forecasts.bridge.eq("frozen")]
    for scope, subset in [("h1", group[group.h.eq(1)]), ("h4", group[group.h.eq(4)]), ("h1–9", group)]:
        out.append(dict(model="Repeat gross", condition="archived origin", bridge="frozen", scope=scope,
                        units="USD bn", **offset_stats(subset.repeat_II - subset.actual_II,
                                                      subset.repeat_IE - subset.actual_IE)))
    return out


def rate_scores(rate_forecasts):
    data = []
    for keys, g in rate_forecasts.groupby(["model", "condition", "rate", "h"]):
        model, condition, rate, h = keys
        error = g.forecast - g.actual
        data.append(dict(model=model, condition=condition, rate=rate, h=h, n=len(g),
                         mae_pp=error.abs().mean(), r2_vs_repeat=1 - squared(error) / squared(g.repeat - g.actual)))
    return data


def stationarity(frame, original):
    transformed = frame.assign(long=frame.short + frame.slope,
                               fed_funds=frame.short + frame.basis)
    results = []
    for name in [*RATES, "long", "fed_funds", *BALANCE, *GROSS, "NII"]:
        for form in ("level", "transform"):
            source = original if form == "level" and name in original else transformed
            values = source[name].loc[:CUTOFF].dropna()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", InterpolationWarning)
                adf = adfuller(values, maxlag=1, regression="c", autolag=None)
                kps = kpss(values, regression="c", nlags=4)
            results.append(dict(series=name, form="growth" if name == "asset_growth" else form,
                                n=len(values), adf_stat=adf[0], adf_p=adf[1],
                                kpss_stat=kps[0], kpss_p=kps[1], kpss_lag_4=kps[2]))
            if name == "asset_growth":
                break
    return results


def correction(test_rows):
    table = pd.DataFrame(test_rows)
    for _, group in table.groupby("family"):
        for method in ("bh", "by"):
            table.loc[group.index, f"q_{method}"] = multipletests(group.p_value, method=f"fdr_{method}")[1]
    return table.sort_values(["family", "p_value"])


def main():
    SCORES.mkdir(exist_ok=True)
    FIGURES.mkdir(exist_ok=True)
    checks = []
    bank = load_bank(checks)
    rates, database = load_rates(checks)
    saved = benchmarks(bank)
    vintages = spf_levels()
    write("source_checks", checks)
    write("database_coverage", database)
    write("input_manifest", [dict(path=str(p.relative_to(ROOT)),
                                  sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in INPUTS])
    write("quarterly_bank_inputs", bank, index=True)
    write("quarterly_rate_inputs", rates, index=True)
    frame, observed, _ = make_data(bank, rates)
    write("main_transformed_inputs", frame, index=True)
    write("stationarity", stationarity(frame, observed))
    write("episode_bucket_evidence", episode_evidence(bank, observed))
    write("episode_endpoint_bridge", list(endpoint_bridge(bank)))
    print(f"Validated 62 training and 9 descriptive quarters. Empty database series: {(~database.has_values).sum()}.",
          flush=True)

    irfs, fevd, moves, historical_data, fit_rows, test_rows, fc_rows = [], [], [], [], [], [], []
    rate_rows, root_rows, boot_rows, fit_offsets, rate_irfs = [], [], [], [], []
    margin_change = frame.loc[:CUTOFF, list(GROSS)].dropna()
    fit_offsets.append(dict(model="Observed margin changes", scope="training", units="annualized bp",
                            **offset_stats(margin_change.II, margin_change.IE)))
    roster = list(specifications())
    for spec in roster:
        panel, margin_levels, _ = make_data(bank, rates, spec.denominator, spec.margin, spec.afs)
        training = panel.loc[:CUTOFF].dropna()
        y, d, z = arrays(spec, training)
        fit = fit_system(spec, y, d, z)
        assert training.index.max() == CUTOFF
        fit_rows.extend(in_sample(spec, fit, training, margin_levels))
        test_rows.extend(dict(model=spec.name, **row) for row in tests(fit))
        if spec.bank == GROSS:
            r = fit.residual[:, -2:]
            fit_offsets.append(dict(model=spec.name, scope="training residuals", units="annualized bp",
                                    **offset_stats(r[:, 0], r[:, 1])))

        bands = group_bands = None
        if headline(spec):
            bands, group_bands, n, unstable = bootstrap(fit, y, d, z)
            boot_rows.append(dict(model=spec.name, successful=n, unstable=unstable, requested=399))
        new_irfs, new_fevd, new_moves = shock_output(fit, bands, group_bands)
        irfs.extend(new_irfs)
        fevd.extend(new_fevd)
        moves.extend(new_moves)
        # Every main form plus the full-model and deposit sensitivities has the same
        # retrospective decomposition, with the full specification as the main exhibit.
        historical_data.extend(historical_rows(fit, panel, margin_levels))
        if headline(spec):
            historical_data.extend(historical_rows(fit, panel, margin_levels, "alternate"))
            rate_irfs.extend(rate_irf_rows(fit))
        roll(spec, panel, margin_levels, rates, bank, saved, vintages, fc_rows, rate_rows, root_rows)
        print(f"Fitted and rolled {spec.name}", flush=True)

    forecasts = pd.DataFrame(fc_rows)
    base = forecasts[(forecasts.model == "VAR:rates_only:joint:main") & forecasts.bridge.eq("frozen")]
    comparison = [base.assign(model=name, condition="published", forecast_NII=base[name],
                              forecast_II=np.nan, forecast_IE=np.nan, forecast_NII_margin_bp=np.nan)
                  for name in ("repeat", "damped", "ensemble", "V10")]
    forecasts = write("rolling_forecasts", pd.concat([forecasts, *comparison], ignore_index=True))
    main_names = {s.name for s in roster if headline(s)} | {"ensemble", "V10", "damped"}
    scores, leaveout = forecast_scores(forecasts, main_names)
    score_table = write("rolling_scores", scores)
    write("forecast_score_sensitivity", leaveout)
    write("rolling_roots", root_rows)
    write("rate_forecasts", rate_rows)
    write("rate_shock_paths", rate_irfs)
    write("rate_scores", rate_scores(pd.DataFrame(rate_rows)))
    write("gross_offsets", gross_offsets(forecasts, fit_offsets))
    write("model_manifest", [dict(model=s.name, **asdict(s)) for s in roster])
    write("fit_statistics", fit_rows)
    write("predictive_tests", correction(test_rows))
    irf_table = write("irf", irfs)
    fevd_table = write("fevd", fevd)
    write("shock_impact_movements", moves)
    write("bootstrap_diagnostics", boot_rows)
    hist = write("historical_decomposition", historical_data)
    summary_columns = ["actual_less_baseline_bp", "rate_effect", "balance_effect", "bank_effect",
                       *[c for c in hist if c.startswith("shock_")]]
    totals = hist.groupby(["model", "order", "episode", "outcome"])[summary_columns].sum(min_count=1).reset_index()
    write("episode_contributions", totals)
    from equity_check import run_equity
    equity_scores = run_equity(write, bank, rates, frame, observed, saved, vintages, forecasts)
    from plot_interest import make_figures
    make_figures(FIGURES, irf_table, fevd_table, hist, score_table, equity_scores)
    print(f"Completed {len(roster)} models. All historical paths and benchmark identities reconcile.", flush=True)


if __name__ == "__main__":
    main()
