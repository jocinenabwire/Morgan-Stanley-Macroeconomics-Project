#!/usr/bin/env python3
"""Run score_final_test.py (sealed mode, training window) for all 20 historical origins and
compare with the project's saved per-origin scores (frozen_stability_by_origin.csv)."""
import csv, hashlib, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
PROT = os.path.dirname(HERE)
ROOT = os.path.dirname(PROT)
SAVED = os.path.join(ROOT, "research_training_20261122", "followup", "frozen_stability_by_origin.csv")
TRAIN = os.path.join(ROOT, "data_splits", "train_y9c_outcomes_2009Q1_2024Q2.csv")
saved = {r["Group"]: r for r in csv.DictReader(open(SAVED))}
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
lines = ["| Origin | MAPE model (script) | MAPE saved | MAE model | MAE saved | MAPE repeat-last | saved | MAE repeat-last | saved | max abs diff |",
         "|---|---|---|---|---|---|---|---|---|---|"]
alld = []
sc = {"mape": [], "mae": [], "rmape": [], "rmae": []}
for o in sorted(saved):
    tag = o.replace(" ", "")
    f = os.path.join(HERE, "inputs", "forecast_%s.csv" % tag)
    out = os.path.join(HERE, "output_%s" % tag)
    cmd = [sys.executable, os.path.join(PROT, "score_final_test.py"), "--forecast-file", f,
           "--model", "GDP, credit and labor vintages", "--expected-hash", sha(f), "--origin", o,
           "--outcomes", TRAIN, "--outdir", out]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    if r.returncode != 0:
        sys.exit("scorer failed for %s: %s" % (o, r.stderr))
    t = json.load(open(os.path.join(out, "results.json")))["component_table"]["PPNR"]
    s = saved[o]
    pairs = [(t["model"]["MAPE_pct"], float(s["Candidate_MAPE"])), (t["model"]["MAE"], float(s["Candidate_MAE"])),
             (t["repeat_last"]["MAPE_pct"], float(s["Benchmark_MAPE"])), (t["repeat_last"]["MAE"], float(s["Benchmark_MAE"]))]
    d = max(abs(x - y) for x, y in pairs)
    alld.append(d)
    sc["mape"].append(t["model"]["MAPE_pct"]); sc["mae"].append(t["model"]["MAE"])
    sc["rmape"].append(t["repeat_last"]["MAPE_pct"]); sc["rmae"].append(t["repeat_last"]["MAE"])
    lines.append("| %s | %.4f | %.4f | %.4f | %.4f | %.4f | %.4f | %.4f | %.4f | %.1e |" % (
        o, pairs[0][0], pairs[0][1], pairs[1][0], pairs[1][1], pairs[2][0], pairs[2][1], pairs[3][0], pairs[3][1], d))
m = lambda k: sum(sc[k]) / len(sc[k])
lines += ["", "All-20 pooled (script): model MAPE %.4f%%, MAE %.4f bn; repeat-last MAPE %.4f%%, MAE %.4f bn." % (
    m("mape"), m("mae"), m("rmape"), m("rmae")),
    "Project's published all-20 figures: 19.16% / 0.690 bn; repeat-last 28.69% / 1.018 bn.",
    "Maximum absolute difference vs saved per-origin scores over 20 origins x 4 metrics: %.2e" % max(alld)]
txt = "\n".join(lines)
open(os.path.join(HERE, "DRYRUN_VERIFICATION_table.md"), "w").write(txt + "\n")
print(txt)
