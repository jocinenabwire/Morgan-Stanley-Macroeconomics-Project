"""Fit the three prespecified block-exogenous VARX systems and export decompositions."""
from dataclasses import dataclass
import hashlib
from itertools import product
from pathlib import Path
import platform

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
DIAG = ROOT / "research_diagnosis_20261126"
FRED = DIAG / "data_public"
ARCHIVE = ROOT / "research_drivers_20261126/haiku_episode_angle/data_public"
FILES = {
    "train": ROOT / "data_splits/train_y9c_outcomes_2009Q1_2024Q2.csv",
    "spent": ROOT / "data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv",
    "lines": DIAG / "derived/ms_quarterly_lines_2009Q1_2026Q3.csv",
}
MACRO = ("GDP", "Equity", "Credit")
BANK = {"A": ("NIR", "NIE"), "B": ("NNI",), "C": ("A220", "C888")}
EPISODES = {"pandemic": ("2020Q1", "2021Q4"), "spent_test": ("2024Q3", "2026Q3")}
SCALES = ("current_assets", "lagged_assets", "real_dollar")
HORIZONS = (1, 4, 8)
N_BOOT = 1999
CHECKS = {"FEVD total": 0., "FEVD rotation invariance": 0.,
          "HD reconstruction": 0., "HD rotation invariance": 0.,
          "HD zero shock path": 0., "compensation additivity": 0.}

def check(name, left, right, tolerance=1e-9):
    error = float(np.max(np.abs(np.asarray(left) - np.asarray(right))))
    assert error < tolerance, (name, error)
    CHECKS[name] = max(CHECKS.get(name, 0.), error)

def fred_column(path, key):
    frame = pd.read_csv(path, na_values=".", parse_dates=["observation_date"])
    out = frame.set_index("observation_date", verify_integrity=True)[key].sort_index()
    return out

def quarterly(series, method):
    return series.dropna().groupby(series.dropna().index.to_period("Q")).agg(method)

