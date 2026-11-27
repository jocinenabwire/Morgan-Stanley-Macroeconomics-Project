"""Restricted VAR estimation, forecasts and recursive shock diagnostics."""

from dataclasses import dataclass

import numpy as np
from scipy.stats import f

HORIZONS = (1, 4, 8)
MAX_IRF_LEAD = 8
N_DETERMINISTIC = 4


class FitError(ValueError):
    """The requested regression does not have enough independent information."""


@dataclass
class Fit:
    y: np.ndarray
    deterministic: np.ndarray
    p: int
    n_driver: int
    rows: np.ndarray
    x: np.ndarray
    coefficients: np.ndarray
    residuals: np.ndarray

    @property
    def matrices(self):
        k = self.y.shape[1]
        return self.coefficients[N_DETERMINISTIC:].reshape(self.p, k, k).transpose(0, 2, 1)


def seasonal(quarters):
    q = np.array(quarters.quarter)
    return np.column_stack([np.ones(len(q))] + [q == i for i in (2, 3, 4)]).astype(float)


def lag_columns(k, p, series):
    return [N_DETERMINISTIC + lag*k + j for lag in range(p) for j in series]


def lag_design(y, deterministic, p):
    n = len(y)
    return np.column_stack([deterministic[p:]] + [y[p-lag:n-lag] for lag in range(1, p+1)])


def ols(x, y):
    # Rescale lag predictors to avoid numerical rank choices driven by units.
    center = x.mean(axis=0)
    center[0] = 0
    scale = x.std(axis=0)
    scale[scale == 0] = 1
    coef, _, rank, _ = np.linalg.lstsq((x-center)/scale, y, rcond=1e-10)
    if rank != x.shape[1]:
        raise FitError("rank deficient lag design")
    coef /= scale[:, None]
    coef[0] -= center @ coef
    return coef


def fit_var(y, deterministic, p, n_driver, min_rows=12, rows=None):
    k = y.shape[1]
    x = lag_design(y, deterministic, p)
    if rows is None:
        rows = np.flatnonzero(np.isfinite(y[p:]).all(axis=1) & np.isfinite(x).all(axis=1)) + p
    if len(rows) < max(min_rows, N_DETERMINISTIC + p*k + 5):
        raise FitError("insufficient complete lag rows")
    x = x[rows-p]
    targets = y[rows]
    if not (np.isfinite(x).all() and np.isfinite(targets).all()):
        raise FitError("nonfinite simulated lag rows")
    coefficients = np.zeros((x.shape[1], k))
    if n_driver:
        driver_cols = list(range(N_DETERMINISTIC)) + lag_columns(k, p, range(n_driver))
        coefficients[driver_cols, :n_driver] = ols(x[:, driver_cols], targets[:, :n_driver])
    coefficients[:, n_driver:] = ols(x, targets[:, n_driver:])
    return Fit(y, deterministic, p, n_driver, rows, x, coefficients, targets - x @ coefficients)


def root_radius(fit):
    p, k, _ = fit.matrices.shape
    first = np.hstack(fit.matrices)
    if p > 1:
        first = np.vstack([first, np.eye(p*k)[:(p-1)*k]])
    return float(np.max(np.abs(np.linalg.eigvals(first))))


def recursive_path(coefficients, history, future_deterministic, p):
    states = np.empty((p + len(future_deterministic), coefficients.shape[1]))
    states[:p] = history[-p:]
    for t, det in enumerate(future_deterministic, start=p):
        x = np.concatenate([det, states[t-p:t][::-1].ravel()])
        states[t] = x @ coefficients
    return states[p:]


def forecast(fit, future_deterministic, bank_levels, bank_form, projection):
    y, p, d = fit.y, fit.p, fit.n_driver
    bank = y[:, d:]
    bank_only_x = lag_design(bank, fit.deterministic, p)[fit.rows-p]
    bank_coef = ols(bank_only_x, bank[fit.rows])
    bank_only = recursive_path(bank_coef, bank, future_deterministic, p)
    unrestricted = recursive_path(fit.coefficients, y, future_deterministic, p)[:, d:]
    if bank_form == "change":
        unrestricted = bank_levels[-1] + np.cumsum(unrestricted, axis=0)
        bank_only = bank_levels[-1] + np.cumsum(bank_only, axis=0)
    return unrestricted @ projection.T, bank_only @ projection.T


