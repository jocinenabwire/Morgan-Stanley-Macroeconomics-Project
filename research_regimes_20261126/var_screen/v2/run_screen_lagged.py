#!/usr/bin/env python3
"""Run the Morgan Stanley driver screen with a choice of bank-ratio denominator timing.

COPY of var_screen/run_screen.py (see COMPARISON.md for the exact diff). The only behavioural
addition is --asset-timing: "same" reproduces the original (bank ratio = outcome / total assets of the
same quarter); "lagged" divides every bank ratio by total assets of the PREVIOUS quarter. Driver
handling is unchanged apart from a check that no driver is asset-scaled (none is in the current database).
Default output is var_screen/v2/full_lagged, never var_screen/full.
"""

import argparse
from hashlib import blake2b
import itertools
import json
import os
from pathlib import Path
import platform
import re
import sys
import time

# Import the unchanged pipeline modules from var_screen (this script lives in var_screen/v2).
VAR_SCREEN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(VAR_SCREEN))

# Keep small least-squares problems single-threaded.
sys.dont_write_bytecode = True
for engine in ("OPENBLAS", "VECLIB_MAXIMUM", "OMP", "MKL"):
    variable = engine if engine == "VECLIB_MAXIMUM" else engine + "_NUM"
    os.environ.setdefault(variable + "_THREADS", "1")

import numpy as np
import pandas as pd
import scipy

from screen_data import (
    ANCHORS, BANK_CALENDAR, CANDIDATE_ALIASES, CUTOFF, END, HERE, LINES, OUTCOMES, PILOT_CUTOFF, REPO,
    START, anchor_for, dates, load_bank, load_drivers, make_standin, sha,
)
from var_model import (
    HORIZONS, FitError, diagnostics, equation_stats, fit_var, forecast, root_radius,
    seasonal, wild_bootstrap,
)
from screen_report import charts, report


BANK_BLOCKS = (
    ("noninterest", ("NIR", "NIE"), ("NIR", "NIE", "NNI"), np.array([[1, 0], [0, 1], [1, -1]])),
    ("ppnr", ("PPNR",), ("PPNR",), np.eye(1)),
    ("fees", ("C888",), ("C888",), np.eye(1)),
)
FORECAST_HORIZONS = (1, 4)
RANK_ORIGINS = pd.period_range("2017Q1", END - 4, freq="Q")
PILOT_ORIGINS = pd.period_range("2015Q2", "2016Q3", freq="Q")
SPLIT_AT = BANK_CALENDAR.get_loc(pd.Period("2017Q1", freq="Q"))
DETERMINISTIC = seasonal(BANK_CALENDAR)


def seed_for(*fields):
    return int.from_bytes(blake2b(repr(fields).encode(), digest_size=8).digest(), "little")


def snapshot_cache(drivers):
    return {name: np.stack([driver.snapshot(q) for q in BANK_CALENDAR])
            for name, driver in drivers.items()}


def form_array(values, bank_form):
    return np.diff(values, axis=0, prepend=np.nan) if bank_form == "change" else values


def relative_r2(error, benchmark):
    return 1 - error / benchmark if benchmark > 0 and np.isfinite(benchmark) else np.nan


