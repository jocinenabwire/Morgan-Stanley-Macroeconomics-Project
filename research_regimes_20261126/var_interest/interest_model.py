"""Block-recursive VAR, conditional VARX, shrinkage and shock accounting."""

from dataclasses import dataclass

import numpy as np
from scipy.stats import f

from interest_data import RATES


@dataclass(frozen=True)
class Spec:
    balances: tuple
    bank: tuple
    mode: str
    lag: int = 1
    prior: float = 0.0
    margin: str = "change"
    denominator: str = "average"
    afs: bool = False
    variant: str = "main"
    market: str = ""

    @property
    def states(self):
        return ((RATES if self.mode == "endog" else ()) + ((self.market,) if self.market else ())
                + self.balances + self.bank)

    @property
    def name(self):
        family = "BVAR" if self.prior else "VAR"
        if self.mode == "exog":
            family += "X"
        label = "full" if self.prior else "+".join(self.balances) or "rates_only"
        return f"{family}:{label}:{'joint' if len(self.bank) == 2 else 'direct'}:{self.variant}"

    @property
    def outputs(self):
        return ("II", "IE", "NII") if len(self.bank) == 2 else ("NII",)

    @property
    def projection(self):
        p = np.zeros((len(self.states), len(self.outputs)))
        if len(self.bank) == 2:
            p[-2:] = [[1, 0, 1], [0, 1, -1]]
        else:
            p[-1] = 1
        return p


@dataclass
class Fit:
    spec: Spec
    coef: np.ndarray
    residual: np.ndarray
    x: np.ndarray
    y: np.ndarray
    eff_df: float

    @property
    def matrices(self):
        k = len(self.spec.states)
        return self.coef[4: 4 + k * self.spec.lag].reshape(self.spec.lag, k, k).transpose(0, 2, 1)

    @property
    def root(self):
        p, k, _ = self.matrices.shape
        companions = np.hstack(self.matrices)
        if p > 1:
            companions = np.vstack([companions, np.eye(p * k)[: (p - 1) * k]])
        return np.abs(np.linalg.eigvals(companions)).max()

    def impact(self, order="baseline"):
        s = self.spec
        named = list(s.states)
        rate_order = ("slope", "basis", "short") if order == "alternate" else RATES
        rate_block = list(rate_order) if s.mode == "endog" else []
        if s.market:
            rate_block.append(s.market)
        balance = list(s.balances)
        bank = list(s.bank)
        if order == "alternate":
            ordering = rate_block + bank[::-1] + balance
        elif order == "funding_first" and "deposits" in balance:
            ordering = rate_block + ["deposits"] + [x for x in balance if x != "deposits"] + bank
        else:
            ordering = rate_block + balance + bank
        perm = [named.index(i) for i in ordering]
        permuted = np.ix_(perm, perm)
        covariance = np.einsum("ni,nj->ij", self.residual, self.residual) / len(self.residual)
        out = np.zeros_like(covariance)
        out[permuted] = np.linalg.cholesky(covariance[permuted])
        return out


def seasonal(index):
    q = np.asarray(index.quarter)
    return np.column_stack([np.ones(len(q)), *[q == number for number in (2, 3, 4)]])


def design(y, d, z, p):
    n = len(y)
    columns = [d[p:], *[y[p - lag:n - lag] for lag in range(1, p + 1)]]
    if z is not None:
        columns.extend(z[p - lag:n - lag] for lag in range(p + 1))
    return np.column_stack(columns)


def estimator(x, y, penalty, mean):
    center_x = x.mean(axis=0)
    center_x[0] = 0
    scale_x = x.std(axis=0)
    if np.any(scale_x[1:] == 0):
        raise ValueError("Constant predictor inside estimation window")
    scale_x[0] = 1
    normalized_x = (x - center_x) / scale_x
    if penalty is None:
        beta, _, rank, _ = np.linalg.lstsq(normalized_x, y, rcond=1e-10)
        if rank != x.shape[1]:
            raise ValueError("Rank-deficient OLS design")
        edf = rank
    else:
        center_y, scale_y = y.mean(axis=0), y.std(axis=0)
        if np.any(scale_y == 0):
            raise ValueError("Constant modeled series inside estimation window")
        gram = np.einsum("ni,nj->ij", normalized_x, normalized_x)
        precision = gram + np.diag(penalty)
        normalized_mean = mean * scale_x[:, None] / scale_y
        beta = np.linalg.solve(precision, np.einsum("ni,nj->ij", normalized_x, (y - center_y) / scale_y)
                               + penalty[:, None] * normalized_mean) * scale_y
        beta[0] += center_y
        edf = np.trace(np.linalg.solve(precision, gram))
    beta /= scale_x[:, None]
    beta[0] -= center_x @ beta
    return beta, float(edf)


