"""Reproduce naive scores and reconcile selected chart claims against local outcomes.

Run with Python 3 from any directory. Uses the standard library. Forecast values
read from chart markers have pixel precision and are never used to fit a model.
USD amounts are billions throughout.
"""
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REGIMES = HERE.parent
TRAIN_END = 2024 * 4 + 1
LAST = 2026 * 4 + 2
Y9C = {"II": "Total interest income", "IE": "Total interest expense",
       "NIR": "Total noninterest income", "NIE": "Total noninterest expense",
       "NII": "Net interest income", "PPNR": "PPNR"}


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def quarter(label):
    label = label.replace(" ", "")
    if "Q" in label:
        year, part = label.split("Q")
        return int(year) * 4 + int(part) - 1
    year, month, _ = map(int, label.split("-"))
    return year * 4 + (month - 1) // 3


def label(q):
    return f"{q // 4}Q{q % 4 + 1}"


def load_actuals():
    series = {}
    for f in sorted((ROOT / "data_splits").glob("*_y9c_outcomes_*.csv")):
        for row in rows(f):
            q = quarter(row["Date"])
            assert q not in series
            d = {name: float(row[field]) / 1e6 for name, field in Y9C.items()}
            d["NNI"] = d["NIR"] - d["NIE"]
            assert math.isclose(d["PPNR"], d["NII"] + d["NNI"], abs_tol=1e-9)
            assert math.isclose(d["NII"], d["II"] - d["IE"], abs_tol=1e-9)
            series[q] = d
    assert sorted(series) == list(range(quarter("2009Q1"), LAST + 1))
    for row in rows(ROOT / "research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv"):
        q = quarter(row["Date"])
        for name in Y9C:
            assert math.isclose(series[q][name], float(row[name]), abs_tol=1e-9)
        series[q]["compensation"] = float(row["Comp_salaries"])
        series[q]["regulatory_trading"] = float(row["NIR_trading_A220"])
        series[q]["assets"] = float(row["Total_assets_pit"])
    for row in rows(REGIMES / "fee_assets_data/fee_based_assets_quarterly.csv"):
        q = quarter(row["report_date"])
        for field, name in (("wm_asset_management_revenue_USD_mn", "WM_fees"),
                            ("consolidated_asset_management_revenue_USD_mn", "consolidated_fees")):
            if row[field]:
                series[q][name] = float(row[field]) / 1e3
    for row in rows(REGIMES / "fee_bridge_data/fee_bridge_inputs_quarterly.csv"):
        q = quarter(row["report_period"])
        for name, field in (("SEC_IB", "consolidated_investment_banking_revenue_value"),
                            ("SEC_IS_IB", "is_investment_banking_revenue_value")):
            if row.get(field):
                series[q][name] = float(row[field]) / 1e3
    return series


def path(origin, leads=range(1, 10)):
    return [(origin, origin + h) for h in leads]


def rolling(first, last):
    return [(t - 1, t) for t in range(first, last + 1)]


def consecutive_paths(first, last, leads=range(1, 10)):
    return [(o, t) for origin in range(first, last + 1) for o, t in path(origin, leads)]


def make_cohorts():
    first_cutoff = quarter("2017Q2")
    last_development = quarter("2022Q1")
    recent = [(o, t) for o in range(TRAIN_END + 1, LAST) for _, t in path(o) if t <= LAST]
    cohorts = {
        "test_fixed9": path(TRAIN_END),
        "test_fixed5to9": path(TRAIN_END, range(5, 10)),
        "test_rolling9": rolling(TRAIN_END + 1, LAST),
        "recent_rolling8": rolling(TRAIN_END + 2, LAST),
        "peer_train18": rolling(quarter("2020Q1"), TRAIN_END),
        "filing_train23": rolling(quarter("2018Q4"), TRAIN_END),
        "day50_27_candidate": rolling(quarter("2020Q1"), LAST),
        "development20": consecutive_paths(first_cutoff, last_development),
        "development3": [cell for o in ("2017Q3", "2019Q4", "2022Q1") for cell in path(quarter(o))],
        "recent_triangle36": recent,
        "episode_2019Q4": path(quarter("2019Q4")),
        "episode_2021Q4": path(quarter("2021Q4")),
        "driver29_lead1_candidate": consecutive_paths(first_cutoff, TRAIN_END, (1,)),
        "driver29_lead4_candidate": consecutive_paths(first_cutoff, TRAIN_END, (4,)),
        "driver29_lead9_candidate": consecutive_paths(first_cutoff, TRAIN_END, (9,)),
        "recent_driver_lead4_candidate": [cell for cell in recent if cell[1]-cell[0] == 4],
    }
    assert len(recent) == 36 and len({t for _, t in recent}) == 8
    assert len(cohorts["development20"]) == 180
    for h in range(1, 10):
        cohorts[f"development20_h{h}"] = consecutive_paths(first_cutoff, last_development, (h,))
        cohorts[f"test_fixed_h{h}"] = path(TRAIN_END, (h,))
    return cohorts


