"""Publication figures and an inline layout from the exact saved result tables."""

from html import escape

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

END = "BVAR:full:joint:main"
EXO = "BVARX:full:joint:main"
OUTCOMES = ("II", "IE", "NII")
COLORS = {"II": "#165A9F", "IE": "#C75522", "NII": "#08785F",
          "rates": "#397CA5", "balance": "#D19039", "bank": "#526578"}
GROUPS = ("rates", "balance", "bank")
LABELS = {"rates": "Rates", "balance": "Balance sheet", "bank": "Interest block"}


def polish(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#C7CFD6")
    ax.grid(axis="y", color="#DAE1E6", alpha=.85, linewidth=.7)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, labelcolor="#364858")


def footer(fig, text):
    fig.text(.065, .022, text, fontsize=9, color="#455768")


def save(fig, path):
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)


def impulses(path, irf):
    fig, axes = plt.subplots(2, 3, figsize=(11.2, 6.6), sharex=True, sharey="col")
    fig.suptitle("Rate and deposit responses in the full interest system",
                 x=.065, ha="left", fontsize=17, weight="bold")
    names = (("short", "Short rate +100 bp"), ("slope", "Curve slope +100 bp"),
             ("deposits", "Deposit share +1 pp"))
    for i, (model, label) in enumerate(((END, "Endogenous rates"), (EXO, "Conditioned rate path"))):
        for j, (shock, title) in enumerate(names):
            ax = axes[i, j]
            for outcome in OUTCOMES:
                y = irf[(irf.model == model) & irf.order.eq("baseline") & irf.shock.eq(shock)
                        & irf.outcome.eq(outcome)].sort_values("lead")
                ax.plot(y.lead, y.response_bp, lw=2.15, label=outcome, color=COLORS[outcome])
                if outcome == "NII":
                    ax.fill_between(y.lead, y.lo95, y.hi95, color=COLORS[outcome], alpha=.13)
            ax.axhline(0, linewidth=.8, color="#526578")
            ax.set_title(title, fontsize=11, loc="left")
            if j == 0:
                ax.set_ylabel(label + "\nAnnualized asset bp")
            if i == 1:
                ax.set_xlabel("Quarters after impact")
            ax.set_xticks([0, 2, 4, 6, 8])
            polish(ax)
    axes[0, 2].legend(loc="upper right", frameon=False, fontsize=9)
    footer(fig, "Shading shows pointwise 95% bootstrap intervals for NII. Each row uses its own shock or path.")
    fig.subplots_adjust(left=.10, right=.98, bottom=.13, top=.87, hspace=.37, wspace=.27)
    save(fig, path)


def variance(path, fevd):
    fig, axes = plt.subplots(1, 3, figsize=(11.2, 4.15), sharey=True)
    fig.suptitle("Rates account for a larger share of gross interest risk",
                 x=.065, ha="left", fontsize=17, weight="bold")
    for ax, outcome in zip(axes, OUTCOMES):
        sub = fevd[fevd.model.eq(END) & fevd.order.eq("baseline") & fevd.outcome.eq(outcome)
                   & fevd.type.eq("block")].pivot(index="horizon", columns="shock", values="share")
        bottom = np.zeros(len(sub))
        for group in GROUPS:
            ax.bar(range(len(sub)), sub[group], width=.6, bottom=bottom,
                   color=COLORS[group], label=LABELS[group])
            bottom += sub[group].to_numpy()
        ax.set_xticks(range(len(sub)), [str(h) for h in sub.index])
        ax.set_title(outcome, loc="left", fontsize=12, weight="bold")
        ax.set_xlabel("Forecast horizon in quarters")
        polish(ax)
    axes[0].set_ylabel("Share of forecast-error variance")
    axes[0].yaxis.set_major_formatter(PercentFormatter(1))
    axes[0].set_ylim(0, 1)
    axes[2].legend(loc="upper center", bbox_to_anchor=(.45, -.28), ncol=3, frameon=False, fontsize=9)
    fig.subplots_adjust(left=.12, right=.98, top=.80, bottom=.28, wspace=.15)
    footer(fig, "Training fit through 2024 Q2. Full BVAR with endogenous rates and baseline Cholesky order.")
    save(fig, path)


def episodes(path, hist):
    fig, axs = plt.subplots(2, 2, figsize=(11.2, 6.2))
    fig.suptitle("What the full VAR attributes to each NII episode",
                 x=.065, ha="left", fontsize=17, weight="bold")
    part = hist[(hist.model == END) & hist.order.eq("baseline") & hist.outcome.eq("NII")]
    for ax, (name, sub) in zip(axs.flat, part.groupby("episode", sort=False)):
        x = np.arange(len(sub))
        plus = np.zeros(len(x))
        minus = plus.copy()
        for group, key in zip(GROUPS, ["rate_effect", "balance_effect", "bank_effect"]):
            value = sub[key].to_numpy()
            ax.bar(x, value, bottom=np.where(value > 0, plus, minus), width=.72,
                   color=COLORS[group], label=LABELS[group])
            plus += np.maximum(value, 0)
            minus += np.minimum(value, 0)
        ax.plot(x, sub.actual_less_baseline_bp, marker="o", ms=3, lw=1.7,
                label="Actual minus baseline", color="#172C3B")
        ax.axhline(0, color="#526578", lw=.8)
        tick = np.unique([0, *range(2, len(x) - 1, 2), len(x) - 1])
        ax.set_xticks(tick, sub.quarter.iloc[tick], fontsize=8)
        ax.set_title(name, loc="left", fontsize=11.5, weight="bold")
        polish(ax)
    for ax in axs[:, 0]:
        ax.set_ylabel("Annualized asset bp")
    handles, labels = axs[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(.53, .067),
               ncol=4, frameon=False, fontsize=9)
    fig.subplots_adjust(left=.095, right=.98, top=.86, bottom=.18, hspace=.45, wspace=.21)
    footer(fig, "Zero-innovation baseline reset before each episode. Post-2024 Q2 coefficients remain frozen.")
    save(fig, path)