def rolling_scores(snapshots, bank, p, bank_form, projection, pilot=False):
    n_driver = len(snapshots)
    modeled = form_array(bank, bank_form)
    rank_origin_indices = BANK_CALENDAR.get_indexer(PILOT_ORIGINS if pilot else RANK_ORIGINS)
    # Columns are the VAR, repeat-last and same-row bank-only squared errors.
    losses = np.full((len(bank), 2, projection.shape[0], 3), np.nan)
    unstable = np.zeros(len(bank), dtype=bool)
    horizons = (1,) if pilot else FORECAST_HORIZONS
    origins = rank_origin_indices if pilot else np.arange(len(bank)-1)
    for t in origins:
        max_h = min(max(horizons), len(bank)-1-t)
        if t < p or t < 20:
            continue
        y = np.column_stack([*(matrix[t, :t+1] for matrix in snapshots), modeled[:t+1]])
        if not np.isfinite(y[-p:]).all():
            continue
        try:
            fit = fit_var(y, DETERMINISTIC[:t+1], p, n_driver, min_rows=20)
            predicted, bank_only = forecast(fit, DETERMINISTIC[t+1:t+1+max_h],
                                            bank[:t+1], bank_form, projection)
            unstable[t] = root_radius(fit) >= 1
        except (FitError, np.linalg.LinAlgError):
            continue
        latest = bank[t] @ projection.T
        for i, h in enumerate(horizons):
            if h <= max_h:
                actual = bank[t+h] @ projection.T
                errors = (np.column_stack([predicted[h-1], latest, bank_only[h-1]])
                          - actual[:, None])**2
                if np.isfinite(errors).all():
                    losses[t, i] = errors

    metrics = [{} for _ in range(projection.shape[0])]
    for i, h in enumerate(horizons):
        for sample, indices in (
            ("common", rank_origin_indices), ("available", np.arange(len(bank)-h)),
        ):
            sample_losses = losses[indices, i]
            for target, out in enumerate(metrics):
                valid = np.isfinite(sample_losses[:, target, :]).all(axis=1)
                n = int(valid.sum())
                suffix = f"h{h}_{sample}"
                out[f"origins_{suffix}"] = n
                out[f"unstable_origins_{suffix}"] = int(unstable[indices[valid]].sum())
                if n == 0 or (sample == "common" and n != len(indices)):
                    continue
                var_sse, naive_sse, bank_sse = sample_losses[valid, target, :].sum(axis=0)
                out.update({
                    f"oos_r2_{suffix}": relative_r2(var_sse, naive_sse),
                    f"oos_r2_bank_only_{suffix}": relative_r2(bank_sse, naive_sse),
                    f"oos_r2_vs_bank_only_{suffix}": relative_r2(var_sse, bank_sse),
                    f"sse_var_{suffix}": var_sse,
                    f"sse_repeat_last_{suffix}": naive_sse,
                    f"sse_bank_only_{suffix}": bank_sse,
                    f"first_origin_{suffix}": str(BANK_CALENDAR[indices[valid][0]]),
                    f"last_origin_{suffix}": str(BANK_CALENDAR[indices[valid][-1]]),
                })
    return metrics


def fevd_fields(result, boot, target, d):
    values = {}
    for horizon_index, h in enumerate(HORIZONS):
        for j in range(d+1):
            key = "block" if j == 0 else f"member_{j}"
            for scale in ("level", "native"):
                field = f"fevd_{key}_h{h}_{scale}"
                values[field] = result[scale][horizon_index, target, j]
                if f"{scale}_ci" in boot:
                    values[field+"_lo90"], values[field+"_hi90"] = (
                        boot[f"{scale}_ci"][:, horizon_index, target, j])
            if "reversed" in result:
                values[f"fevd_{key}_h{h}_level_reversed"] = result["reversed"][horizon_index, target, j]
    for j in range(d):
        irf = result["irfs"][:, target, j]
        peak = np.argmax(np.abs(irf))
        key = f"irf_member_{j+1}"
        values.update({f"{key}_lead1_bps": irf[1], f"{key}_lead1_sign": int(np.sign(irf[1])),
                       f"{key}_peak_bps": irf[peak], f"{key}_peak_lead": int(peak),
                       f"{key}_peak_sign": int(np.sign(irf[peak]))})
    return values


def add_fit_fields(rows, y, deterministic, calendar, p, d, projection, bank_form,
                   prefix="", draws=0, seed=0):
    try:
        fit = fit_var(y, deterministic, p, d)
        stats = equation_stats(fit, projection)
        result = diagnostics(fit, projection, bank_form, reverse=not prefix)
        root = root_radius(fit)
        boot = wild_bootstrap(fit, projection, bank_form, draws, seed) if draws else {}
    except (FitError, np.linalg.LinAlgError) as error:
        for row in rows:
            row[f"{prefix}fit_status"] = str(error)
        return

    for target, row in enumerate(rows):
        fields = {"fit_status": "ok", "n_fit_rows": len(fit.rows),
                  "fit_first": str(calendar[fit.rows[0]]), "fit_last": str(calendar[fit.rows[-1]]),
                  "root_radius": root, "stable": root < 1}
        fields.update({k: v[target] for k, v in stats.items()})
        if prefix:
            fields["fevd_block_h4_level"] = result["level"][1, target, 0]
            for j in range(d):
                fields[f"irf_member_{j+1}_lead1_sign"] = int(np.sign(result["irfs"][1, target, j]))
        else:
            fields.update(fevd_fields(result, boot, target, d))
            fields.update({"bootstrap_requested": draws, "bootstrap_successful": boot["successful"],
                           "bootstrap_unstable": boot["unstable"]})
        row.update({prefix+k: v for k, v in fields.items()})


