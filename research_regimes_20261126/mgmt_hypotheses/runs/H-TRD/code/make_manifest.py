"""Writes manifest.csv (inputs, code, outputs with SHA-256) and training_decision.sha256 for H-TRD."""
import os, csv, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)                                   # .../runs/H-TRD
MH = os.path.dirname(os.path.dirname(RUN))                    # .../mgmt_hypotheses

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

inputs = [
    "data/ms/ms_y9c_training.csv", "data/ms/ms_clock.csv", "data/ms/f_train.csv",
    "data/drivers/market_quarter_training.csv", "data/drivers/cboe_no_volume_dates.csv",
    "PROGRAM.md", "USEFULNESS_CRITERIA.md", "briefs/10_H_TRD.md", "hypotheses.csv",
]
code = ["runs/H-TRD/code/load_inputs.py", "runs/H-TRD/code/htrd_run.py", "runs/H-TRD/code/make_manifest.py"]
outputs = sorted(f for f in os.listdir(RUN) if os.path.isfile(os.path.join(RUN, f)) and f not in ("manifest.csv", "training_decision.sha256"))
rows = [("input", p, sha(os.path.join(MH, p))) for p in inputs]
rows += [("code", p, sha(os.path.join(MH, p))) for p in code]
rows += [("output", "runs/H-TRD/" + f, sha(os.path.join(RUN, f))) for f in outputs]
with open(os.path.join(RUN, "manifest.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["role", "path", "sha256"]); w.writerows(rows)
dec = sha(os.path.join(RUN, "training_decision.md"))
with open(os.path.join(RUN, "training_decision.sha256"), "w") as f:
    f.write("%s  training_decision.md\n" % dec)
print("manifest rows:", len(rows), "decision sha256:", dec)