def season(o, t):
    """Most recent same calendar quarter visible at origin o."""
    return t - 4 * math.ceil((t - o) / 4)


def get_naives(data, cells, target):
    refs = {
        "repeat_last_at_origin": [o for o, _ in cells],
        "seasonal_at_origin": [season(o, t) for o, t in cells],
        "rolling_repeat_last": [t - 1 for _, t in cells],
        "rolling_seasonal": [t - 4 for _, t in cells],
    }
    return {kind: [data[q].get(target) for q in dates] for kind, dates in refs.items()}


def sign(x):
    return (x > 1e-10) - (x < -1e-10)


def metrics(actual, forecast, reference, weights=None):
    if weights is None:
        weights = [1 / len(actual)] * len(actual)
    err = [p - y for y, p in zip(actual, forecast)]
    mse = sum(w * e**2 for w, e in zip(weights, err))
    ref_mse = sum(w * (p-y)**2 for w, p, y in zip(weights, reference, actual))
    return {
        "mape_pct": None if 0 in actual else 100 * sum(w * abs(e / y) for w, e, y in zip(weights, err, actual)),
        "mae_usd_bn": sum(w * abs(e) for w, e in zip(weights, err)),
        "rmse_usd_bn": math.sqrt(mse), "bias_usd_bn": sum(w * e for w, e in zip(weights, err)),
        "r2_os_vs_repeat_last": None if ref_mse == 0 else 1 - mse / ref_mse,
    }


def direction(data, cells, target, forecast, predictor):
    predictions = dict(zip(cells, forecast))
    correct, total = 0, 0
    for (o, t), pred in predictions.items():
        actual_move = sign(data[t][target] - data[t - 1][target])
        if predictor == "rolling_repeat_last":
            prev = data[t - 1].get(target)
        elif predictor == "rolling_seasonal":
            prev = data[t - 1].get(target)
        elif t == o + 1:
            prev = data[o].get(target)
        else:
            prev = predictions.get((o, t - 1))
        if prev is not None and actual_move:
            total += 1
            correct += sign(pred - prev) == actual_move
    return {"direction_correct": correct if total else None, "direction_total": total or None}


# y pixel centers read from markers or colored line at the quarter x coordinate.
# Calibration tuples give the pixel rows for two labeled horizontal gridlines.
# Overlapping points retain approximate precision. Values must reproduce the
# displayed MAPE to within 0.20 percentage points when MAPE is available.
PLOTS = {
    "early_peer_base_train": ("img01", ((727, 1.5), (336, 7.5)),
        [613,655,577,612,490,458,518,505,468,524,583,601,583,568,616,601,612,556]),
    "early_peer_train": ("img01", ((727, 1.5), (336, 7.5)),
        [615,633,594,632,497,496,507,562,475,525,584,586,568,561,617,634,624,521]),
    "early_peer_base_test": ("img01", ((727, 1.5), (336, 7.5)), [540,551,460,472,475,449,402,387,310]),
    "early_peer_test": ("img01", ((727, 1.5), (336, 7.5)), [518,501,460,514,492,460,400,367,318]),
    "filing_rolling": ("img03", ((743.5, 4), (324, 8)), [703,717,565,604,604,542,463,467,314]),
    "separate_weights_rolling": ("img03", ((743.5, 4), (324, 8)), [722,727,578,608,603,547,466,457,326]),
    "filing_fixed": ("img03", ((743.5, 4), (324, 8)), [703,702,618,635,637,641,561,582,587]),
    "separate_weights_fixed": ("img03", ((743.5, 4), (324, 8)), [722,721,624,642,621,605,517,554,562]),
    "market_moves_rolling": ("img05", ((679, 1.5), (327, 7.5)), [511,510,432,447,443,430,374,382,298]),
    "segment_expenses_fixed": ("img06", ((664, 4), (372, 7)), [583,640,491,522,502,568,421,457,441]),
    "dynamic_dev3": ("img10", ((791, 2), (331, 8)),
                     [745,731,709,717,702,689,667,678,665,731,718,723,721,701,675,682,680,663,571,584,600,588,584,600,615,610,607]),
    "dynamic_fixed": ("img10", ((791, 2), (331, 8)), [672,697,692,693,711,731,727,726,745]),
    "equity10_assets6": ("img19", ((739, 4), (75, 7.5)), [657,643,480,499,491,485,324,348,346]),
    "equity25_assets14": ("img19", ((739, 4), (75, 7.5)), [646,616,435,436,410,383,199,203,181]),
}