def confirmed_aliases(snapshots):
    # Restrict equivalence checks to declared source counterparts and identical information sets.
    aliases = {}
    for name, counterpart in CANDIDATE_ALIASES.items():
        if name not in snapshots or counterpart not in snapshots:
            continue
        first, second = snapshots[name], snapshots[counterpart]
        finite = np.isfinite(first)
        if not np.array_equal(finite, np.isfinite(second)) or finite[-1].sum() < 12:
            continue
        a, b = first[finite], second[finite]
        if np.std(a) == 0 or np.std(b) == 0:
            continue
        if np.allclose((a-a.mean())/a.std(), (b-b.mean())/b.std(), rtol=1e-8, atol=1e-8):
            aliases[name] = counterpart
    return aliases


def shortlist(drivers, snapshots, bank, aliases=None):
    aliases = aliases or {}
    pilot = {}
    for name, driver in drivers.items():
        scores = []
        if driver.transform and driver.lag is not None and name not in aliases:
            for _, equations, _, projection in BANK_BLOCKS:
                scores.extend(rolling_scores([snapshots[name]], bank.loc[:, list(equations)].to_numpy(),
                                             1, "level", projection, pilot=True))
        aggregate = [row.get("oos_r2_h1_common", np.nan) for row in scores]
        pilot[name] = float(np.mean(aggregate)) if aggregate and np.isfinite(aggregate).all() else np.nan

    top = sorted((name for name in drivers if np.isfinite(pilot[name])),
                 key=lambda name: (-pilot[name], name))[:4]
    roles, missing = {}, []
    for role in ANCHORS:
        matches = []
        for name, driver in drivers.items():
            priority = anchor_for(driver.metadata, role)
            if (priority is not None and name not in aliases and driver.transform and driver.lag is not None
                    and np.isfinite(snapshots[name][-1]).any()):
                matches.append((priority, name))
        if matches:
            roles[role] = min(matches)[1]
        else:
            missing.append(role)
    reasons = {name: [] for name in sorted(set(top) | set(roles.values()))}
    for name in top:
        reasons[name].append("top_four_pilot")
    for role, name in roles.items():
        reasons[name].append(role)
    audit = pd.DataFrame([{"variable_id": name, "pilot_mean_r2_h1": pilot[name],
                           "selected_for_pairs": name in reasons,
                           "selection_reason": "|".join(reasons.get(name, []))}
                          for name in drivers])
    return list(reasons), audit, missing


