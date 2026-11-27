#!/usr/bin/env python3
"""P1.1 informational step: 2024Q2 fixed path scored on 2024Q3-2026Q3. Zero selection weight.

Run only after decision.md and sha256.txt (which lists this file) exist.
Inputs: the forecasts frozen by p1_1_rank.py, the frozen F path (SHA-checked
against the k_test record), and the locked test outcomes. Writes outputs only;
does not change any ranking or decision file.
"""
import hashlib
import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
F_PATH = os.path.join(REPO, "research_regimes_20261126", "model_2024Q2", "k_test", "frozen_F_2024Q2.csv")
F_SHA_RECORDED = "ca8907ab2719d113485857b716b7fdbe576c54b5e697607793a24f40295f4c4e"
TEST = os.path.join(REPO, "data_splits", "test_y9c_outcomes_2024Q3_2026Q3.csv")
FROZEN = os.path.join(HERE, "forecasts_2024Q2_origin_frozen.csv")
F_MODEL = "GDP, credit and labor vintages"
LINES = ["II", "IE", "NIR", "NIE"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---- integrity checks before use
assert sha256_file(F_PATH) == F_SHA_RECORDED, "frozen F file does not match its recorded SHA-256"

fz = pd.read_csv(FROZEN)
assert len(fz) == 9 and fz["origin_label"].eq("2024 Q2").all()
assert fz["lead"].tolist() == list(range(1, 10))

F = pd.read_csv(F_PATH)
F = F[F["Model"] == F_MODEL].copy()
assert len(F) == 9, len(F)
F["PPNR_F"] = F["II"] - F["IE"] + F["NIR"] - F["NIE"]

test = pd.read_csv(TEST)
test.columns = ["Date", "II", "IE", "NIR", "NIE", "NII", "PPNR"]
assert len(test) == 9, len(test)
for c in ["II", "IE", "NIR", "NIE", "NII", "PPNR"]:
    test[c] = test[c] / 1e6
assert np.abs(test["II"] - test["IE"] + test["NIR"] - test["NIE"] - test["PPNR"]).max() < 1e-9
assert test["Date"].tolist() == F["Date"].tolist() == fz["target_qend"].tolist(), "date alignment failed"

# ---- assemble cells (one row per lead)
cells = fz[["lead", "target_label", "target_qend", "rl_PPNR", "sr_PPNR", "pred_PPNR"]
           + [f"pred_{L}" for L in LINES] + [f"rl_{L}" for L in LINES] + [f"sr_{L}" for L in LINES]].copy()
cells["act_II"] = test["II"].to_numpy()
cells["act_IE"] = test["IE"].to_numpy()
cells["act_NIR"] = test["NIR"].to_numpy()
cells["act_NIE"] = test["NIE"].to_numpy()
cells["act_PPNR"] = test["PPNR"].to_numpy()
for L in LINES:
    cells[f"f_{L}"] = F[L].to_numpy()
cells["f_PPNR"] = F["PPNR_F"].to_numpy()
cells["c2_PPNR"] = 0.5 * cells["f_PPNR"] + 0.5 * cells["rl_PPNR"]
cells["c2s25_PPNR"] = 0.25 * cells["f_PPNR"] + 0.75 * cells["rl_PPNR"]
cells["c2s75_PPNR"] = 0.75 * cells["f_PPNR"] + 0.25 * cells["rl_PPNR"]
cells.to_csv(os.path.join(HERE, "informational_cells.csv"), index=False, float_format="%.9f")

# checks against values stated in the existing audit/decision record (not used for scoring)
sum_act = cells["act_PPNR"].sum()
sum_F = cells["f_PPNR"].sum()
sum_RL = cells["rl_PPNR"].sum()

CAND_PPNR = {"P1.1": "pred_PPNR", "C2": "c2_PPNR", "C2-sens-25F/75RL": "c2s25_PPNR",
             "C2-sens-75F/25RL": "c2s75_PPNR", "F": "f_PPNR", "RL": "rl_PPNR", "SR": "sr_PPNR"}
CAND_LINE = {"P1.1": "pred_{}", "F": "f_{}", "RL": "rl_{}", "SR": "sr_{}"}


def scores(pred, act, rl):
    e = pred - act
    eb = rl - act
    return {
        "MAE_bn": float(np.mean(np.abs(e))),
        "MAPE_pct": float(100 * np.mean(np.abs(e) / np.abs(act))),
        "bias_bn": float(np.mean(e)),
        "RMSE_bn": float(math.sqrt(np.mean(e ** 2))),
        "R2_vs_RL": float(1 - np.sum(e ** 2) / np.sum(eb ** 2)) if np.sum(eb ** 2) > 0 else np.nan,
        "cum9_forecast_bn": float(np.sum(pred)),
        "cum9_actual_bn": float(np.sum(act)),
        "cum9_error_bn": float(np.sum(pred) - np.sum(act)),
    }


rows = []
rl_p = cells["rl_PPNR"].to_numpy()
act_p = cells["act_PPNR"].to_numpy()
for name, col in CAND_PPNR.items():
    s = scores(cells[col].to_numpy(), act_p, rl_p)
    rows.append({"line": "PPNR", "candidate": name, "scope": "pooled_9_leads", **s})
    for h in range(1, 10):
        ss = cells[cells.lead == h]
        s = scores(ss[col].to_numpy(), ss["act_PPNR"].to_numpy(), ss["rl_PPNR"].to_numpy())
        rows.append({"line": "PPNR", "candidate": name, "scope": f"lead_{h}", **s})
for L in LINES:
    for name, tmpl in CAND_LINE.items():
        col = tmpl.format(L)
        s = scores(cells[col].to_numpy(), cells[f"act_{L}"].to_numpy(), cells[f"rl_{L}"].to_numpy())
        rows.append({"line": L, "candidate": name, "scope": "pooled_9_leads", **s})
scores_df = pd.DataFrame(rows)
scores_df.to_csv(os.path.join(HERE, "informational_scores.csv"), index=False, float_format="%.6f")

pool = scores_df[(scores_df.line == "PPNR") & (scores_df.scope == "pooled_9_leads")]
pl = scores_df[(scores_df.line == "PPNR") & (scores_df.scope.str.startswith("lead_"))]
comp = scores_df[(scores_df.line != "PPNR") & (scores_df.scope == "pooled_9_leads")]

hdr = [
    "# Informational — previously used period (2024Q3–2026Q3)",
    "",
    "**Informational — previously used period.** Zero selection weight. This file does not change the verdict in `decision.md`, "
    "and the 2024Q3–2026Q3 window has already been used for the one-time final test in this repository.",
    "",
    "Origin: 2024Q2 (fixed path, leads 1–9). Forecasts: frozen by `p1_1_rank.py` before any outcome was read "
    "(`forecasts_2024Q2_origin_frozen.csv`); F's frozen path (`k_test/frozen_F_2024Q2.csv`, SHA-256 checked against the k_test record). "
    "Outcomes: `data_splits/test_y9c_outcomes_2024Q3_2026Q3.csv`. Units: USD bn per quarter.",
    "",
    "**Disclosure.** Before the pre-registration was written, the first four F forecast rows (2024Q3–2025Q2) were displayed "
    "by a `head` during file inspection. Those are forecasts, not outcomes. No test outcome value was displayed by this run "
    "before the decision was frozen.",
    "",
    f"Consistency checks against prior records (not inputs to scoring): actual 9-quarter PPNR sum = {sum_act:.3f} bn "
    f"(audit states 52.894); F 9-quarter PPNR sum = {sum_F:.3f} bn (k_test record states 30.232); "
    f"repeat-last 9-quarter sum = {sum_RL:.3f} bn (audit states 59.616).",
    "",
]


def table(df, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(f"{r[c]:.4f}" if isinstance(r[c], float) else str(r[c]) for c in cols) + " |")
    return "\n".join(out)


sec = [
    "## PPNR, pooled over leads 1–9",
    "",
    table(pool, ["candidate", "MAE_bn", "MAPE_pct", "bias_bn", "RMSE_bn", "R2_vs_RL",
                 "cum9_forecast_bn", "cum9_error_bn"]),
    "",
    "## PPNR by lead",
    "",
    table(pl, ["candidate", "scope", "MAE_bn", "MAPE_pct", "bias_bn", "R2_vs_RL"]),
    "",
    "## Components, pooled (no selection weight)",
    "",
    table(comp, ["line", "candidate", "MAE_bn", "MAPE_pct", "bias_bn", "R2_vs_RL"]),
    "",
    "Cells: `informational_cells.csv`. Full scores: `informational_scores.csv`. "
    "No interval is reported here: the nine quarters form one overlapping fixed path, and the target-block "
    "interval of the ranking stage is not reproduced on it.",
    "",
]
with open(os.path.join(HERE, "INFORMATIONAL_previously_used_period_2024Q3_2026Q3.md"), "w") as f:
    f.write("\n".join(hdr + sec))
print("informational outputs written")
print(f"actual 9Q PPNR sum {sum_act:.3f}; F {sum_F:.3f}; RL {sum_RL:.3f}")
