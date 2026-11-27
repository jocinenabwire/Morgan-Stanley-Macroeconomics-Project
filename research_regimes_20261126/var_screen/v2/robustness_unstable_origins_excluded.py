#!/usr/bin/env python3
"""Robustness check, not part of the design: four-quarter rolling R² with unstable origins dropped.

A rolling fit is "unstable" when its companion root radius is >= 1 (the screen retains these forecasts).
For each eligible single driver (primary spec: one lag, levels, h=4, common origins 2017Q1-2023Q2) this
script recomputes the rolling R² (1 - SSE_VAR / SSE_repeat-last) on all origins and on stable origins only.
It validates its recomputation against the stored results before writing anything.

Writes into this folder:
  robustness_unstable_origins_excluded_h4.csv   per run, driver and target
  unstable_origin_timing.csv                     root radius by origin for two leading unemployment drivers
Runs: b = var_screen/full_v2 (final database, same denominator), c = var_screen/v2/lagged_denominator.
"""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
VS = HERE.parent
REPO = VS.parents[1]
sys.path.insert(0, str(VS))
import run_screen as rs          # original, unchanged
import screen_data as sd

spec = importlib.util.spec_from_file_location("run_screen_lagged", str(HERE / "run_screen_lagged.py"))
rl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rl)

DRIVER_DIR = REPO / "research_regimes_20261126/driver_database"
RESULTS = {"b": VS / "full_v2", "c": HERE / "lagged_denominator"}


def per_origin_h4(snapshot, levels, projection, p=1, h=4):
    """Squared errors for the VAR, repeat-last and bank-only forecasts at every common origin."""
    ridx = rs.BANK_CALENDAR.get_indexer(rs.RANK_ORIGINS)
    k = projection.shape[0]
    sse = np.full((len(ridx), k, 3), np.nan)
    unstable = np.zeros(len(ridx), dtype=bool)
    ok = np.zeros(len(ridx), dtype=bool)
    for n, t in enumerate(ridx):
        max_h = min(h, len(levels) - 1 - t)
        if t < p or t < 20 or max_h < h:
            continue
        y = np.column_stack([snapshot[t, :t + 1], levels[:t + 1]])
        if not np.isfinite(y[-p:]).all():
            continue
        try:
            fit = rs.fit_var(y, rs.DETERMINISTIC[:t + 1], p, 1, min_rows=20)
            predicted, bank_only = rs.forecast(fit, rs.DETERMINISTIC[t + 1:t + 1 + max_h], levels[:t + 1], "level", projection)
            unstable[n] = rs.root_radius(fit) >= 1
        except (rs.FitError, np.linalg.LinAlgError):
            continue
        latest = levels[t] @ projection.T
        actual = levels[t + h] @ projection.T
        errors = (np.column_stack([predicted[h - 1], latest, bank_only[h - 1]]) - actual[:, None]) ** 2
        if np.isfinite(errors).all():
            sse[n] = errors
            ok[n] = True
    return sse, unstable, ok


def run(label, bank, drivers, snapshots):
    rows = []
    for _, equations, targets, projection in rs.BANK_BLOCKS:
        levels = bank.loc[:, list(equations)].to_numpy()
        for name in drivers:
            sse, unstable, ok = per_origin_h4(snapshots[name], levels, projection)
            for j, target in enumerate(targets):
                valid = ok & np.isfinite(sse[:, j, :]).all(axis=1)
                if valid.sum() == 0:
                    continue
                keep = valid & ~unstable
                rows.append({
                    "run": label, "target": target, "candidate": name, "n_origins": int(valid.sum()),
                    "n_unstable_origins": int((valid & unstable).sum()),
                    "h4_r2_all_origins": 1 - sse[valid, j, 0].sum() / sse[valid, j, 1].sum(),
                    "h4_r2_stable_origins_only": (1 - sse[keep, j, 0].sum() / sse[keep, j, 1].sum()) if keep.any() else np.nan,
                    "n_origins_stable": int(keep.sum()),
                    "bank_only_h4_all_origins": 1 - sse[valid, j, 2].sum() / sse[valid, j, 1].sum(),
                })
    return pd.DataFrame(rows)


def main():
    frames = []
    drivers, _ = sd.load_drivers(DRIVER_DIR)
    snapshots = rs.snapshot_cache(drivers)
    aliases = rs.confirmed_aliases(snapshots)
    eligible = [n for n, d in drivers.items() if n not in aliases and d.transform and d.lag is not None
                and d.exclusion_reason is None and np.isfinite(snapshots[n][-1]).any()]
    banks = {"b": rs.load_bank(REPO), "c": rl.load_bank_timed(REPO, "lagged")}
    for label in ("b", "c"):
        frames.append(run(label, banks[label], eligible, snapshots))
    out = pd.concat(frames, ignore_index=True)

    # validation against stored primary-spec results
    for label, folder in RESULTS.items():
        stored = pd.read_csv(folder / "results_single.csv")
        stored = stored[(stored.lags == 1) & (stored.bank_form == "level")]
        m = out[out.run == label].merge(stored[["target", "candidates", "oos_r2_h4_common", "oos_r2_bank_only_h4_common"]],
                                        left_on=["target", "candidate"], right_on=["target", "candidates"])
        err = max(float((m.h4_r2_all_origins - m.oos_r2_h4_common).abs().max()),
                  float((m.bank_only_h4_all_origins - m.oos_r2_bank_only_h4_common).abs().max()))
        print(f"validation run {label}: rows matched {len(m)}, max abs difference {err:.2e}")
        if len(m) == 0 or err > 1e-8:
            raise SystemExit("validation failed; not writing outputs")

    out.to_csv(HERE / "robustness_unstable_origins_excluded_h4.csv", index=False, float_format="%.6g")

    timing = []
    for label, bank in banks.items():
        levels = bank.loc[:, ["NIR", "NIE"]].to_numpy()
        projection = np.array([[1, 0], [0, 1], [1, -1]])
        for name in ("natural_unemployment_rate_cbo", "unemployment_gap_kcfed"):
            for t in rs.BANK_CALENDAR.get_indexer(rs.RANK_ORIGINS):
                if t < 20 or min(4, len(levels) - 1 - t) < 4:
                    continue
                y = np.column_stack([snapshots[name][t, :t + 1], levels[:t + 1]])
                try:
                    fit = rs.fit_var(y, rs.DETERMINISTIC[:t + 1], 1, 1, min_rows=20)
                    radius = rs.root_radius(fit)
                except (rs.FitError, np.linalg.LinAlgError):
                    radius = np.nan
                timing.append({"run": label, "driver": name, "origin": str(rs.BANK_CALENDAR[t]), "root_radius": radius})
    pd.DataFrame(timing).to_csv(HERE / "unstable_origin_timing.csv", index=False, float_format="%.4f")
    print("wrote", HERE / "robustness_unstable_origins_excluded_h4.csv")


if __name__ == "__main__":
    main()