def run_configurations(configurations, drivers, snapshots, bank, draws, seed):
    rows = []
    for index, names in enumerate(configurations, start=1):
        if index == 1 or index % 10 == 0 or index == len(configurations):
            print(f"Fitting {index}/{len(configurations)} ({' + '.join(names)})", flush=True)
        selected = [drivers[name] for name in names]
        matrices = [snapshots[name] for name in names]
        early_drivers = [driver.snapshot(BANK_CALENDAR[SPLIT_AT-1], PILOT_CUTOFF)[:SPLIT_AT]
                         for driver in selected]
        metadata = {"candidate_1": names[0], "candidate_2": names[1] if len(names) > 1 else "",
                    "candidates": " + ".join(names), "training_cutoff": str(CUTOFF.date()),
                    "timing_convention": "publication_lag_with_driver_vintage_when_supplied"}
        revision_exposed = False
        for j, driver in enumerate(selected, start=1):
            metadata.update({f"candidate_{j}_category": driver.metadata["category"],
                             f"candidate_{j}_stored_transform": driver.metadata["transformation_applied"],
                             f"candidate_{j}_screen_transform": driver.transform,
                             f"candidate_{j}_lag_quarters": driver.lag,
                             f"candidate_{j}_real_time_vintage_available": driver.vintage_flag,
                             f"candidate_{j}_revision_status": driver.revision_status})
            revision_exposed |= driver.revision_status in {
                "current_snapshot_revision_exposed", "vintages_flagged_but_not_replayed"}
        metadata["revision_exposed_driver"] = revision_exposed
        for block, equations, targets, projection in BANK_BLOCKS:
            levels = bank.loc[:, list(equations)].to_numpy()
            for p, form in itertools.product((1, 2), ("level", "change")):
                spec = {**metadata, "bank_block": block, "lags": p, "bank_form": form}
                metrics = rolling_scores(matrices, levels, p, form, projection)
                entries = [{**spec, "target": target, **m} for target, m in zip(targets, metrics)]
                modeled = form_array(levels, form)
                y = np.column_stack([*(matrix[-1] for matrix in matrices), modeled])
                add_fit_fields(entries, y, DETERMINISTIC, BANK_CALENDAR, p, len(names), projection, form,
                               draws=draws, seed=seed_for(seed, names, block, p, form))
                early = np.column_stack([*early_drivers, modeled[:SPLIT_AT]])
                late = y[SPLIT_AT:].copy()
                # A change outcome on the first date of the late sample would use an early outcome.
                if form == "change":
                    late[0, len(names):] = np.nan
                add_fit_fields(entries, early, DETERMINISTIC[:SPLIT_AT], BANK_CALENDAR[:SPLIT_AT], p,
                               len(names), projection, form, prefix="early_")
                add_fit_fields(entries, late, DETERMINISTIC[SPLIT_AT:], BANK_CALENDAR[SPLIT_AT:], p,
                               len(names), projection, form, prefix="late_")
                rows.extend(entries)
    return pd.DataFrame(rows)


def adjusted_pvalues(values, by=False):
    m = len(values)
    if m == 0:
        return np.array([])
    order = np.argsort(values, kind="stable")
    multiplier = np.sum(1 / np.arange(1, m+1)) if by else 1
    q = values[order] * m * multiplier / np.arange(1, m+1)
    restored = np.empty(m)
    restored[order] = np.minimum(1, np.minimum.accumulate(q[::-1])[::-1])
    return restored


def rank_results(frame, primary_singles):
    if frame.empty:
        return frame.reindex(columns=["candidates", "target", "lags", "bank_form", "rank"])
    frame["inference_family"] = "exploratory_pair_or_sensitivity"
    primary = frame["lags"].eq(1) & frame["bank_form"].eq("level")
    frame["rank"] = pd.Series(pd.NA, index=frame.index, dtype="Int64")
    for key in ("granger_bh_q", "granger_by_q"):
        frame[key] = np.nan
    tested = primary & frame.get("granger_block_p", pd.Series(np.nan, index=frame.index)).notna()
    if primary_singles:
        frame.loc[primary, "inference_family"] = "primary_single_candidate"
        for by, key in ((False, "granger_bh_q"), (True, "granger_by_q")):
            frame.loc[tested, key] = adjusted_pvalues(frame.loc[tested, "granger_block_p"].to_numpy(), by)
    for field in ("oos_r2_h1_common", "oos_r2_h4_common", "fevd_block_h4_level",
                  "oos_r2_vs_bank_only_h4_common"):
        if field not in frame:
            frame[field] = np.nan
    valid = frame[["oos_r2_h1_common", "oos_r2_h4_common", "fevd_block_h4_level"]].notna().all(axis=1)
    ranked = frame.loc[primary & valid].sort_values(
        ["target", "oos_r2_h4_common", "fevd_block_h4_level", "candidates"], ascending=[True, False, False, True])
    frame.loc[ranked.index, "rank"] = ranked.groupby("target").cumcount().to_numpy() + 1
    return frame.sort_values(["target", "rank", "candidates", "lags", "bank_form"], kind="stable")


