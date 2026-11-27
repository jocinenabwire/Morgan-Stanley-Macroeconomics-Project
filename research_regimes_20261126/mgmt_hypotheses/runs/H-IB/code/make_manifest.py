"""Writes manifest.csv: SHA-256 of every input read by the H-IB run, of the code, and of every output.
Row counts are the gated kept/rejected counts from the run (no payload is printed)."""
import os, csv, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
from load_inputs import D00, D01, D02, ROOT, sha256

inputs = [
    ("input", os.path.join(D00, "ms_sec_training.csv"), "D00 SEC segment lines; IS_IB_revenue target; gated quarter col 2; kept 588, rejected 0"),
    ("input", os.path.join(D00, "ms_clock.csv"), "D00 MS results date and EVE cutoffs; gated target_quarter; kept 62, rejected 0"),
    ("input", os.path.join(D01, "peer_capital_markets_training.csv"), "D01 peer release panel (IB used); gated fiscal_quarter; kept 336, rejected 0"),
    ("input", os.path.join(D01, "exclusion_register.csv"), "D01 exclusion register (ib rows applied); gated fiscal_quarter; kept 49, rejected 0"),
    ("input", os.path.join(D01, "definition_breaks.csv"), "D01 definition breaks (ib rows; sensitivities S1/S2); gated first_quarter; rejected 0"),
    ("input", os.path.join(D01, "availability.csv"), "D01 provisional availability (comparison only); gated fiscal_quarter; rejected 0"),
    ("input", os.path.join(D02, "macro_activity_training.csv"), "D02 IPO/bond/M&A columns: non-blank counts only (all 0); gated quarter; rejected 0"),
]
code = [os.path.join(HERE, f) for f in ["load_inputs.py", "hib_run.py", "scan_inputs.py", "make_manifest.py"]]
outputs = sorted(f for f in os.listdir(OUT) if os.path.isfile(os.path.join(OUT, f)) and f not in ("manifest.csv", "training_decision.sha256"))

rows = []
for role, p, note in inputs:
    rows.append(dict(role=role, path=os.path.relpath(p, ROOT), sha256=sha256(p), note=note))
for p in code:
    rows.append(dict(role="code", path=os.path.relpath(p, ROOT), sha256=sha256(p), note="H-IB code"))
for f in outputs:
    p = os.path.join(OUT, f)
    rows.append(dict(role="output", path=os.path.relpath(p, ROOT), sha256=sha256(p), note=""))
with open(os.path.join(OUT, "manifest.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["role", "path", "sha256", "note"])
    w.writeheader(); w.writerows(rows)
print("manifest rows", len(rows))