def chart_points(key):
    plot_key = key.removesuffix("_tail")
    _, ((y0, value0), (y1, value1)), ypos = PLOTS[plot_key]
    if key.endswith("_tail"):
        ypos = ypos[4:]
    return [value0 + (y - y0) * (value1 - value0) / (y1 - y0) for y in ypos]


def exact_f(data, cohorts):
    training = {}
    for r in rows(ROOT / "research_training_20261122/followup/alfred_control_forecasts.csv"):
        if r["Model"] == "As-of credit and labor":
            cell = (quarter(r["Origin"]), quarter(r["Target"]))
            assert math.isclose(data[cell[1]]["PPNR"], float(r["PPNR_actual"]), abs_tol=1e-9)
            training[cell] = float(r["PPNR"])
    frozen = ROOT / "research_training_20261122/followup/frozen_macro_vintage_forecasts_2024Q2.csv"
    lock = json.loads((ROOT / "final_test_protocol/UNSEAL_LOCK_primary.json").read_text())
    assert hashlib.sha256(frozen.read_bytes()).hexdigest() == lock["forecast_sha256"]
    from_components = {quarter(r["Date"]): float(r["II"]) - float(r["IE"]) + float(r["NIR"]) - float(r["NIE"])
                       for r in rows(frozen) if r["Model"] == "GDP, credit and labor vintages"}
    test = {}
    for r in rows(ROOT / "final_test_protocol/FINAL_primary/per_quarter.csv"):
        t = quarter(r["Date"])
        assert math.isclose(data[t]["PPNR"], float(r["Actual_PPNR"]), abs_tol=1e-9)
        assert math.isclose(from_components[t], float(r["Model_PPNR"]), abs_tol=1e-9)
        test[TRAIN_END, t] = from_components[t]
    assert len(training) == 180 and len(test) == 9
    return {"f_training": [training[c] for c in cohorts["development20"]],
            "f_test": [test[c] for c in cohorts["test_fixed9"]]}


def parse_float(value):
    return float(value) if value else None