def null_summary(tests, seed):
    if tests == 0:
        return {"tests": 0, "expected_nominal_p_under_all_null": 0,
                "independent_null_mean_bh_survivors": 0}
    rng = np.random.default_rng(seed_for(seed, "bh null"))
    rank = np.arange(1, tests+1)
    survivors = []
    for _ in range(10):
        p = np.sort(rng.random((2000, tests)), axis=1)
        survivors.extend(np.max(np.where(p <= 0.05 * rank/tests, rank, 0), axis=1))
    return {"tests": tests, "expected_nominal_p_under_all_null": tests*0.05,
            "independent_null_mean_bh_survivors": float(np.mean(survivors))}


ASSET_SCALED_PATTERN = re.compile(r"per_assets?|to_assets?|over_assets?|of_assets|assets_ratio|ratio_to_assets|pct_assets")


def asset_scaled_drivers(drivers):
    """Names of drivers that are ratios to total assets (none in the current database)."""
    flagged = []
    for name, driver in drivers.items():
        text = " ".join(str(driver.metadata.get(field, "")) for field in ("variable_id", "units", "name"))
        if ASSET_SCALED_PATTERN.search(re.sub(r"[^a-z0-9]+", "_", text.lower())):
            flagged.append(name)
    return sorted(flagged)