def fit_system(spec, y, d, z):
    p, k = spec.lag, len(spec.states)
    x, actual = design(y, d, z, p), y[p:]
    if not np.isfinite(x).all() or not np.isfinite(actual).all():
        raise ValueError(f"Missing values for {spec.name}")
    if not spec.prior and len(x) <= x.shape[1] + 4:
        raise ValueError(f"Insufficient degrees of freedom for {spec.name}")
    penalties = None
    means = np.zeros((x.shape[1], k))
    if spec.prior:
        penalties = np.r_[np.zeros(4), np.repeat(np.arange(1, p + 1) ** 2, k)]
        if z is not None:
            penalties = np.r_[penalties, np.repeat(np.maximum(1, np.arange(p + 1)) ** 2, len(RATES))]
        penalties /= spec.prior ** 2
        if spec.margin == "level":
            for name in spec.bank:
                j = spec.states.index(name)
                means[4 + j, j] = 0.8

    count_rates = len(RATES) if spec.mode == "endog" else 0
    coefficients = np.zeros_like(means)
    if count_rates:
        cols = np.r_[np.arange(4),
                     np.concatenate([np.arange(4 + lag * k, 4 + lag * k + count_rates)
                                     for lag in range(p)])]
        coefficients[cols, :count_rates], _ = estimator(
            x[:, cols], actual[:, :count_rates],
            None if penalties is None else penalties[cols], means[cols, :count_rates])
    first_unrestricted = count_rates
    if spec.market:
        j = count_rates
        cols = np.r_[np.arange(4), [4 + lag * k + j for lag in range(p)]]
        estimate, _ = estimator(x[:, cols], actual[:, [j]],
                                None if penalties is None else penalties[cols], means[cols, j:j+1])
        coefficients[cols, j] = estimate[:, 0]
        first_unrestricted += 1
    coefficients[:, first_unrestricted:], edf = estimator(
        x, actual[:, first_unrestricted:], penalties, means[:, first_unrestricted:])
    return Fit(spec, coefficients, actual - np.einsum("ni,ij->nj", x, coefficients), x, actual, edf)


def predict(fit, y, future_d, past_z=None, future_z=None, innovations=None):
    p, k = fit.spec.lag, len(fit.spec.states)
    history = np.vstack([y[-p:], np.zeros((len(future_d), k))])
    z = None if past_z is None else np.vstack([past_z[-p:], future_z])
    for h, d in enumerate(future_d, start=p):
        row = np.concatenate([d, history[h - p:h][::-1].ravel(),
                              [] if z is None else z[h - p:h + 1][::-1].ravel()])
        history[h] = row @ fit.coef
        if innovations is not None:
            history[h] += innovations[h - p]
    return history[p:]


def levels(path, spec, start=None):
    response = path @ spec.projection
    if spec.margin == "change":
        response = response.cumsum(axis=0)
        if start is not None:
            response += start
    return response


def arrays(spec, frame):
    y = frame[list(spec.states)].to_numpy()
    d = seasonal(frame.index)
    z = frame[list(RATES)].to_numpy() if spec.mode == "exog" else None
    return y, d, z


def equation_stats(fit):
    spec = fit.spec
    projected = fit.y @ spec.projection
    resid = fit.residual @ spec.projection
    n, width = fit.x.shape
    sse = np.sum(resid ** 2, axis=0)
    sst = np.sum((projected - projected.mean(axis=0)) ** 2, axis=0)
    r2 = 1 - sse / sst
    adjusted = 1 - (1 - r2) * (n - 1) / (n - fit.eff_df)
    yield from (dict(outcome=o, n=n, r2=r, adj_r2=a, effective_df=fit.eff_df)
                for o, r, a in zip(spec.outputs, r2, adjusted))


def tests(fit):
    s = fit.spec
    if s.prior or s.variant != "main":
        return
    k = len(s.states)
    y = fit.y @ s.projection
    sse = np.sum((fit.residual @ s.projection) ** 2, axis=0)
    if s.balances:
        n_rate = len(RATES) if s.mode == "endog" else 0
        cols = [4 + lag * k + i for lag in range(s.lag)
                for i in range(n_rate, n_rate + len(s.balances))]
        family = "balance_lags"
    else:
        cols = ([4 + lag * k + i for lag in range(s.lag) for i in range(len(RATES))]
                if s.mode == "endog" else list(range(4 + s.lag * k, fit.x.shape[1])))
        family = "rate_anchor"
    x = np.delete(fit.x, cols, axis=1)
    restricted, _ = estimator(x, y, None, None)
    sse0 = np.sum((y - np.einsum("ni,ij->nj", x, restricted)) ** 2, axis=0)
    n_df = fit.x.shape[0] - fit.x.shape[1]
    statistic = (np.maximum(sse0 - sse, 0) / len(cols)) / (sse / n_df)
    yield from (dict(outcome=o, family=family, F=f_stat, restrictions=len(cols), residual_df=n_df,
                     p_value=p) for o, f_stat, p in zip(s.outputs, statistic, f.sf(statistic, len(cols), n_df)))