def bench_rows(data, cohorts):
    out = []
    candidates = {"driver29_lead1_candidate", "driver29_lead4_candidate",
                  "driver29_lead9_candidate", "day50_27_candidate", "recent_driver_lead4_candidate"}
    for cohort, cells in cohorts.items():
        for target in (*Y9C, "NNI", "WM_fees", "consolidated_fees", "SEC_IB", "SEC_IS_IB",
                       "compensation", "regulatory_trading"):
            refs = get_naives(data, cells, target)
            if target == "PPNR" and cohort in ("recent_triangle36", "development20"):
                weightings = ("cell", "origin", "target")
            else:
                weightings = ("cell",)
            for weighting in weightings:
                ixs = [i for i, (_, t) in enumerate(cells) if target in data[t]
                       and all(series[i] is not None for series in refs.values())]
                # Compare every naive on the same complete rows when fee coverage has gaps.
                if not ixs:
                    continue
                keep = [cells[i] for i in ixs]
                actual = [data[t][target] for _, t in keep]
                ref = [refs["repeat_last_at_origin"][i] for i in ixs]
                if weighting == "cell":
                    weights = None
                else:
                    key = 0 if weighting == "origin" else 1
                    counts = {c[key]: sum(other[key] == c[key] for other in keep) for c in keep}
                    weights = [1 / (len(counts) * counts[c[key]]) for c in keep]
                for method, values in refs.items():
                    pred = [values[i] for i in ixs]
                    out.append({
                        "record": "naive", "cohort": cohort, "target": target, "name": method,
                        "weighting": weighting, **coverage(keep),
                        **metrics(actual, pred, ref, weights),
                        **direction(data, keep, target, pred, method),
                        "evidence": "local outcomes, candidate cohort only" if cohort in candidates else "local outcomes",
                        "note": ("rolling comparator gets later actuals and is infeasible from fixed origin at h>1. "
                                 if method.startswith("rolling") and any(t-o > 1 for o, t in keep) else "")
                                + (f"{len(keep)}/{len(cells)} cells with shared actual/prior coverage. " if len(keep) != len(cells) else "")
                                + ("Fee values are a separate SEC series; first-publication timing unaudited. "
                                   if target in ("WM_fees", "consolidated_fees", "SEC_IB", "SEC_IS_IB") else "")
                                + ("MAPE on NNI can be unstable near zero." if target == "NNI" else ""),
                    })
    return out


def coverage(cells):
    return {"cells": len(cells), "origins": len({o for o, _ in cells}),
            "distinct_targets": len({t for _, t in cells}),
            "first_origin": label(min(o for o, _ in cells)), "last_origin": label(max(o for o, _ in cells)),
            "first_target": label(min(t for _, t in cells)), "last_target": label(max(t for _, t in cells)),
            "target_quarters": " ".join(label(t) for t in sorted({t for _, t in cells}))}


def claim_rows(data, cohorts, naive):
    f = exact_f(data, cohorts)
    lookup = {(r["cohort"], r["target"], r["weighting"], r["name"]): r for r in naive}
    for claim in rows(HERE / "claims_inventory.csv"):
        name, target, cohort = (claim[k] for k in ("name", "target", "cohort"))
        key = claim["point_series"]
        row = {"record": "claim", "claim_id": claim["id"], "cohort": cohort, "target": target, "name": name,
               "weighting": claim["weighting"] or "cell",
               "reported_mape_pct": parse_float(claim["mape_pct"]),
               "reported_mae_usd_bn": parse_float(claim["mae_usd_bn"]),
               "evidence": "report/chart headline", "note": claim["common_footing_note"]}
        for method, short in (("repeat_last_at_origin", "repeat"), ("seasonal_at_origin", "seasonal"),
                              ("rolling_repeat_last", "rolling_repeat")):
            match = lookup.get((cohort, target, row["weighting"], method))
            if match:
                for metric in ("mape_pct", "mae_usd_bn", "rmse_usd_bn"):
                    row[f"{short}_{metric}"] = match[metric]
                if method == "repeat_last_at_origin":
                    row["benchmark_cells"] = match["cells"]
                    row["benchmark_evidence"] = match["evidence"]
        if cohort in cohorts:
            row.update(coverage(cohorts[cohort]))
        elif claim["distinct_targets"]:
            row["distinct_targets"] = claim["distinct_targets"]
        if key:
            cells = cohorts[cohort]
            point = f[key] if key in f else chart_points(key)
            assert len(point) == len(cells), claim["id"]
            actual = [data[t][target] for _, t in cells]
            ref = [data[o][target] for o, _ in cells]
            scored = metrics(actual, point, ref)
            if row["reported_mape_pct"] is not None:
                assert abs(scored["mape_pct"] - row["reported_mape_pct"]) <= 0.20, (claim["id"], scored)
            row.update(scored)
            row.update(direction(data, cells, target, point, "chart"))
            row["evidence"] = ("exact local saved forecast" if key in f else
                               f"approximate marker positions, {PLOTS[key.removesuffix('_tail')][0]}")
        elif row.get("reported_mae_usd_bn") is not None and row.get("repeat_rmse_usd_bn") and target in Y9C:
            # By Jensen's inequality, RMSE >= MAE. This is an upper bound, not R2 itself.
            row["r2_os_upper_bound"] = 1 - (row["reported_mae_usd_bn"] / row["repeat_rmse_usd_bn"])**2
        yield row


