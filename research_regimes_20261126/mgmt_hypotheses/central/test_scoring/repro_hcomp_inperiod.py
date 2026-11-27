"""In-period reproduction check for H-COMP (brief section 1.2), run from the scoring directory.

Imports the unchanged hcomp_run.py functions exactly as freeze_replay.py does and recomputes the
training-era reference row origin 2024 Q1 -> target 2024 Q2, h=1, saved in runs/H-COMP/forecasts.csv.
Writes only repro_hcomp_inperiod.json inside this directory. Run with: python3 -I repro_hcomp_inperiod.py
"""
import csv
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MH = HERE.parents[1]                                   # .../mgmt_hypotheses
folder = MH / "runs/H-COMP/code"
REF = MH / "runs/H-COMP/forecasts.csv"


def load(family, file):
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


comp = load("H-COMP", "hcomp_run.py")
o = comp.N(2024, 1)
t = comp.N(2024, 2)
h = 1
f = comp.feats(o, t)
rows = comp.training_rows(o, h, None)
fits = [comp.fit_ridge(rows, active) for active in (True, False)]
assert all(fit["status"] == "fit" for fit in fits), [fit.get("reason") for fit in fits]
aug = float(f["C_o"] + comp.predict(fits[0], f["dC"], f["x"], f["qy"]))
nc = float(f["C_o"] + comp.predict(fits[1], f["dC"], f["x"], f["qy"]))

ref = [r for r in csv.DictReader(open(REF)) if r["origin"] == "2024 Q1" and r["target"] == "2024 Q2"
       and r["grid"] == "Q_secondary" and r["h"] == "1"][0]
result = dict(origin="2024 Q1", target="2024 Q2", h=1,
              recomputed_candidate_C=aug, saved_candidate_C=float(ref["candidate_C"]),
              recomputed_noclaim_C=nc, saved_noclaim_C=float(ref["noclaim_C"]),
              RL_C=float(f["C_o"]), saved_base_B_RL_C=float(ref["base_B_RL_C"]),
              training_rows=len(rows), first_origin=comp.lab(rows[0]["o"]), last_target=comp.lab(rows[-1]["t"]),
              max_abs_diff=float(max(abs(aug - float(ref["candidate_C"])), abs(nc - float(ref["noclaim_C"])))),
              note="run after the scoring step; no forecast, score or input was changed by this check")
result["pass"] = bool(result["max_abs_diff"] < 1e-9)
json.dump(result, open(HERE / "repro_hcomp_inperiod.json", "w"), indent=2)
print(json.dumps(result, indent=2))