def equation_stats(fit, projection):
    d, k = fit.n_driver, fit.y.shape[1]
    obs = fit.y[fit.rows, d:] @ projection.T
    full_res = fit.residuals[:, d:] @ projection.T
    sse = (full_res**2).sum(axis=0)
    sst = ((obs - obs.mean(axis=0))**2).sum(axis=0)
    n, width = fit.x.shape
    df = n - width
    r2 = 1 - np.divide(sse, sst, out=np.full_like(sse, np.nan), where=sst > 0)
    results = {"r2": r2, "adj_r2": 1 - (1-r2)*(n-1)/df}
    groups = [("block", range(d))]
    if d > 1:
        groups.extend((f"member_{j+1}", [j]) for j in range(d))
    for label, series in groups:
        removed = lag_columns(k, fit.p, series)
        x = np.delete(fit.x, removed, axis=1)
        restricted_sse = ((obs - x @ ols(x, obs))**2).sum(axis=0)
        q = len(removed)
        statistic = (np.maximum(restricted_sse - sse, 0) / q) / (sse/df)
        results[f"granger_{label}_p"] = f.sf(statistic, q, df)
    return results


def impulse_paths(fit, projection, order=None):
    n, k = fit.residuals.shape
    d = fit.n_driver
    if order is None:
        order = list(range(k))
    sigma = fit.residuals.T @ fit.residuals / n
    factors = np.linalg.cholesky(sigma[np.ix_(order, order)])
    impact = np.empty_like(factors)
    impact[np.ix_(order, order)] = factors
    irfs = np.zeros((MAX_IRF_LEAD + 1, k, k))
    irfs[0] = impact
    matrices = fit.matrices
    for h in range(1, len(irfs)):
        for lag, matrix in enumerate(matrices[:h], start=1):
            irfs[h] += matrix @ irfs[h-lag]
    return projection @ irfs[:, d:, :]


def fevd(irfs, d):
    variance = np.cumsum(irfs**2, axis=0)[np.array(HORIZONS)-1]
    shares = variance / variance.sum(axis=-1, keepdims=True)
    np.testing.assert_allclose(shares.sum(axis=-1), 1, atol=1e-10)
    return np.concatenate((shares[:, :, :d].sum(axis=-1, keepdims=True), shares[:, :, :d]), axis=-1)


def diagnostics(fit, projection, bank_form, reverse=False):
    d = fit.n_driver
    native = impulse_paths(fit, projection)
    level = np.cumsum(native, axis=0) if bank_form == "change" else native
    result = {"native": fevd(native, d), "level": fevd(level, d), "irfs": level}
    if d == 2 and reverse:
        order = [1, 0, *range(2, fit.y.shape[1])]
        reverse_irf = impulse_paths(fit, projection, order)
        if bank_form == "change":
            reverse_irf = np.cumsum(reverse_irf, axis=0)
        reversed_fevd = fevd(reverse_irf, d)
        np.testing.assert_allclose(result["level"][..., 0], reversed_fevd[..., 0], atol=1e-8)
        result["reversed"] = reversed_fevd
    return result


def wild_bootstrap(fit, projection, bank_form, draws, seed):
    rng = np.random.default_rng(seed)
    n = len(fit.rows)
    d = fit.n_driver
    weights = rng.choice((-1.0, 1.0), size=(draws, n, 1))
    innovations = weights * fit.residuals
    simulations = np.broadcast_to(fit.y, (draws, *fit.y.shape)).copy()
    for i, t in enumerate(fit.rows):
        regressors = np.column_stack([
            np.broadcast_to(fit.deterministic[t], (draws, N_DETERMINISTIC)),
            *(simulations[:, t-lag] for lag in range(1, fit.p+1)),
        ])
        predicted = np.einsum("ij,jk->ik", regressors, fit.coefficients)
        simulations[:, t] = predicted + innovations[:, i]
    levels, natives, unstable = [], [], 0
    for y in simulations:
        try:
            simulated = fit_var(y, fit.deterministic, fit.p, d, rows=fit.rows)
            metrics = diagnostics(simulated, projection, bank_form)
            unstable += root_radius(simulated) >= 1
        except (FitError, np.linalg.LinAlgError, AssertionError, FloatingPointError):
            continue
        levels.append(metrics["level"])
        natives.append(metrics["native"])
    result = {"successful": len(levels), "unstable": unstable}
    if len(levels) >= np.ceil(0.8*draws):
        result["level_ci"] = np.quantile(levels, (0.05, 0.95), axis=0)
        result["native_ci"] = (np.quantile(natives, (0.05, 0.95), axis=0)
                               if bank_form == "change" else result["level_ci"])
    return result