def load_inputs():
    paths = {**FILES}
    series = {}
    for key in ("GDPC1", "NASDAQCOM", "NFCICREDIT", "CPIAUCSL", "BAA10Y", "DGS3MO"):
        paths[key] = (ARCHIVE if key in ("BAA10Y", "DGS3MO") else FRED) / f"{key}.csv"
        series[key] = fred_column(paths[key], key)
    rates = []
    for year in (2024, 2025, 2026):
        paths[f"Treasury_{year}"] = OUT / "data_public" / f"treasury_curve_{year}.csv"
        daily = pd.read_csv(paths[f"Treasury_{year}"])
        daily["Date"] = pd.to_datetime(daily["Date"], format="%m/%d/%Y")
        rates.append(daily.set_index("Date", verify_integrity=True)["3 Mo"])
    treasury = pd.concat(rates, verify_integrity=True).sort_index()
    comparison = pd.concat((series["DGS3MO"].dropna(), treasury.dropna()), join="inner", axis=1)
    delta = comparison.iloc[:, 0] - comparison.iloc[:, 1]
    check("DGS3MO daily overlap", delta, 0)
    assert len(delta) >= 120, len(delta)
    rate = pd.concat((series["DGS3MO"], treasury.loc["2024-07-01":"2026-09-30"]),
                     verify_integrity=True)
    cols = {"Total noninterest income": "NIR", "Total noninterest expense": "NIE",
            "Net interest income": "NII", "PPNR": "PPNR"}
    split = pd.concat([pd.read_csv(FILES[name], parse_dates=["Date"])
                       for name in ("train", "spent")], ignore_index=True)
    split = split.set_index("Date", verify_integrity=True)[list(cols)].rename(columns=cols) / 1e6
    lines = pd.read_csv(FILES["lines"], parse_dates=["Date"]).set_index("Date", verify_integrity=True)
    assert split.index.equals(lines.index)
    check("split vs line extract in USD bn", split, lines[split.columns])
    check("NNI plus NII = PPNR", split.NIR - split.NIE + split.NII, split.PPNR)
    df = split.join(lines[["Total_assets_pit", "Comp_salaries", "NIR_trading_A220",
                           "NIR_IB_advisory_AM_C888"]], validate="one_to_one")
    df = df.rename(columns={"Total_assets_pit": "Assets", "Comp_salaries": "Comp",
                            "NIR_trading_A220": "A220", "NIR_IB_advisory_AM_C888": "C888"})
    expected = pd.period_range("2009Q1", "2026Q3", freq="Q")
    assert df.index.equals(expected.to_timestamp(how="end").normalize())
    df.index = expected
    assert (df.index <= pd.Period("2024Q2")).sum() == 62 and len(df) == 71
    assert (df.Assets > 0).all()
    df["NNI"] = df.NIR - df.NIE
    df["GDP"] = 100 * np.log(quarterly(series["GDPC1"], "last")).diff()
    df["Equity"] = 100 * np.log(quarterly(series["NASDAQCOM"], "last")).diff()
    df["Credit"] = quarterly(series["NFCICREDIT"], "mean")
    df["BAA"] = quarterly(series["BAA10Y"], "mean")
    rate_quarter = quarterly(rate, "mean")
    df["Rate_3m"] = rate_quarter
    df["lagged_rate_change"] = rate_quarter.diff().shift()
    df["CPI"] = quarterly(series["CPIAUCSL"], "mean")
    assert (quarterly(rate, "size").reindex(expected) >= 55).all()
    assert (quarterly(series["NASDAQCOM"], "size").reindex(expected) >= 55).all()
    assert (quarterly(series["NFCICREDIT"], "size").reindex(expected) >= 12).all()
    cpi_count = quarterly(series["CPIAUCSL"], "size").reindex(expected)
    assert cpi_count.loc["2025Q4"] == 2
    assert (cpi_count.drop(pd.Period("2025Q4")) == 3).all()
    assert pd.isna(series["CPIAUCSL"].loc["2025-10-01"])
    assert df.drop(columns="BAA").notna().all().all()
    assert df.BAA.loc[:"2024Q2"].notna().all()
    cpi_2017 = df.loc["2017", "CPI"].mean()
    df["CPI_2017_100"] = 100 * df.CPI / cpi_2017
    df.index.name = "quarter"
    df.to_csv(OUT / "quarterly_inputs.csv")
    pd.DataFrame([{"input": key, "path_relative_to_repo": str(path.relative_to(ROOT)),
                   "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                  for key, path in paths.items()]).to_csv(OUT / "input_manifest.csv", index=False)
    return df, len(delta)

@dataclass(frozen=True)
class Spec:
    system: str
    sample: str = "train"
    lags: int = 1
    scale: str = "current_assets"
    variant: str = "ols"

    def metadata(self):
        return vars(self)

@dataclass
class Fit:
    spec: Spec
    dates: pd.PeriodIndex
    y: np.ndarray
    deterministic: np.ndarray
    rows: np.ndarray
    coef: np.ndarray
    innovations: np.ndarray
    sigma: np.ndarray
    aux: np.ndarray
    aux_residual: np.ndarray

    @property
    def lag_matrices(self):
        return self.coef[self.deterministic.shape[1]:].reshape(
            self.spec.lags, self.y.shape[1], self.y.shape[1]).transpose(0, 2, 1)

    @property
    def root(self):
        a = self.lag_matrices
        k = self.y.shape[1]
        companion = np.vstack((np.concatenate(a, axis=1),
                               np.eye(len(a) * k)[:(len(a) - 1) * k]))
        return float(np.max(np.abs(np.linalg.eigvals(companion))))

def predictors(y, deterministic, p):
    t = len(y)
    return np.column_stack([deterministic[p:]] + [y[p-lag:t-lag] for lag in range(1, p+1)])

def regress(spec, dates, y, d, rows, comp=None):
    p, k, n_d = spec.lags, y.shape[1], d.shape[1]
    x = predictors(y, d, p)
    xt, yt = x[rows-p], y[rows]
    coef = np.zeros((x.shape[1], k))
    widths = [n_d + lag*k + j for lag in range(p) for j in range(k)]
    scale = yt.std(axis=0, ddof=1)
    for eq in range(k):
        included = list(range(n_d)) + [j for j in widths if eq >= 3 or (j-n_d) % k < 3]
        x_eq = xt[:, included]
        b, _, rank, _ = np.linalg.lstsq(x_eq, yt[:, eq], rcond=None)
        assert rank == x_eq.shape[1]
        if spec.variant == "shrinkage":
            # Express Gaussian priors on standardized coefficients in the original units.
            sd_error = np.sqrt(np.mean((yt[:, eq] - x_eq @ b)**2))
            penalty = np.zeros(len(included))
            prior = np.zeros(len(included))
            for i, j in enumerate(included[n_d:], start=n_d):
                lag, idx = divmod(j-n_d, k)
                ratio = scale[eq] / scale[idx]
                sd_prior = ratio * (0.20 if idx == eq else 0.10) / (lag + 1)
                penalty[i] = sd_error / sd_prior
                if lag == 0 and idx == eq and (eq == 2 or eq >= 3):
                    prior[i] = 0.50 * ratio
            b = np.linalg.lstsq(np.vstack((x_eq, np.diag(penalty))),
                                 np.r_[yt[:, eq], penalty * prior], rcond=None)[0]
        coef[included, eq] = b
    innovations = y[p:] - x @ coef
    u = innovations[rows-p]
    sigma = u.T @ u / len(u)
    aux = aux_residual = None
    if comp is not None:
        aux_x = np.column_stack((x, innovations))
        aux, _, rank, _ = np.linalg.lstsq(aux_x[rows-p], comp[rows], rcond=None)
        assert rank == aux_x.shape[1]
        aux_residual = comp[p:] - np.einsum("ij,j->i", aux_x, aux)
        assert np.isfinite(aux_residual).all()
    fit = Fit(spec, dates, y, d, rows, coef, innovations, sigma, aux, aux_residual)
    assert not fit.lag_matrices[:, :3, 3:].any()
    return fit

def fit_spec(df, spec):
    raw = df[list(BANK[spec.system]) + (["Comp"] if spec.system == "A" else [])]
    if spec.scale == "real_dollar":
        bank = raw.div(df.CPI_2017_100 / 100, axis=0).diff()
    else:
        assets = df.Assets.shift(1) if spec.scale == "lagged_assets" else df.Assets
        bank = 10000 * raw.div(assets, axis=0)
    macro = df[list(MACRO)].copy()
    if spec.variant == "baa":
        macro["Credit"] = df.BAA
    panel = macro.join(bank)
    if spec.variant == "baa":
        panel = panel.loc[:"2024Q2"]
    if spec.scale != "current_assets":
        panel = panel.iloc[1:]
    y = panel[list(MACRO + BANK[spec.system])].to_numpy()
    assert np.isfinite(y).all()
    dates = panel.index
    columns = [np.ones(len(dates))] + [(dates.quarter == q).astype(float) for q in (2, 3, 4)]
    if spec.variant != "no_rate":
        columns.append(df.loc[dates, "lagged_rate_change"].to_numpy())
    d = np.column_stack(columns)
    rows = np.arange(spec.lags, len(dates))
    if spec.sample == "train":
        rows = rows[dates[rows] <= pd.Period("2024Q2")]
    if spec.variant == "omit_pandemic":
        excluded = (dates[rows] >= pd.Period("2020Q1")) & (
            dates[rows] <= pd.Period("2021Q4") + spec.lags)
        rows = rows[~excluded]
    comp = panel.Comp.to_numpy() if "Comp" in panel else None
    return regress(spec, dates, y, d, rows, comp)

def orders(k):
    for macro_flip, bank_flip in product((False, True), (False, True)):
        if bank_flip and k == 4:
            continue
        m = list(reversed(range(3))) if macro_flip else list(range(3))
        b = list(reversed(range(3, k))) if bank_flip else list(range(3, k))
        labels = {(False, False): "baseline", (False, True): "bank_reverse",
                  (True, False): "macro_reverse", (True, True): "both_reverse"}
        yield labels[macro_flip, bank_flip], m + b

def impact(sigma, order):
    chol = np.linalg.cholesky(sigma[np.ix_(order, order)])
    p = np.zeros_like(chol)
    p[np.ix_(order, order)] = chol
    check("impact covariance", p @ p.T, sigma)
    assert not p[:3, 3:].any()
    return p

def response(fit, p):
    k = p.shape[0]
    irf = np.zeros((9, k, k))
    irf[0] = p
    lag_matrices = fit.lag_matrices
    for h in range(1, len(irf)):
        for lag, matrix in enumerate(lag_matrices, start=1):
            if h >= lag:
                irf[h] += matrix @ irf[h-lag]
    target = irf[:, 3:]
    if fit.spec.system == "A":
        nni = target[:, 0] - target[:, 1]
        lag_comp = fit.aux[fit.deterministic.shape[1]:-k].reshape(-1, k)
        comp = np.zeros_like(nni)
        comp[0] = fit.aux[-k:] @ p
        for h in range(1, len(irf)):
            for lag, slopes in enumerate(lag_comp, start=1):
                if h >= lag:
                    comp[h] += slopes @ irf[h-lag]
        noncomp = target[:, 1] - comp
        check("compensation additivity", comp + noncomp, target[:, 1])
        target = np.concatenate((target, np.stack((nni, comp, noncomp), axis=1)), axis=1)
    return np.cumsum(target, axis=0) if fit.spec.scale == "real_dollar" else target

def fevd(responses):
    result = np.cumsum(responses**2, axis=0)[np.array(HORIZONS)-1]
    total = result.sum(axis=-1, keepdims=True)
    shares = 100 * result / total
    check("FEVD total", shares.sum(axis=-1), 100)
    return np.concatenate((shares, shares[:, :, :3].sum(axis=2, keepdims=True),
                           shares[:, :, 3:].sum(axis=2, keepdims=True)), axis=2)

def bootstrap(fit, seed):
    spec, p = fit.spec, fit.spec.lags
    rows = fit.rows
    assert np.array_equal(rows, np.arange(p, rows[-1]+1))
    y = fit.y[:rows[-1]+1]
    d = fit.deterministic[:len(y)]
    u = fit.innovations[:len(rows)]
    rng = np.random.default_rng(seed)
    for _ in range(N_BOOT):
        weights = rng.choice((-1., 1.), size=len(rows))
        residual = u * weights[:, None]
        ys = np.empty_like(y)
        ys[:p] = y[:p]
        for t in rows:
            x = np.concatenate([d[t]] + [ys[t-lag] for lag in range(1, p+1)])
            ys[t] = x @ fit.coef + residual[t-p]
        comp = None
        if fit.aux is not None:
            aux_x = np.column_stack((predictors(ys, d, p), residual))
            comp = np.r_[np.full(p, np.nan), np.einsum("ij,j->i", aux_x, fit.aux)
                         + weights * fit.aux_residual[:len(rows)]]
        yield regress(spec, fit.dates[:len(y)], ys, d, rows, comp)

def historical(fit, impact_matrix, start, end):
    k, p = fit.y.shape[1], fit.spec.lags
    # Column zero carries actual initial conditions and deterministic no-rate forcing.
    pieces = np.zeros((end+1, k, k+2))
    pieces[start-p:start, :, 0] = fit.y[start-p:start]
    for t in range(start, end+1):
        for lag, matrix in enumerate(fit.lag_matrices, start=1):
            pieces[t] += matrix @ pieces[t-lag]
        pieces[t, :, 0] += fit.deterministic[t, :4] @ fit.coef[:4]
        if fit.deterministic.shape[1] == 5:
            pieces[t, :, 1] += fit.deterministic[t, 4] * fit.coef[4]
        shocks = np.linalg.solve(impact_matrix, fit.innovations[t-p])
        pieces[t, :, 2:] += impact_matrix * shocks
    sample = pieces[start:]
    check("HD reconstruction", sample.sum(axis=-1), fit.y[start:end+1])
    no_shock = fit.y[:end+1].copy()
    for t in range(start, end+1):
        x = np.concatenate([fit.deterministic[t]] + [no_shock[t-lag] for lag in range(1, p+1)])
        no_shock[t] = x @ fit.coef
    check("HD zero shock path", sample[:, :, :2].sum(axis=-1), no_shock[start:])
    values = sample[:, 3:]
    if fit.spec.system == "A":
        values = np.concatenate((values, (values[:, 0] - values[:, 1])[:, None]), axis=1)
    return np.cumsum(values, axis=0) if fit.spec.scale == "real_dollar" else values

def quantiles(draws, shape):
    if not len(draws):
        return np.full((4, *shape), np.nan)
    return np.quantile(draws, [0.025, 0.05, 0.95, 0.975], axis=0)

def analyze(fit, seed):
    spec = fit.spec
    k = fit.y.shape[1]
    shock_names = list(MACRO + BANK[spec.system])
    hd_targets = list(BANK[spec.system]) + (["NNI"] if spec.system == "A" else [])
    targets = hd_targets + (["Comp", "Other_NIE"] if spec.system == "A" else [])
    configurations = dict(orders(k))
    draws_irf = {order: [] for order in configurations}
    draws_fevd = {order: [] for order in configurations}
    lag_draws = []
    unstable = sum_draws = 0
    if spec.scale == "current_assets" and spec.lags == 1 and spec.variant == "ols":
        for draw in bootstrap(fit, seed):
            sum_draws += 1
            unstable += draw.root >= 1.
            lag_draws.append(draw.coef[draw.deterministic.shape[1]:].ravel())
            for order, positions in configurations.items():
                b_irf = response(draw, impact(draw.sigma, positions))
                draws_irf[order].append(b_irf)
                draws_fevd[order].append(fevd(b_irf))

    irf_rows, fevd_rows, hd_rows, coefficient_rows = [], [], [], []
    sections = {"complete_history": (spec.lags, len(fit.y)-1)}
    for label, (first, last) in EPISODES.items():
        if pd.Period(last) <= fit.dates[-1]:
            sections[label] = (fit.dates.get_loc(first), fit.dates.get_loc(last))
    canonical_fevd = canonical_hd = None
    ci_labels = ("lo95", "lo90", "hi90", "hi95")
    units = "real_2017_usd_bn_level" if spec.scale == "real_dollar" else "bps"
    channel_names = ("base_no_rate", "rate", "GDP", "Equity", "Credit", "bank_1", "bank_2")
    for order, positions in configurations.items():
        meta = {**spec.metadata(), "credit_proxy": "BAA10Y" if spec.variant == "baa" else "NFCICREDIT",
                "order": order, "n_fit": len(fit.rows), "estimate_through": str(fit.dates[fit.rows[-1]])}
        p = impact(fit.sigma, positions)
        impulses = response(fit, p)
        shares = fevd(impulses)
        irf_q = quantiles(draws_irf[order], impulses.shape)
        share_q = quantiles(draws_fevd[order], shares.shape)
        def write_response(rows, values, limits, horizons, names, units):
            for i, j, s in np.ndindex(values.shape):
                rows.append({**meta, "horizon": horizons[i], "target": targets[j], "shock": names[s],
                             "unit": units, "estimate": values[i, j, s],
                             **dict(zip(ci_labels, limits[:, i, j, s]))})
        write_response(irf_rows, impulses, irf_q, range(9), shock_names, units)
        write_response(fevd_rows, shares, share_q, HORIZONS,
                       shock_names + ["Macro_total", "Firm_total"], "percent")
        by_section = {}
        for label, (start, end) in sections.items():
            hd = historical(fit, p, start, end)
            actual = fit.y[start:end+1, 3:]
            if spec.system == "A":
                actual = np.column_stack((actual, actual[:, 0] - actual[:, 1]))
            if spec.scale == "real_dollar":
                actual = np.cumsum(actual, axis=0)
            check("HD displayed actual", actual, hd.sum(axis=-1))
            baseline = hd[:, :, :2].sum(axis=-1)
            by_section[label] = np.stack((hd[:, :, 2:5].sum(axis=-1),
                                          hd[:, :, 5:].sum(axis=-1)), axis=-1)
            if k == 4:
                hd = np.pad(hd, ((0, 0), (0, 0), (0, 1)))
            for i, j in np.ndindex(actual.shape):
                hd_rows.append({**meta, "window": label, "quarter": str(fit.dates[start+i]),
                                "target": hd_targets[j], "unit": units,
                                "bank_1_name": shock_names[3], "bank_2_name": shock_names[4] if k == 5 else "",
                                "actual": actual[i, j], "baseline": baseline[i, j],
                                **dict(zip(channel_names, hd[i, j])),
                                "macro_total": by_section[label][i, j, 0],
                                "firm_total": by_section[label][i, j, 1],
                                "deviation": actual[i, j] - baseline[i, j]})
        if canonical_fevd is None:
            canonical_fevd, canonical_hd = shares, by_section
        else:
            check("FEVD rotation invariance", shares[:, :, -2:], canonical_fevd[:, :, -2:])
            for label in sections:
                check("HD rotation invariance", by_section[label], canonical_hd[label])
    lags = fit.coef[fit.deterministic.shape[1]:].ravel()
    lag_q = quantiles(lag_draws, lags.shape)
    for i, (lag, source, outcome) in enumerate(np.ndindex(spec.lags, k, k)):
        if outcome < 3 and source >= 3:
            continue
        coefficient_rows.append({**spec.metadata(), "lag": lag+1, "predictor": shock_names[source],
                                 "outcome": shock_names[outcome], "estimate": lags[i],
                                 **dict(zip(ci_labels, lag_q[:, i]))})
    fit_u = fit.innovations[fit.rows-spec.lags]
    keep = np.diff(fit.rows) == 1
    diagnostics = {**spec.metadata(), "n_fit": len(fit.rows), "root_radius": fit.root,
                   "bootstrap_draws": sum_draws, "bootstrap_root_ge_one": unstable,
                   **{f"lag1_resid_corr_{key}": np.corrcoef(fit_u[:-1, i][keep], fit_u[1:, i][keep])[0, 1]
                      for i, key in enumerate(shock_names)}}
    return irf_rows, fevd_rows, hd_rows, coefficient_rows, [diagnostics]

def main():
    df, overlap = load_inputs()
    specs = [Spec(*args) for args in product(BANK, ("train", "full"), (1, 2), SCALES)]
    specs += [Spec(system, variant=variant) for system, variant in product(
        BANK, ("no_rate", "omit_pandemic", "shrinkage", "baa"))]
    outputs = [[] for _ in range(5)]
    for i, spec in enumerate(specs):
        print(spec, flush=True)
        results = analyze(fit_spec(df, spec), seed=18621+i)
        for output, result in zip(outputs, results):
            output.extend(result)
    for filename, rows in zip(("irf_estimates", "fevd", "historical_decomposition",
                               "lag_coefficients", "fit_diagnostics"), outputs):
        pd.DataFrame(rows).to_csv(OUT / f"{filename}.csv", index=False, float_format="%.12g")

    actual = df.loc[["2024Q2", "2026Q3"], ["Assets", "NIR", "NIE", "NNI"]]
    amounts = actual[["NIR", "NIE", "NNI"]]
    ratios = amounts.div(actual.Assets, axis=0)
    asset_effect = ratios.mean() * actual.Assets.diff().iloc[-1]
    ratio_effect = ratios.diff().iloc[-1] * actual.Assets.mean()
    check("dollar scale bridge", asset_effect + ratio_effect, amounts.diff().iloc[-1])
    bridge = pd.DataFrame({"actual_2024Q2_usd_bn": amounts.iloc[0],
                           "actual_2026Q3_usd_bn": amounts.iloc[-1],
                           "change_usd_bn": amounts.diff().iloc[-1],
                           "assets_effect_usd_bn": asset_effect, "ratio_effect_usd_bn": ratio_effect})
    bridge.to_csv(OUT / "scale_bridge.csv")
    with (OUT / "validation.txt").open("w") as file:
        print(f"Python {platform.python_version()}, numpy {np.__version__}, pandas {pd.__version__}",
              file=file)
        print(f"Treasury/FRED overlapping, equal nonmissing daily values: {overlap}", file=file)
        print(f"Specification count: {len(specs)} (three endogenous layouts)", file=file)
        for label, error in CHECKS.items():
            print(f"{label} max absolute difference: {error:.3g}", file=file)

if __name__ == "__main__":
    main()
