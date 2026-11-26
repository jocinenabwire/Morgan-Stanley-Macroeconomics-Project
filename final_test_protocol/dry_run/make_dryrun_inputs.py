#!/usr/bin/env python3
"""
Rebuild the frozen candidate's training-origin forecasts in the frozen-file schema
(Model, Date, II, IE, NIR, NIE; USD bn) from three SAVED training-era files:
  NIR  : followup/alfred_control_forecasts.csv  (model 'As-of credit and labor')
  II,IE: followup/net_interest_forecasts.csv    (model 'SPF short / 25% margin changes' = damped margin)
  NIE  : NIR minus the frozen-implied NNI in hypothesis_tests/forecasts_long.csv (model NNI_FROZEN_IMPLIED)
The saved PPNR in alfred_control_forecasts.csv is NOT used to build the file; it is only
used afterwards as an independent identity check. Only training-era files are read.
"""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FU = os.path.join(ROOT, "research_training_20261122", "followup")
HT = os.path.join(ROOT, "research_drivers_20261126", "hypothesis_tests")
OUT = os.path.join(HERE, "inputs")
os.makedirs(OUT, exist_ok=True)


def qend(label):            # '2022 Q2' -> '2022-06-30'
    y, q = label.split(" Q")
    return {"1": "03-31", "2": "06-30", "3": "09-30", "4": "12-31"}[q].join([y + "-", ""])


def rd(p):
    with open(p, newline="") as fh:
        return list(csv.DictReader(fh))

alf = {(r["Origin"], int(r["Lead"])): r for r in rd(os.path.join(FU, "alfred_control_forecasts.csv"))
       if r["Model"] == "As-of credit and labor"}
nif = {(r["Origin"], int(r["Lead"])): r for r in rd(os.path.join(FU, "net_interest_forecasts.csv"))
       if r["Model"] == "SPF short / 25% margin changes"}
nni = {(r["origin"], int(r["lead"])): r for r in rd(os.path.join(HT, "forecasts_long.csv"))
       if r["model"] == "NNI_FROZEN_IMPLIED"}
origins = sorted({k[0] for k in alf})
assert len(origins) == 20 and len(alf) == 180 and len(nif) == 180 and len(nni) == 180
worst = 0.0
for o in origins:
    rows = []
    for h in range(1, 10):
        a, n, f = alf[(o, h)], nif[(o, h)], nni[(o, h)]
        assert a["Target"] == n["Target"]
        II, IE, NIR = float(n["Forecast_II"]), float(n["Forecast_IE"]), float(a["NIR"])
        NIE = NIR - float(f["forecast"])
        worst = max(worst, abs(II - IE + NIR - NIE - float(a["PPNR"])))   # independent identity check
        rows.append(["GDP, credit and labor vintages", qend(a["Target"]), repr(II), repr(IE), repr(NIR), repr(NIE)])
    name = o.replace(" ", "")
    with open(os.path.join(OUT, "forecast_%s.csv" % name), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Model", "Date", "II", "IE", "NIR", "NIE"])
        w.writerows(rows)
print("origins:", origins[0], "..", origins[-1])
print("max |II-IE+NIR-NIE - saved PPNR| over 180 cells (USD bn): %.3e" % worst)