def load_bank_timed(repo, timing):
    """Bank ratios in bps. 'same': original definition. 'lagged': denominator is previous quarter's total assets."""
    same = load_bank(repo)  # validated same-quarter ratios; denominator is total assets of quarter t
    if timing == "same":
        return same
    lines = pd.read_csv(repo / LINES)
    stamps = dates(lines["Date"]).dt.normalize()
    lines = lines.loc[stamps.between(START.start_time, CUTOFF)].copy()
    lines.index = stamps.loc[lines.index].dt.to_period("Q")
    asset_t = lines["Total_assets_pit"].reindex(BANK_CALENDAR).astype(float)
    asset_lag = asset_t.shift(1)  # BANK_CALENDAR has no gaps, so a positional shift is one quarter.
    numerator_bn = same.mul(asset_t / 1e4, axis=0)  # undo the same-quarter division: outcome in USD bn
    return numerator_bn.div(asset_lag, axis=0) * 1e4  # 2009 Q1 is undefined (no 2008 Q4 assets in the extract)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--driver-dir", type=Path)
    group.add_argument("--stand-in", action="store_true")
    parser.add_argument("--out", type=Path, help="Output directory within var_screen")
    parser.add_argument("--asset-timing", choices=("same", "lagged"), default="lagged",
                        help="Denominator for bank ratios: same-quarter (original) or previous-quarter total assets")
    parser.add_argument("--bootstrap", type=int, default=199)
    parser.add_argument("--seed", type=int, default=20261127)
    args = parser.parse_args()
    if args.bootstrap < 1:
        parser.error("--bootstrap must be positive")

    start = time.perf_counter()
    repo = args.repo.resolve()
    # Changed default: var_screen/v2/full_<timing> so this copy can never overwrite var_screen/full.
    out = (args.out or VAR_SCREEN / "v2" / ("stand_in" if args.stand_in else f"full_{args.asset_timing}")).resolve()
    if HERE not in [out, *out.parents]:
        parser.error("--out must be inside var_screen")
    driver_dir = (args.driver_dir or repo / "research_regimes_20261126/driver_database").resolve()
    if args.stand_in:
        driver_dir = out / "stand_in_database"
        make_standin(repo, driver_dir)
    if not all((driver_dir / filename).is_file() for filename in ("drivers_long.csv", "drivers_meta.csv")):
        parser.error(f"Missing drivers_long.csv or drivers_meta.csv in {driver_dir}")

    bank = load_bank_timed(repo, args.asset_timing)
    drivers, masked = load_drivers(driver_dir)
    scaled = asset_scaled_drivers(drivers)
    if scaled and args.asset_timing == "lagged":
        parser.error(f"Drivers ratio-scaled by total assets would need rescaling (not implemented): {scaled}")
    snapshots = snapshot_cache(drivers)
    out.mkdir(parents=True, exist_ok=True)
    inputs = [repo / OUTCOMES, repo / LINES, driver_dir / "drivers_long.csv", driver_dir / "drivers_meta.csv"]
    post_cutoff = driver_dir / "post_cutoff_rows.csv"
    manifest = [{"file": str(path), "sha256": sha(path), "used_for_scores": True} for path in inputs]
    if post_cutoff.is_file():
        manifest.append({"file": str(post_cutoff), "sha256": sha(post_cutoff), "used_for_scores": False})
    pd.DataFrame(manifest).to_csv(out / "input_manifest.csv", index=False)
    bank.assign(NNI=bank["NIR"]-bank["NIE"]).rename_axis("quarter").to_csv(out / "bank_ratios_bps.csv")

    aliases = confirmed_aliases(snapshots)
    audit = []
    eligible = []
    for name, driver in drivers.items():
        observed = np.flatnonzero(np.isfinite(snapshots[name][-1]))
        if driver.exclusion_reason:
            reason = driver.exclusion_reason
        elif name in aliases:
            reason = "analytically_equivalent_driver"
        elif len(observed) == 0 and driver.data.empty:
            reason = "no_training_values"
        elif driver.transform is None:
            reason = "unknown_transform"
        elif driver.lag is None:
            reason = "invalid_or_unknown_publication_lag"
        elif len(observed) == 0:
            reason = "no_timed_training_values"
        else:
            reason = "eligible_for_fit_attempt"
            eligible.append((name,))
        audit.append({"variable_id": name, "status": reason, "alias_of": aliases.get(name, ""),
                      "category": driver.metadata["category"], "n_timed_training_values": len(observed),
                      "first_timed_training_quarter": str(BANK_CALENDAR[observed[0]]) if len(observed) else "",
                      "last_timed_training_quarter": str(BANK_CALENDAR[observed[-1]]) if len(observed) else "",
                      "transformation_applied": driver.metadata["transformation_applied"],
                      "screen_transform": driver.transform, "transform_note": driver.transform_note,
                      "publication_lag_quarters": driver.lag,
                      "revision_status": driver.revision_status})
    pd.DataFrame(audit).to_csv(out / "driver_audit.csv", index=False)
    if not eligible:
        parser.error("No eligible drivers. Check driver_audit.csv.")
    selected, selection_audit, missing_anchors = shortlist(drivers, snapshots, bank, aliases)
    selection_audit.to_csv(out / "pair_shortlist.csv", index=False)
    pairs = list(itertools.combinations(selected, 2))
    single = rank_results(run_configurations(eligible, drivers, snapshots, bank, args.bootstrap, args.seed), True)
    pair = rank_results(run_configurations(pairs, drivers, snapshots, bank, args.bootstrap, args.seed), False)
    single.to_csv(out / "results_single.csv", index=False)
    pair.to_csv(out / "results_pairs.csv", index=False)
    null = null_summary(int(single["granger_bh_q"].notna().sum()), args.seed)
    raw_p = single.get("granger_block_p", pd.Series(np.nan, index=single.index))
    null["nominal_p_below_005"] = int((raw_p.lt(0.05) & single["granger_bh_q"].notna()).sum())
    charts(out, single, pair, args.stand_in)
    runtime = time.perf_counter() - start
    info = {"database": str(driver_dir), "stand_in": args.stand_in, "asset_timing": args.asset_timing,
            "asset_scaled_drivers": scaled, "cutoff": str(CUTOFF.date()),
            "single_candidates": len(eligible), "metadata_drivers": len(drivers), "pairs": len(pairs),
            "pair_shortlist": selected, "missing_anchors": missing_anchors, "masked_long_rows": masked,
            "candidate_status_counts": pd.DataFrame(audit)["status"].value_counts().to_dict(),
            "bootstrap_draws": args.bootstrap, "seed": args.seed, "elapsed_seconds": round(runtime, 2),
            "python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
            "scipy": scipy.__version__, **null}
    (out / "run_info.json").write_text(json.dumps(info, indent=2) + "\n")
    report(out, single, pair, info)
    print(f"Saved {len(single)} single rows and {len(pair)} pair rows to {out} in {runtime:.1f}s")


if __name__ == "__main__":
    main()