def moving_average(fit, impact, horizon):
    k = len(fit.spec.states)
    paths = np.zeros((horizon, k, k))
    paths[0] = impact
    matrices = fit.matrices
    for h in range(1, horizon):
        for lag, a in enumerate(matrices[:h], 1):
            paths[h] += np.einsum("ij,jk->ik", a, paths[h - lag])
    return paths


def response_metrics(fit, order="baseline", horizon=9):
    s = fit.spec
    impact = fit.impact(order)
    paths = moving_average(fit, impact, horizon)
    responses = s.projection.T @ paths
    if s.margin == "change":
        responses = responses.cumsum(axis=0)
    horizons = np.array([1, 4, 8])
    variances = np.cumsum(responses ** 2, axis=0)[horizons - 1]
    fevd = variances / variances.sum(axis=-1, keepdims=True)
    np.testing.assert_allclose(fevd.sum(axis=-1), 1)
    groups = {"rates": [i for i, n in enumerate(s.states) if n in RATES],
              "balance": [i for i, n in enumerate(s.states) if n in s.balances],
              "bank": [i for i, n in enumerate(s.states) if n in s.bank]}
    group_shares = np.stack([fevd[..., indexes].sum(axis=-1) for indexes in groups.values()], axis=-1)
    normalized = {}
    movements = {}
    units = {"short": 1, "slope": 1, "basis": 0.1, "deposits": 1}
    for shock, size in units.items():
        if shock in s.states:
            j = s.states.index(shock)
            normalizer = size / impact[j, j]
            normalized[shock] = responses[..., j] * normalizer
            movements[shock] = impact[:, j] * normalizer

    if s.mode == "exog":
        p = s.lag
        for shock in RATES:
            path = np.zeros((horizon, len(RATES)))
            path[0, RATES.index(shock)] = units[shock]
            d = np.zeros((horizon, 4))
            simulated = predict(fit, np.zeros((p, len(s.states))), d, np.zeros((p, len(RATES))), path)
            normalized[shock] = levels(simulated, s)
            movements[shock] = path[0]
    return normalized, movements, fevd, group_shares


def bootstrap(fit, y, d, z, draws=399, seed=20261127):
    rng = np.random.default_rng(seed)
    s = fit.spec
    p = s.lag
    response_draws = []
    fevd_draws = []
    unstable = 0
    for _ in range(draws):
        innovation = fit.residual * rng.choice([-1, 1], size=(len(fit.residual), 1))
        simulated = predict(fit, y[:p], d[p:], None if z is None else z[:p],
                            None if z is None else z[p:], innovation)
        try:
            sampled = fit_system(s, np.vstack([y[:p], simulated]), d, z)
            responses, _, _, group = response_metrics(sampled)
        except (ValueError, np.linalg.LinAlgError):
            continue
        unstable += sampled.root >= 1
        response_draws.append(responses)
        fevd_draws.append(group)
    if len(fevd_draws) < 0.8 * draws:
        raise ValueError(f"Insufficient bootstrap fits: {s.name}")
    bands = {shock: np.quantile([draw[shock] for draw in response_draws], [.025, .975], axis=0)
             for shock in response_draws[0]}
    return bands, np.quantile(fevd_draws, [.025, .975], axis=0), len(fevd_draws), unstable


def historical(fit, frame, margin_levels, first, last, order):
    s = fit.spec
    p = s.lag
    index = frame.loc[first:last].index
    window = frame.loc[first - p:last]
    y, d, z = arrays(s, window)
    baseline_path = predict(fit, y[:p], d[p:], None if z is None else z[:p],
                            None if z is None else np.zeros_like(z[p:]))
    conditional_path = baseline_path if z is None else predict(fit, y[:p], d[p:], z[:p], z[p:])
    residual = y[p:] - np.einsum("ni,ij->nj", design(y, d, z, p), fit.coef)
    impact = fit.impact(order)
    shocks = np.linalg.solve(impact, residual.T).T
    responses = moving_average(fit, impact, len(index))
    contributions = np.zeros_like(responses)
    for t in range(len(index)):
        for j in range(t + 1):
            contributions[t] += responses[t - j] * shocks[j][None, :]
    contributions = s.projection.T @ contributions
    if s.margin == "change":
        contributions = contributions.cumsum(axis=0)
    start = margin_levels.loc[first - 1, list(s.outputs)].to_numpy()
    baseline = levels(baseline_path, s, start)
    conditional = levels(conditional_path, s, start)
    realized = margin_levels.loc[index, list(s.outputs)].to_numpy()
    np.testing.assert_allclose(realized, conditional + contributions.sum(axis=-1), atol=1e-8)
    return index, realized, baseline, conditional, contributions