def forecast(path, scores):
    primary = [
        ("damped", "published", "Damped margin"),
        ("ensemble", "published", "Existing ensemble"),
        ("V10", "published", "Existing 10-year VAR"),
        ("VAR:deposits:joint:main", "endogenous", "Deposit VAR"),
        (END, "endogenous", "Full BVAR"),
        (EXO, "flat", "Full BVARX · flat rates"),
        (EXO, "spf", "Full BVARX · SPF rates"),
    ]
    fig, ax = plt.subplots(figsize=(11.2, 4.65))
    fig.suptitle("Matched-origin NII forecast error", x=.065, ha="left", fontsize=17, weight="bold")
    y = np.arange(len(primary))
    for scope, shift, color, label in [("h1", -.17, "#165A9F", "One quarter"), ("h4", .17, "#D38C36", "Four quarters")]:
        values = [scores[scores.model.eq(m) & scores.condition.eq(c) & scores.scope.eq(scope)
                         & scores.bridge.eq("frozen")].rmse.item() for m, c, _ in primary]
        ax.barh(y + shift, values, height=.29, color=color, label=label)
        for yy, value in zip(y + shift, values):
            ax.text(value + .007, yy, f"{value:.3f}", va="center", fontsize=9)
    ax.set_yticks(y, [name for _, _, name in primary])
    ax.invert_yaxis()
    ax.set_xlim(0, ax.get_xlim()[1] * 1.12)
    ax.set_xlabel("RMSE, USD billions per quarter")
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1.01), ncol=2, frameon=False)
    polish(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color="#DAE1E6", linewidth=.65)
    fig.subplots_adjust(left=.23, right=.98, top=.83, bottom=.20)
    footer(fig, "20 matched rolling origins from 2017 Q2 to 2022 Q1. Lower RMSE is better.")
    save(fig, path)


def equity_comparison(path, scores):
    interest, ppnr = scores
    figures = [
        ("Deposit VAR · interest income", interest, "VAR:deposits:joint:main", "II"),
        ("Deposit VAR · interest expense", interest, "VAR:deposits:joint:main", "IE"),
        ("Deposit VAR · net interest income", interest, "VAR:deposits:joint:main", "NII"),
        ("PPNR · bank-only parent", ppnr, "PPNR direct", "PPNR"),
        ("PPNR · rates and credit parent", ppnr, "PPNR rates and credit", "PPNR"),
    ]
    fig, ax = plt.subplots(figsize=(11.2, 4.2))
    fig.suptitle("What adding the DJIA changed",
                 x=.065, ha="left", fontsize=17, weight="bold")
    locations = np.arange(len(figures))
    for scope, shift, label, color in [
        ("h1", -.17, "One quarter", "#165A9F"), ("h4", .17, "Four quarters", "#D38C36")
    ]:
        values = []
        for _, data, system, outcome in figures:
            match = data.loc[data["index"].eq("DJIA") & data.system.eq(system) & data.scope.eq(scope)
                             & data.outcome.eq(outcome) & data.bridge.eq("USD bn")]
            values.append(match.r2_vs_parent.item())
        ax.barh(locations + shift, values, height=.29, label=label, color=color)
        for y, value in zip(locations + shift, values):
            ax.text(value + (.012 if value >= 0 else -.012), y, f"{value:+.1%}",
                    ha="left" if value >= 0 else "right", va="center", fontsize=9)
    ax.set_yticks(locations, [label for label, *_ in figures])
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.set_xlim(-.36, .40)
    ax.set_xlabel("Squared-error improvement over the model without DJIA\nPositive values mean lower error")
    polish(ax)
    ax.grid(axis="y", visible=False)
    ax.axvline(0, color="#526578", lw=.8)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1.01), ncol=2, frameon=False)
    fig.subplots_adjust(left=.32, right=.98, top=.81, bottom=.25)
    footer(fig, "USD-bn forecasts on 20 matched interest origins and 26 matched PPNR origins.")
    save(fig, path)


def make_figures(output, irf, fevd, hist, scores, equity_scores):
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.labelsize": 9,
                         "axes.labelcolor": "#364858", "text.color": "#172C3B"})
    paths = [output / f"{name}.png" for name in ("irf", "fevd", "historical_decomposition", "forecast_rmse", "djia_comparison")]
    for path, builder, data in zip(paths, (impulses, variance, episodes, forecast, equity_comparison),
                                   (irf, fevd, hist, scores, equity_scores)):
        builder(path, data)

    labels = ("Impulse responses", "Forecast-error variance", "Historical attribution",
              "Matched forecast errors", "DJIA forecast comparison")
    html = ['<!doctype html><meta charset="utf-8"><style>body{margin:0}img{display:block;width:100%;height:auto;margin-bottom:10px;border-radius:var(--radius)}</style>']
    for path, label in zip(paths, labels):
        html.append(f'<img src="{escape(str(path.resolve()))}" alt="{label}">')
    (output / "interest_charts.html").write_text("\n".join(html) + "\n", encoding="utf-8")