def diagnostics(data, cohorts):
    for a, b in (("2021Q4", "2023Q4"), ("2023Q4", "2026Q3"), ("2024Q2", "2026Q3")):
        diffs = {}
        for k in Y9C:
            q = quarter(b)
            e = quarter(a)
            diffs[k] = mean(data[t][k] for t in range(q-3, q+1)) - mean(data[t][k] for t in range(e-3, e+1))
        print(f"4q-average {a} to {b}: ", {k: round(v, 4) for k, v in diffs.items()})
    a, b = quarter("2022Q1"), quarter("2023Q3")
    print("Gross repricing:", {k: round(data[b][k] - data[a][k], 4) for k in ("II", "IE", "NII")})
    a, b = TRAIN_END, LAST
    print("Fixed path actual total", sum(data[t]["PPNR"] for _, t in cohorts["test_fixed9"]))
    print("Forward flat", data[b]["PPNR"], 9 * data[b]["PPNR"])
    prices = [float(r["SP500"]) for r in rows(ROOT / "research_diagnosis_20261126/data_public/SP500.csv")
              if r["observation_date"] in ("2024-06-28", "2026-09-30") and r["SP500"] not in ("", ".")]
    if len(prices) == 2:
        print("Realized S&P 500 price change and annualized change", prices[1] / prices[0] - 1,
              (prices[1] / prices[0])**(4 / 9) - 1)
    print("Total Y-9C assets (distinct from fee-based assets), origin, endpoint and CAGR",
          data[a]["assets"], data[b]["assets"], (data[b]["assets"] / data[a]["assets"])**(4 / 9) - 1)
    test_actual = [data[t]["PPNR"] for _, t in cohorts["test_rolling9"]]
    old, peer = chart_points("early_peer_base_test"), chart_points("early_peer_test")
    gains = [abs(p-y)-abs(z-y) for y,p,z in zip(test_actual, old, peer)]
    print("Early peer paired changes in absolute error, USD bn", [round(v, 3) for v in gains],
          "excluding two biggest gains", round(mean(sorted(gains)[:-2]), 3))
    for key in ("development20", "recent_triangle36", "test_rolling9", "peer_train18"):
        cells = cohorts[key]
        signs = [sign(data[t]["PPNR"] - data[t - 1]["PPNR"]) for _, t in cells]
        eligible = [(o,t) for o,t in cells if t-2 in data]
        turns = sum(sign(data[t]["PPNR"] - data[t-1]["PPNR"]) *
                    sign(data[t-1]["PPNR"] - data[t-2]["PPNR"]) == -1 for o,t in eligible)
        internal_turns = sum(sign(data[t]["PPNR"] - data[t-1]["PPNR"]) *
                             sign(data[t-1]["PPNR"] - data[t-2]["PPNR"]) == -1
                             for o,t in eligible if t > o+1)
        print(f"{key}: up/down {signs.count(1)}/{signs.count(-1)}, actual turns {turns}, within-path {internal_turns}")


FIELDS = """record claim_id cohort target name weighting cells origins distinct_targets
first_origin last_origin first_target last_target target_quarters mape_pct mae_usd_bn rmse_usd_bn bias_usd_bn
r2_os_vs_repeat_last direction_correct direction_total reported_mape_pct reported_mae_usd_bn
repeat_mape_pct repeat_mae_usd_bn repeat_rmse_usd_bn seasonal_mape_pct seasonal_mae_usd_bn seasonal_rmse_usd_bn
rolling_repeat_mape_pct rolling_repeat_mae_usd_bn rolling_repeat_rmse_usd_bn r2_os_upper_bound
benchmark_cells benchmark_evidence evidence note""".split()


def main():
    data, cohorts = load_actuals(), make_cohorts()
    naive = bench_rows(data, cohorts)
    claim_results = list(claim_rows(data, cohorts, naive))
    with (HERE / "common_footing.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        for row in naive + claim_results:
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})
    diagnostics(data, cohorts)


if __name__ == "__main__":
    main()
