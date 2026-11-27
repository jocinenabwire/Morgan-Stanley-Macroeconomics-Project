"""Render the fixed training specifications and export episode summaries."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
TITLES = {"GDP":"Real activity", "Equity":"Equity", "Credit":"Credit",
          "NIR":"NIR", "NIE":"NIE", "NNI":"NNI", "A220":"Trading (A220)",
          "C888":"Fees (C888)", "Comp":"Salaries & benefits", "Other_NIE":"Other NIE",
          "Firm_total":"Bank block"}
COLORS = {"GDP":"#4D82BF", "Equity":"#018C7B", "Credit":"#AA592C",
          "bank_1":"#675191", "bank_2":"#A477B2", "Firm_total":"#675191"}
INK = "#182735"
plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":9,
                      "text.color":INK, "axes.labelcolor":INK,
                      "axes.spines.top":False, "axes.spines.right":False,
                      "axes.edgecolor":"#C1CBD4", "axes.titlecolor":INK,
                      "xtick.color":INK, "ytick.color":INK,
                      "savefig.facecolor":"white"})

def baseline(frame):
    return frame[(frame["sample"] == "train") & (frame.lags == 1)
                 & (frame.variant == "ols") & (frame.scale == "current_assets")]

def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=160, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)

def plot_irfs(irf):
    series = {"A": (["NIR", "NIE", "NNI"], ["NIR", "NIE"]),
              "B": (["NNI"], ["NNI"]),
              "C": (["A220", "C888"], ["A220", "C888"])}
    base = baseline(irf).query("order == 'baseline'")
    for system, (targets, bank_shocks) in series.items():
        shocks = ["GDP", "Equity", "Credit"] + bank_shocks
        fig, axes = plt.subplots(len(targets), len(shocks), squeeze=False, sharex=True,
                                 sharey="row", figsize=(2.48*len(shocks), 1.63*len(targets)+1.35))
        d = base[base.system == system]
        for i, target in enumerate(targets):
            for j, shock in enumerate(shocks):
                ax = axes[i, j]
                p = d[(d.target == target) & (d.shock == shock)].sort_values("horizon")
                ax.axhline(0, color="#9AA5AE", lw=.8)
                ax.fill_between(p.horizon, p.lo95, p.hi95, color="#D6E6F4", linewidth=0)
                ax.fill_between(p.horizon, p.lo90, p.hi90, color="#A8C8E6", linewidth=0)
                ax.plot(p.horizon, p.estimate, color="#214F83", lw=1.8)
                ax.set_xticks([0, 2, 4, 6, 8])
                if i == 0:
                    ax.set_title(TITLES[shock], fontweight="bold")
                if j == 0:
                    ax.set_ylabel(TITLES[target] + " (bp)")
        fig.suptitle(f"System {system} · Responses to one-standard-deviation innovations",
                     fontsize=15, fontweight="bold", y=.98)
        fig.supxlabel("Quarters since impact · darker 90% and lighter 95% pointwise wild-bootstrap bands",
                      fontsize=9, y=.035)
        fig.subplots_adjust(left=.08, top=.83 if len(targets)>1 else .77, bottom=.17,
                            wspace=.15, hspace=.28)
        save(fig, f"irf_{system}")

    bridge = baseline(irf).query("system == 'A' and shock == 'NIR' and horizon <= 4")
    fig, axes = plt.subplots(1, 3, sharey=True, figsize=(10.2, 3.45))
    for ax, target in zip(axes, ("NIE", "Comp", "Other_NIE")):
        ax.axhline(0, color="#9AA5AE", lw=.8)
        for label, c, ls in (("baseline", "#1F5E99", "-"), ("bank_reverse", "#965215", "--")):
            p = bridge.query("target == @target and order == @label").sort_values("horizon")
            ax.fill_between(p.horizon, p.lo90, p.hi90, color=c, alpha=.14, linewidth=0)
            ax.plot(p.horizon, p.estimate, color=c, ls=ls, lw=2, marker="o", ms=3,
                    label="NIR first" if label == "baseline" else "NIE first")
        ax.set_title(TITLES[target], fontweight="bold")
        ax.set_xticks(range(5))
    axes[0].set_ylabel("Quarterly flow / assets (bp)")
    axes[-1].legend(frameon=False, loc="upper right")
    fig.suptitle("Expense response to an NIR innovation depends on bank ordering",
                 fontsize=14, fontweight="bold", y=.99)
    fig.supxlabel("Quarters since impact · pointwise 90% wild-bootstrap bands", fontsize=9, y=.035)
    fig.subplots_adjust(top=.78, bottom=.20, left=.08, right=.99, wspace=.15)
    save(fig, "irf_compensation_order")

def plot_fevd(fevd):
    base = baseline(fevd).query("system == 'A' and order == 'baseline'")
    fig, axes = plt.subplots(1, 3, sharey=True, figsize=(9.25, 3.75))
    shocks = ("GDP", "Equity", "Credit", "Firm_total")
    for ax, target in zip(axes, ("NIR", "NIE", "NNI")):
        p = base.query("target == @target").pivot(index="horizon", columns="shock", values="estimate")
        bottom = np.zeros(len(p))
        for shock in shocks:
            ax.bar(range(len(p)), p[shock], bottom=bottom, width=.56, color=COLORS[shock])
            bottom += p[shock].to_numpy()
        for j, val in enumerate(p.Macro_total):
            ax.text(j, 102, f"{val:.1f}%", ha="center", color=INK, fontweight="bold")
        ax.set(ylim=(0, 112), yticks=range(0, 101, 20),
               xticks=range(len(p)), xticklabels=p.index, title=target)
    axes[0].set_ylabel("Forecast-error variance (%)")
    fig.legend(handles=[Patch(facecolor=COLORS[s], label=TITLES[s]) for s in shocks],
               loc="lower center", bbox_to_anchor=(.5, -.01), ncol=4, frameon=False)
    fig.suptitle("Most variation is assigned to the bank block",
                 fontsize=15, fontweight="bold", y=.99)
    fig.supxlabel("Forecast horizon (quarters) · labels show total macro share", fontsize=9, y=.10)
    fig.subplots_adjust(top=.83, bottom=.22, left=.10, right=.98, wspace=.12)
    save(fig, "fevd_training")

def plot_history(history):
    base = baseline(history).query("order == 'baseline'")
    channels = ("GDP", "Equity", "Credit", "bank_1", "bank_2")
    outcomes = [("A", "NIR"), ("B", "NNI"), ("A", "NIE"), ("C", "A220"),
                ("A", "NNI"), ("C", "C888")]
    dates = {"pandemic":"2020 Q1–2021 Q4", "spent_test":"2024 Q3–2026 Q3"}
    for window, title in dates.items():
        fig, axes = plt.subplots(3, 2, sharex=True, sharey=True, figsize=(11.8, 7.1))
        for ax, (system, target) in zip(axes.flat, outcomes):
            d = base.query("window == @window and system == @system and target == @target")
            d = d.sort_values("quarter")
            plus = np.zeros(len(d))
            minus = plus.copy()
            i = np.arange(len(d))
            for channel in channels:
                values = d[channel].to_numpy()
                ax.bar(i, values, width=.64, bottom=np.where(values >= 0, plus, minus),
                       color=COLORS[channel])
                plus += np.maximum(values, 0)
                minus += np.minimum(values, 0)
            ax.axhline(0, color="#ABB5BE", lw=.8)
            trace, = ax.plot(i, d.deviation, color=INK, lw=1.22, marker="o", ms=3,
                             label="Actual minus conditional path")
            tag = " (direct)" if system == "B" else (" (derived)" if target == "NNI" else "")
            ax.set_title(TITLES[target] + tag, fontweight="bold", loc="left", pad=4)
            ax.set_xticks(i, d.quarter.str.replace("Q", " Q"), rotation=30, ha="right")
        fig.supylabel("Quarterly flow / assets (bp)", fontsize=11, x=.025)
        handles = [Patch(facecolor=COLORS[s], label=TITLES.get(s, s.replace("bank_", "Bank shock ")))
                   for s in channels]
        fig.legend(handles=handles+[trace], loc="lower center", bbox_to_anchor=(.5, -.012),
                   ncol=6, frameon=False)
        fig.suptitle(f"{title} · What drove departures from the conditional path?",
                     fontsize=16, fontweight="bold", y=.99)
        note = "Spent test outcomes used retrospectively · " if window == "spent_test" else ""
        fig.text(.5, .925, note + "Training fit · each episode starts at the observed pre-episode state",
                 ha="center", fontsize=9)
        fig.subplots_adjust(top=.865, bottom=.18, left=.09, right=.99, wspace=.08, hspace=.30)
        save(fig, f"historical_{window}")

def main():
    irf = pd.read_csv(OUT / "irf_estimates.csv")
    fevd = pd.read_csv(OUT / "fevd.csv")
    history = pd.read_csv(OUT / "historical_decomposition.csv")
    cols = ["actual", "baseline", "base_no_rate", "rate", "GDP", "Equity", "Credit",
            "bank_1", "bank_2", "macro_total", "firm_total", "deviation"]
    key = ["system", "sample", "lags", "scale", "variant", "credit_proxy",
           "order", "window", "target", "unit"]
    episode = history[history.window != "complete_history"].groupby(key)[cols]
    episode.sum().reset_index().to_csv(OUT / "episode_sums.csv", index=False, float_format="%.12g")
    plot_irfs(irf)
    plot_fevd(fevd)
    plot_history(history)

if __name__ == "__main__":
    main()
