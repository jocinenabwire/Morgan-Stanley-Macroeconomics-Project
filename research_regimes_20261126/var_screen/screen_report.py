"""Markdown summary and static charts for the VAR screen."""

from pathlib import Path
import os

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent / ".mplconfig"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

TARGETS = ("PPNR", "NIR", "NIE", "NNI", "C888")
LABELS = {"PPNR": "PPNR", "NIR": "Noninterest income", "NIE": "Noninterest expense",
          "NNI": "Net noninterest income", "C888": "Combined fee income"}
NAVY, TEAL, INK, GRID = "#174775", "#00877D", "#202934", "#dce3e9"


def pct(v, places=1):
    return f"{v:.{places}%}" if np.isfinite(v) else "—"


def winners(frame, n=1):
    return [row for target in TARGETS for row in frame.loc[
        frame["target"].eq(target) & frame["rank"].notna()
    ].nsmallest(n, "rank").to_dict("records")]


def score_table(rows):
    values = [
        "| Target | Driver(s) | R² h=1 | R² h=4 | Bank-only R² h=4 | FEVD h=4 (90% band) | In-sample R² / adjusted |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        fevd = (f'{pct(r["fevd_block_h4_level"])} '
                f'[{pct(r.get("fevd_block_h4_level_lo90", np.nan))}, '
                f'{pct(r.get("fevd_block_h4_level_hi90", np.nan))}]')
        driver = r["candidates"].replace("|", "\\|")
        if r["revision_exposed_driver"]:
            driver += " †"
        values.append(f'| {r["target"]} | {driver} | {pct(r["oos_r2_h1_common"])} | '
                      f'{pct(r["oos_r2_h4_common"])} | {pct(r["oos_r2_bank_only_h4_common"])} | '
                      f'{fevd} | {pct(r["r2"])} / {pct(r["adj_r2"])} |')
    return values


