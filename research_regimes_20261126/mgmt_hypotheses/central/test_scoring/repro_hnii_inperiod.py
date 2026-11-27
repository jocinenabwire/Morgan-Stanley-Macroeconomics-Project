"""In-period reproduction check for H-NII h4 (brief section 1.2), run from the scoring directory.

Imports the unchanged hnii_run.py functions as freeze_replay.py does, then recomputes the training-era
reference row origin 2023 Q2 -> target 2024 Q2 (h=4, grid Q_secondary_h4) saved in runs/H-NII/forecasts.csv.
Writes only repro_hnii_inperiod.json inside this directory. Run with: python3 -B repro_hnii_inperiod.py
"""
import csv
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MH = HERE.parents[1]
folder = MH / "runs/H-NII/code"
REF = MH / "runs/H-NII/forecasts.csv"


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


nii = load("H-NII", "hnii_run.py")
o = nii.N((2023, 2))
t = nii.N((2024, 2))
rows, count = nii.rows_Q(o, 4)
res = nii.score_cell("Q_secondary_h4", "Q", o, o - 1, t, 4, rows, count)
ref = [r for r in csv.DictReader(open(REF)) if r["grid"] == "Q_secondary_h4" and r["origin"] == "2023 Q2"
       and r["target"] == "2024 Q2"][0]
pairs = dict(candidate_NII=(float(res["candidate_NII"]), float(ref["candidate_NII"])),
             noclaim_NII=(float(res["noclaim_NII"]), float(ref["noclaim_NII"])),
             RL_NII=(float(res["base_B_RL"]), float(ref["base_B_RL"])))
max_abs = max(abs(a - b) for a, b in pairs.values())
result = dict(origin="2023 Q2", target="2024 Q2", h=4, grid="Q_secondary_h4", n_rows=len(rows),
              fit_status_candidate=res.get("fit_status"),
              recomputed={k: float(v[0]) for k, v in pairs.items()},
              saved={k: float(v[1]) for k, v in pairs.items()},
              max_abs_diff=float(max_abs), pass_=bool(max_abs < 1e-9),
              note=("reproduces the saved training row only; the test-period H-NII forecasts use the B fallback, "
                    "so these fits are custody records and are not admitted"))
json.dump(result, open(HERE / "repro_hnii_inperiod.json", "w"), indent=2, default=str)
print(json.dumps(result, indent=2, default=str))
