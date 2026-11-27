"""Freeze the three descriptive selections using only bounded training data.

Run with python3 -B. The D00 F path is a forecast-only input.
"""
import calendar
import csv
import datetime as dt
import hashlib
import importlib.util
import json
import math
import platform
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import scipy

CENTRAL = Path(__file__).resolve().parent
ROOT = CENTRAL.parent
CUTOFF = (2024, 2)


def load_family(family, file):
    folder = ROOT / "runs" / family / "code"
    loader_spec = importlib.util.spec_from_file_location("load_inputs", folder / "load_inputs.py")
    module_spec = importlib.util.spec_from_file_location(family, folder / file)
    loader = importlib.util.module_from_spec(loader_spec)
    module = importlib.util.module_from_spec(module_spec)
    previous = sys.modules.get("load_inputs")
    try:
        sys.modules["load_inputs"] = loader
        loader_spec.loader.exec_module(loader)
        module_spec.loader.exec_module(module)
    finally:
        if previous is None:
            sys.modules.pop("load_inputs", None)
        else:
            sys.modules["load_inputs"] = previous
    return module


def encode_fit(fit, scales):
    assert fit["status"] == "fit", fit["reason"]
    return {
        "calibration_n": fit["n"],
        "active_continuous": fit["active"],
        "scale_mean_sd": scales,
        "coefficients": fit["beta"].tolist(),
        "coefficient_order": ["intercept", "Q2", "Q3", "Q4", *fit["active"]],
    }


def load_f_path():
    data = ROOT / "data" / "ms"
    path = data / "f_path_2024q2.csv"
    expected = next(line.split()[0] for line in (data / "checksums.sha256").read_text().splitlines()
                    if line.split()[-1] == path.name)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert {r["origin"] for r in rows} == {"2024 Q2"}
    assert sorted(int(r["h"]) for r in rows) == list(range(1, 10))
    return {int(r["h"]): r for r in rows}


def comp_path(comp, path):
    o = comp.N(*CUTOFF)
    results = []
    for h in range(1, 10):
        t = o + h
        year, quarter = comp.K(t)
        month = 3 * quarter
        assert dt.date.fromisoformat(path[h]["target_scheduling_date"]) == dt.date(
            year, month, calendar.monthrange(year, month)[1]
        )
        f = comp.feats(o, t)
        rows = comp.training_rows(o, h, None)
        fits = [comp.fit_ridge(rows, active) for active in (True, False)]
        aug, nc = [f["C_o"] + comp.predict(fit, f["dC"], f["x"], f["qy"]) for fit in fits]
        b = {name: float(path[h][name]) for name in ("II", "IE", "NIR", "NIE", "PPNR_F")}
        revised_nie = b["NIE"] + aug - nc
        ppnr = b["II"] - b["IE"] + b["NIR"] - revised_nie
        assert abs(b["II"] - b["IE"] + b["NIR"] - b["NIE"] - b["PPNR_F"]) < 1e-9
        assert h not in (4, 8) or aug == nc
        results.append({
            "origin": comp.lab(o), "target": comp.lab(t), "lead": h,
            "calibration_origin_first": comp.lab(rows[0]["o"]),
            "calibration_target_last": comp.lab(rows[-1]["t"]),
            "augmented_fit": encode_fit(fits[0], fits[0]["stats"]),
            "no_claim_fit": encode_fit(fits[1], fits[1]["stats"]),
            "prior_comp_change": f["dC"], "claim_feature": f["x"],
            "comp_candidate": float(aug), "comp_no_claim": float(nc), "comp_RL": f["C_o"], "comp_SR": f["C_sr"],
            "F_components": b, "candidate_NIE": float(revised_nie), "candidate_PPNR": float(ppnr),
            "F_PPNR": b["PPNR_F"], "no_claim_PPNR": b["PPNR_F"], "RL_PPNR": comp.PPn[o],
            "SR_PPNR": comp.PPn[f["msr"]], "SR_quarter": comp.lab(f["msr"]),
        })
    return results


def ib_eve_fit(ib):
    # 2024 Q2's EVE fit excludes its target. Every retained label was already public by 30 June.
    rows = ib.train_rows_EVE("primary", ib.N(*CUTOFF))
    cutoff = dt.date(2024, 6, 30)
    assert all(ib.PUB[r["t"]] <= cutoff for r in rows)
    fits = [ib.fit_ridge(rows, active) for active in (True, False)]
    return {
        "label_cutoff": cutoff.isoformat(),
        "calibration_targets": [ib.lab(r["t"]) for r in rows],
        "augmented_fit": encode_fit(fits[0], fits[0]["stats"]),
        "no_claim_fit": encode_fit(fits[1], fits[1]["stats"]),
    }


def nii_h4_fits(nii, path):
    end = nii.N(CUTOFF)
    results = []
    for o in range(end - 3, end + 1):
        t = o + 4
        assert t not in nii.NII
        rows, count = nii.rows_Q(o, 4)
        fits = [nii.fit_ridge(rows, active) for active in (True, False)]
        native = nii.score_cell("Q_preissue_descriptive", "Q", o, o - 1, t, 4, rows, count)
        assert math.isnan(native["actual_NII"])
        entry = {
            "origin": nii.lab(o), "target": nii.lab(t), "lead": 4,
            "calibration_origins": [nii.lab(r["s"]) for r in rows],
            "calibration_target_last": nii.lab(rows[-1]["t"]),
            "augmented_fit": encode_fit(fits[0], {k: (v, fits[0]["sd"][k]) for k, v in fits[0]["mu"].items()}),
            "no_claim_fit": encode_fit(fits[1], {k: (v, fits[1]["sd"][k]) for k, v in fits[1]["mu"].items()}),
            "candidate_NII": native["candidate_NII"], "no_claim_NII": native["noclaim_NII"],
            "RL_NII": native["base_B_RL"], "SR_NII": native["SR_NII"],
            "RL_PPNR": native["RL_PPNR"], "SR_PPNR": native["SR_PPNR"],
            "rate_quarter": native["u_rate_quarter"], "timing_label": "Q pseudo-real-time; training rate vintage unproved",
            "F_NII": None, "F_PPNR": None, "candidate_PPNR": None, "no_claim_PPNR": None,
            "aggregate_status": "matching saved F absent",
        }
        if o == end:
            f = path[4]
            entry.update(F_NII=float(f["II"]) - float(f["IE"]), F_PPNR=float(f["PPNR_F"]),
                         candidate_PPNR=float(f["PPNR_F"]) + native["d_revision"], no_claim_PPNR=float(f["PPNR_F"]),
                         aggregate_status="matching saved F, origin 2024 Q2")
        results.append(entry)
    return results


def main():
    path = load_f_path()
    comp = load_family("H-COMP", "hcomp_run.py")
    ib = load_family("H-IB", "hib_run.py")
    nii = load_family("H-NII", "hnii_run.py")
    frozen = {
        "scope": "forecast and fit freeze, descriptive only",
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "pandas": pd.__version__, "scipy": scipy.__version__},
        "H-COMP_Q_path": comp_path(comp, path),
        "H-IB_EVE": ib_eve_fit(ib),
        "H-NII_Q_h4": nii_h4_fits(nii, path),
    }
    (CENTRAL / "FROZEN_REPLAY.json").write_text(json.dumps(frozen, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