def robustness_table(frame, rows):
    values = [
        "| Target | Driver(s) | Two-lag R² h=4 | Change-model R² h=4 | Early FEVD h=4 | Late FEVD h=4 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        match = frame[frame["target"].eq(r["target"]) & frame["candidates"].eq(r["candidates"])]
        lag2 = match.loc[match["lags"].eq(2) & match["bank_form"].eq("level")].iloc[0]
        change = match.loc[match["lags"].eq(1) & match["bank_form"].eq("change")].iloc[0]
        values.append(f'| {r["target"]} | {r["candidates"]} | {pct(lag2["oos_r2_h4_common"])} | '
                      f'{pct(change["oos_r2_h4_common"])} | '
                      f'{pct(r.get("early_fevd_block_h4_level", np.nan))} | '
                      f'{pct(r.get("late_fevd_block_h4_level", np.nan))} |')
    return values


def report(out, single, pair, info):
    top_single, top_pair = winners(single), winners(pair)
    bh = single.loc[single["granger_bh_q"].le(0.05)].sort_values("granger_bh_q")
    by = single.loc[single["granger_by_q"].le(0.05)]
    matches = bh.loc[bh["oos_r2_h4_common"].gt(0) & bh["oos_r2_vs_bank_only_h4_common"].gt(0)]
    m = info["tests"]
    version = "Stand-in database" if info["stand_in"] else "Full database"
    lead = [
        f"# Morgan Stanley VAR driver screen — {version}", "",
        f"The screen attempted {info['single_candidates']} single drivers and {info['pairs']} pairs. "
        f"Benjamini–Hochberg retained **{len(bh)} of {m}** main single-driver lag tests at 5%. "
        f"Benjamini–Yekutieli retained **{len(by)}**.", "",
        f"Under a complete null, expect {info['expected_nominal_p_under_all_null']:.2f} raw p-values below "
        f"0.05 with valid marginal p-values. The observed count was {info['nominal_p_below_005']}. "
        f"A 20,000-run simulation of independent uniform p-values "
        f"averaged {info['independent_null_mean_bh_survivors']:.3f} BH survivors per screen. "
        "The actual tests share drivers and outcomes.", "",
        f"The count of BH survivors with positive four-quarter forecast skill against both "
        f"repeat-last and the same-rows bank-only model was **{len(matches)}**, using the 26 "
        "common internal validation origins.", "",
        "R² values in the forecast columns are reductions in squared forecast error relative to "
        "repeat-last. Negative values indicate higher squared error. FEVD measures the fraction of "
        "forecast error variance attributed to the driver block under the fixed recursive order. "
        "In-sample values are ordinary and adjusted R² of the fitted outcome. † indicates exposure "
        "to revisions in the driver snapshot. All results use the historical bank outcomes file.", "",
    ]
    if top_single and top_single[0]["target"] == "PPNR":
        if top_single[0]["oos_r2_h4_common"] <= 0:
            lead.extend(["Every ranked single driver for PPNR trailed repeat-last at four quarters.", ""])
    if top_pair and top_pair[0]["target"] == "PPNR":
        if top_pair[0]["oos_r2_h4_common"] <= 0:
            lead.extend(["Every ranked PPNR pair trailed repeat-last at four quarters.", ""])
    coverage = info.get("candidate_status_counts", {})
    if info["metadata_drivers"] > info["single_candidates"]:
        lead.extend([
            f"The catalog contains {info['metadata_drivers']} IDs, including "
            f"{coverage.get('no_training_values', 0)} without training values, "
            f"{coverage.get('analytically_equivalent_driver', 0)} scaled copies of tested drivers, and "
            f"{coverage.get('two_sided_filter_uses_future_gdp', 0)} using a two-sided GDP trend. "
            "See the driver audit for eligibility and aliases.", "",
        ])
    if info["stand_in"]:
        lead.extend(["These results are provisional and use the locally assembled candidate set.", ""])
    equity_id = "nasdaq_return" if info["stand_in"] else "nasdaq_return_qoq"
    equity = single.loc[single["candidates"].eq(equity_id) & single["target"].eq("C888")
                        & single["lags"].eq(1) & single["bank_form"].eq("level")]
    if not equity.empty and equity.iloc[0]["fit_status"] == "ok":
        fees = equity.iloc[0]
        lead.extend([
            f"For C888, the Nasdaq-return VAR attributed {pct(fees['fevd_block_h4_level'])} of "
            f"four-quarter forecast error variance to equity innovations. Its four-quarter rolling "
            f"R² versus repeat-last was {pct(fees['oos_r2_h4_common'])}.", "",
        ])
    for title, rows in (("Leading single drivers", top_single), ("Leading pairs", top_pair)):
        lead.extend([f"## {title}", ""])
        lead.extend(score_table(rows) if rows else ["No models met the common-origin coverage requirement."])
        lead.append("")

    lead.extend(["## Lag-test survivors", ""])
    if bh.empty:
        lead.append("No single-driver lag test passed the 5% BH threshold.")
    else:
        lead.extend(["| Target | Driver | Raw p | BH q | BY q | R² h=4 | R² h=4 vs bank-only |",
                     "|---|---|---:|---:|---:|---:|---:|"])
        for r in bh.to_dict("records"):
            lead.append(f'| {r["target"]} | {r["candidates"]} | {r["granger_block_p"]:.5f} | '
                        f'{r["granger_bh_q"]:.4f} | {r["granger_by_q"]:.4f} | '
                        f'{pct(r["oos_r2_h4_common"])} | {pct(r.get("oos_r2_vs_bank_only_h4_common", np.nan))} |')

    lead.extend(["", "## Lead single-driver sensitivity", ""])
    lead.extend(robustness_table(single, top_single) if top_single else ["No ranked single drivers."])
    lead.extend(["", "The two FEVD columns use independently refitted 2009 Q1–2016 Q4 and "
                 "2017 Q1–2024 Q2 samples. Splits have fewer observations and target dynamics may shift.",
                 "", "## Pair selection and scope", "",
                 f"Shortlist = {', '.join(info['pair_shortlist']) or 'empty'}. "
                 f"Unmatched anchor roles = {', '.join(info['missing_anchors']) or 'none'}.",
                 "", "The pair shortlist uses targets through 2016 Q4. "
                 "Every ranked forecast uses targets through 2024 Q2. Pair lag tests and specification "
                 "sensitivities are exploratory. A strong impact FEVD can coexist with weak forecasts "
                 "because the future innovation is unknown at the forecast origin.",
                 "", f"Elapsed time was {info['elapsed_seconds']:.1f} seconds with "
                 f"{info['bootstrap_draws']} bootstrap draws per full-training fit."])
    (out / "ranking.md").write_text("\n".join(lead) + "\n")


def charts(out, single, pair, stand_in):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
                         "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.spines.left": False, "axes.spines.bottom": False,
                         "axes.axisbelow": True, "savefig.facecolor": "white"})
    rotations = [("Single drivers", single), ("Driver pairs", pair)]
    rows = [(model, r) for model, data in rotations for r in winners(data)]
    output_files = [out / "top_oos.png", out / "top_fevd.png"]
    if not rows:
        for path in output_files:
            path.unlink(missing_ok=True)
        return
    suffix = "stand-in candidates" if stand_in else "full candidate database"
    y = np.arange(len(rows))[::-1]
    names = [f'{r["target"]}  ·  {r["candidates"]}' for _, r in rows]
    blue = [NAVY if model == "Single drivers" else TEAL for model, _ in rows]
    labels = {"h1": "One-quarter lead", "h4": "Four-quarter lead"}
    fig, axes = plt.subplots(1, 2, figsize=(12.6, max(4.2, 0.42*len(rows)+1.8)), sharey=True)
    for ax, h in zip(axes, ("h1", "h4")):
        model_r2 = [r[f"oos_r2_{h}_common"] for _, r in rows]
        ax.barh(y, model_r2, color=blue, height=0.57, zorder=2)
        ax.scatter([r.get(f"oos_r2_bank_only_{h}_common", np.nan) for _, r in rows],
                   y, color=INK, marker="D", s=20, zorder=3, label="Bank-only")
        ax.axvline(0, color="#596777", linewidth=1, zorder=1)
        ax.set(yticks=y, yticklabels=names, title=labels[h], xlabel="R² vs repeat-last")
        ax.tick_params(axis="y", length=0)
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="x", color=GRID, linewidth=0.7)
    fig.suptitle("Forecast skill of the leading VARs", fontsize=17, fontweight="semibold")
    fig.text(0.5, .02, f"26 common training-period origins  ·  {suffix}  ·  "
             "blue = single, teal = pair, diamond = bank-only", ha="center", color=INK)
    fig.tight_layout(rect=[0, .055, 1, .92])
    fig.savefig(output_files[0], dpi=160, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10.8, max(4.0, 0.4*len(rows)+1.8)))
    for yi, (_, r), color in zip(y, rows, blue):
        lo = r.get("fevd_block_h4_level_lo90", np.nan)
        hi = r.get("fevd_block_h4_level_hi90", np.nan)
        ax.hlines(yi, lo, hi, color=color, linewidth=2)
        ax.scatter(r["fevd_block_h4_level"], yi, color=color, s=38, zorder=3)
    ax.set(yticks=y, yticklabels=names, xlabel="Four-quarter variance share attributed to the driver block")
    ax.set_xlim(left=0)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(axis="x", color=GRID, linewidth=0.7)
    fig.suptitle("Four-quarter forecast error variance shares", fontsize=17, fontweight="semibold")
    fig.text(0.5, .02, f"Lag-one level fits  ·  {suffix}  ·  pointwise 90% wild-bootstrap bands  ·  "
             "blue = single, teal = pair", ha="center", color=INK)
    fig.tight_layout(rect=[0, .055, 1, .92])
    fig.savefig(output_files[1], dpi=160, bbox_inches="tight")
    plt.close(fig)
