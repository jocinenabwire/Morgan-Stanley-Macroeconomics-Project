"""Briefing charts for the Morgan Stanley contact (model-first deck).

Order: what model F is made of -> how it forecasts -> how accurate it was ->
what the VARs show -> scenario use -> next steps -> appendix.

Every chart carries a box naming the model, its components and its metrics.
Model F coefficients were re-estimated with the project's own R code at the
2024 Q2 origin (research_training_20261122/followup/origin_model.R with the
archived ALFRED controls); the reproduced PPNR path matches the frozen file.
Other numbers are copied from the reports in SOURCES.

Run from the repository root:
    python3 research_regimes_20261126/charts_ms_briefing/make_charts.py
"""
from pathlib import Path
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE

SOURCES = {
    "f_code": "research_training_20261122/followup/origin_model.R",
    "f_path": "research_regimes_20261126/mgmt_hypotheses/data/ms/f_path_2024q2.csv",
    "f_by_lead": "research_training_20261122/followup/frozen_stability_by_lead.csv",
    "fed2026": "research_training_20261122/followup/fed_2026_channel_contributions.csv",
    "final_test": "final_test_protocol/FINAL_primary/report.md",
    "lines": "research_diagnosis_20261126/derived/ms_quarterly_lines_2009Q1_2026Q3.csv",
    "var_decomp": "research_regimes_20261126/var_decomposition/VAR_DECOMPOSITION.md",
    "var_irf": "research_regimes_20261126/var_decomposition/irf_estimates.csv",
    "var_screen": "research_regimes_20261126/var_screen/v2/COMPARISON.md",
    "var_interest": "research_regimes_20261126/var_interest/VAR_INTEREST.md",
    "claims": "research_regimes_20261126/mgmt_hypotheses/FINAL_ASSESSMENT.md",
}

# ---- palette (reference instance, light mode) ----
SURF = "#fcfcfb"
TXT = "#0b0b0b"
SEC = "#52514e"
MUTED = "#8a8985"
GRID = "#e6e5e1"
CARD = "#f3f2ef"
BLUE = "#2a78d6"      # our model F / actual-model series
ORANGE = "#eb6834"    # comparison or alternative model
AQUA = "#1baf7a"
VIOLET = "#6250d6"
GRAY = "#a3a29c"      # no-change benchmark
LIGHTBLUE = "#86b6ef"
LIGHTGRAY = "#c9c8c2"
RED = "#e34948"
DARK = "#3d3d3a"
ACTUAL = DARK         # realized data

plt.rcParams.update({
    "font.family": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 11,
    "axes.edgecolor": GRID,
    "axes.labelcolor": SEC,
    "xtick.color": SEC,
    "ytick.color": SEC,
    "axes.titlecolor": TXT,
    "text.color": TXT,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "text.parse_math": False,
})

W, H = 13.33, 7.5
NOCHANGE = "No-change benchmark"
F_SHORT = ("Model F (re-estimated at every origin; final version frozen at 2024 Q2):  NII = damped net-interest-margin equation × assets held at 2024 Q2;  "
           "NIR = equity return + GDP gap + credit + labor equation, averaged 50/50 with the 8-quarter mean;  "
           "NIE = 75% cost-trend equation + 25% compensation bridge (43.6% of revenue);  PPNR = NII + NIR − NIE")


def frame(title, subtitle, tag=None):
    fig = plt.figure(figsize=(W, H))
    fig.patch.set_facecolor(SURF)
    fig.text(0.05, 0.935, title, size=20, weight="bold", color=TXT, va="top")
    fig.text(0.05, 0.875, subtitle, size=12.5, color=SEC, va="top")
    if tag:
        fig.text(0.95, 0.935, tag, size=10, color=MUTED, va="top", ha="right")
    return fig


def card(fig, rows, width=150):
    """rows: list of (label, text). Draws the model box at the bottom; returns its top y."""
    lines = []
    for label, text in rows:
        wrapped = textwrap.wrap(text, width=width) or [""]
        for i, w in enumerate(wrapped):
            lines.append((label if i == 0 else "", w))
    lh = 0.031
    h = lh * len(lines) + 0.03
    y0 = 0.03
    fig.patches.append(FancyBboxPatch((0.05, y0), 0.90, h, boxstyle="round,pad=0,rounding_size=0.01",
                                      transform=fig.transFigure, facecolor=CARD, edgecolor="none", zorder=0))
    y = y0 + h - 0.022
    for label, text in lines:
        if label:
            fig.text(0.065, y, label.upper(), size=9.5, weight="bold", color=SEC, va="center")
        fig.text(0.175, y, text, size=10.5, color=TXT, va="center")
        y -= lh
    return y0 + h


def style(ax, grid_axis="y"):
    ax.set_facecolor(SURF)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)


def save(fig, name):
    fig.savefig(OUT / name, dpi=150, facecolor=SURF)
    plt.close(fig)
    print("wrote", name)


def bar_label(ax, rects, fmt, color=TXT, size=10.5, pad=3, horizontal=False):
    for r in rects:
        if horizontal:
            v = r.get_width()
            ax.annotate(fmt(v), (r.get_x() + v, r.get_y() + r.get_height() / 2), xytext=(pad if v >= 0 else -pad, 0),
                        textcoords="offset points", ha="left" if v >= 0 else "right", va="center",
                        size=size, color=color)
        else:
            v = r.get_height()
            ax.annotate(fmt(v), (r.get_x() + r.get_width() / 2, r.get_y() + v),
                        xytext=(0, pad if v >= 0 else -pad), textcoords="offset points",
                        ha="center", va="bottom" if v >= 0 else "top", size=size, color=color)


def lines_df():
    return pd.read_csv(ROOT / SOURCES["lines"])


def f_path():
    return pd.read_csv(ROOT / SOURCES["f_path"])


# =====================================================================
# 01  How model F is built
# =====================================================================
def chart01():
    fig = frame("How model F is built",
                "Inputs → three component equations → PPNR.  Everything is re-estimated at each forecast origin on the last 32 quarters",
                tag="MODEL")
    ax = fig.add_axes([0.03, 0.05, 0.94, 0.78])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    fills = {"supplied": "#fde3d6", "estimated": "#d9e8fa", "fixed": "#ecebe7", "output": "#3d3d3a"}

    def box(x, y, w, h, title, body, kind, title_color=TXT, small=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2",
                                    facecolor=fills[kind], edgecolor="none"))
        col = "white" if kind == "output" else title_color
        ax.text(x + 1.2, y + h - 1.3, title, size=10.5 if small else 11, weight="bold", va="top", color=col)
        if body:
            ax.text(x + 1.2, y + h - (4.4 if small else 5.2), body, size=9 if small else 9.6, va="top",
                    color="white" if kind == "output" else SEC, linespacing=1.3)

    def arrow(x0, y0, x1, y1):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=12,
                                     color=MUTED, lw=1.2, shrinkA=0, shrinkB=0))

    # column headers
    for x, t in [(1, "INPUTS (paths over the 9 quarters)"), (36, "COMPONENT EQUATIONS"), (79, "OUTPUT")]:
        ax.text(x, 97, t, size=10, weight="bold", color=SEC)

    # inputs
    inp = [
        (85, "3-month T-bill path", "Professional forecasters' survey (May 2024):\n5.10% → 3.38%", "supplied"),
        (74, "Term spread 10y − 3m and total assets", "held at origin: −0.70 pp, $1.21tn", "fixed"),
        (63, "Equity return (DJ Total Market)", "0% per quarter unless a scenario\nsupplies a path", "supplied"),
        (52, "Output gap (two versions)", "2%-trend gap and Hamilton gap from\nreal-time GDP, projected by AR(2)", "estimated"),
        (41, "Credit, vacancies, finance wages", "Chicago Fed NFCI credit; job openings per\nunemployed; finance ECI wage growth; AR(2) each", "estimated"),
        (30, "CRE price change", "0 unless a scenario supplies a path", "supplied"),
        (19, "CPI inflation", "AR(1) back to its 8-year mean", "estimated"),
    ]
    for y, t, b, k in inp:
        box(1, y, 30, 10, t, b, k, small=True)

    # equations
    box(36, 74, 37, 20, "Net interest income (NII)",
        "ΔNIM_t = 0.014 − 0.33·ΔNIM_t−1 + 0.0003·Δ3m_t − 0.009·Δterm_t\n(NIM = NII / assets, annualized; ridge regression)\n"
        "Only 25% of the predicted margin change is applied,\nthen × assets at origin  →  NII ≈ flat $3.2–3.3bn", "estimated")
    box(36, 44, 37, 27, "Non-interest revenue (NIR)",
        "ΔNIR_t = 0.55 + 0.081·Equity_t − 0.45·ΔNIR_t−1\n          − 1.32·Credit_t−1 + 0.19·Vacancy_t−1\n"
        "          − 0.17·Wages_t−1 − 0.055·Gap_t−1   (OLS, $bn)\n"
        "Fitted twice (two gap versions) and averaged.\nForecast = ½ model path + ½ 8-quarter mean ($11.03bn)\n"
        "Only equity is significant (t = 3.7)", "estimated")
    box(36, 13, 37, 28, "Non-interest expense (NIE)",
        "75%  cost trend:  ΔNIE_t = 0.217 − 0.39·ΔNIE_t−1\n                                − 0.012·ΔCRE_t   (OLS, $bn)\n"
        "        → drifts up about +$0.16bn per quarter\n"
        "25%  bridge:  43.6% × (NIR + NII forecast)\n                   + other costs $4.34bn × CPI index\n"
        "Effective link: about $0.11 of cost per $1 revenue", "estimated")

    # outputs
    box(79, 79, 19, 10, "NII path", "≈ $3.2–3.3bn per quarter", "estimated", small=True)
    box(79, 52, 19, 10, "NIR path", "≈ $11.6bn per quarter", "estimated", small=True)
    box(79, 25, 19, 10, "NIE path", "$11.0bn → $12.0bn", "estimated", small=True)
    box(79, 1, 19, 15, "PPNR = NII + NIR − NIE",
        "9 quarterly values + empirical\n80% band from training errors", "output")

    for y in (89.5, 78.5):
        arrow(31, y, 36, 84)
    for y in (67.5, 56.5, 45.5):
        arrow(31, y, 36, 57)
    for y in (34.5, 23.5):
        arrow(31, y, 36, 27)
    arrow(73, 84, 79, 84)
    arrow(73, 57, 79, 57)
    arrow(73, 30, 79, 30)
    arrow(54.5, 44, 54.5, 41)
    ax.text(55.5, 42.3, "revenue feeds the bridge", size=8.8, color=SEC, va="center")
    arrow(88.5, 25, 88.5, 16)

    # legend
    lx = 1
    for k, lab in [("supplied", "Supplied path (scenario input)"), ("estimated", "Estimated / projected by the model"),
                   ("fixed", "Held fixed at the origin")]:
        ax.add_patch(FancyBboxPatch((lx, 3), 3, 3, boxstyle="round,pad=0,rounding_size=0.5", facecolor=fills[k], edgecolor="none"))
        ax.text(lx + 4, 4.5, lab, size=10, va="center", color=SEC)
        lx += 24
    ax.text(1, 10.5, "Estimation window at 2024 Q2: 2016 Q3–2024 Q2 (32 quarters). Coefficients shown are those fitted at that origin.",
            size=9.5, color=SEC)
    save(fig, "01_model_F_architecture.png")


# =====================================================================
# 02  Equation sheet with coefficients and R²
# =====================================================================
def chart02():
    fig = frame("Model F equations, coefficients and fit",
                "Fitted at the 2024 Q2 origin on 2016 Q3–2024 Q2 (32 quarters).  t-statistics in brackets",
                tag="MODEL")
    ax = fig.add_axes([0.05, 0.05, 0.90, 0.78])
    ax.axis("off")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    cols = [(0, "Component"), (13, "Dependent variable and coefficients"), (58, "In-sample R² / adj."),
            (71, "How it is turned into the 9-quarter forecast")]
    for x, t in cols:
        ax.text(x, 97, t, size=10.5, weight="bold", color=SEC, va="top")
    ax.plot([0, 100], [93.5, 93.5], color=GRID, lw=1)
    rows = [
        ("NII\nmargin",
         "ΔNIM (NII/assets, annualized %), ridge λ = 0.10:\nconstant 0.014,  ΔNIM t−1  −0.334,\nΔ3-month T-bill +0.0003,  Δterm spread −0.009\n(ridge: no t-statistics)",
         "0.12",
         "Apply 25% of the cumulative predicted margin change\nto the 2024 Q2 margin, × assets frozen at $1.21tn.\nRate path barely matters: NII ≈ $3.22–3.30bn."),
        ("NIR\n2%-trend\ngap",
         "ΔNIR ($bn), OLS:  constant 0.554 [1.1],  equity return +0.081 [3.7],\nΔNIR t−1 −0.453 [−2.8],  credit t−1 −1.318 [−0.7],\nvacancy ratio t−1 +0.190 [0.4],  wage growth t−1 −0.166 [−1.0],\nGDP gap t−1 −0.055 [−0.5]",
         "0.51 / 0.39",
         "Iterate 9 quarters with projected inputs\n(equity return = 0; controls and gap by AR(2)).\nAverage the two gap versions, then take ½ path\n+ ½ 8-quarter mean NIR ($11.03bn)  →  ≈ $11.6bn flat."),
        ("NIR\nHamilton\ngap",
         "Same equation:  equity +0.081 [3.7],  ΔNIR t−1 −0.463 [−2.8],\ncredit −0.422 [−0.3],  vacancy +0.324 [0.5],  wages −0.171 [−1.1],\nGDP gap −0.042 [−0.6]",
         "0.51 / 0.40",
         "GDP enters with a negative, insignificant sign\nin both versions."),
        ("NIE\ncost trend\n(75%)",
         "ΔNIE ($bn), OLS:  constant 0.217 [2.2],  ΔNIE t−1 −0.389 [−2.3],\nΔCRE price index −0.012 [−1.1]",
         "0.21 / 0.16",
         "CRE change = 0 → expenses drift up by\n≈ +$0.16bn per quarter: $10.9bn → $12.3bn."),
        ("NIE\nbridge\n(25%)",
         "Compensation = share × (NIR + NII forecast), share = 0.7 × median of\nlast 12 quarters + 0.3 × same-quarter median ≈ 43.6%;\nother costs = last-4-quarter mean $4.34bn × CPI index",
         "rule, not\nregressed",
         "NIE = 0.75 × trend + 0.25 × bridge, so $1 more revenue\nadds ≈ $0.11 of cost (the claims test found $0.24)."),
        ("PPNR",
         "PPNR = NII + NIR − NIE.  Gross interest income and expense are\nonly a presentational split of NII; they do not change PPNR",
         "OOS R² vs\nno-change\n+0.53",
         "Training: 20 origins × 9 quarters = 180 forecasts,\nMAPE 19.2% (no-change 28.7%).  80% band from the\nempirical distribution of training errors."),
    ]
    y = 91
    heights = [15, 16, 12, 9.5, 12, 14]
    for (comp, eq, r2, rule), h in zip(rows, heights):
        ax.text(0, y, comp, size=11, weight="bold", va="top", linespacing=1.25)
        ax.text(13, y, eq, size=10, va="top", linespacing=1.4)
        ax.text(58, y, r2, size=11, va="top", weight="bold", linespacing=1.3)
        ax.text(71, y, rule, size=10, va="top", color=SEC, linespacing=1.4)
        y -= h
        ax.plot([0, 100], [y + 1.2, y + 1.2], color=GRID, lw=0.8)
    ax.text(0, 5, "Units: equity return = quarterly log change × 100 (DJ Total Market), so +0.081 = $0.081bn per 1 pp; credit = NFCI credit "
               "sub-index level;\nvacancy ratio = log(job openings / unemployed); wages = YoY % growth of the finance ECI; gap in % of trend GDP.",
            size=9.5, color=SEC, va="bottom", linespacing=1.4)
    ax.text(0, 1, "Equity return set to 0 in the baseline, below its 2016–24 mean of +2.9 pp per quarter (worth ≈ +$0.23bn per quarter in ΔNIR). "
               "In-sample R² is on quarterly changes; OOS R² = 1 − MSE(model)/MSE(no-change).", size=9.5, color=SEC)
    save(fig, "02_model_F_equations.png")


# =====================================================================
# 03  Forecast walkthrough at 2024 Q2
# =====================================================================
def chart03():
    d = lines_df()
    d = d[d["Quarter"] >= "2022 Q1"].reset_index(drop=True)
    fp = f_path()
    q = d["Quarter"].tolist()
    o = q.index("2024 Q2")
    xt = list(range(o + 1, len(q)))
    fig = frame("Why F forecast a decline: revenue held flat, costs trending up",
                "Model F components at the 2024 Q2 origin vs actual, USD bn per quarter", tag="MODEL")
    top = card(fig, [
        ("Inputs used", "3-month T-bill 5.10% → 3.38% (survey); equity return 0%; term spread and assets held at origin; "
                        "GDP gap, credit, vacancies, wages projected by AR(2); CRE change 0"),
        ("Mechanics", "NII: margin change damped to 25% → flat.  NIR: only significant driver (equity) set to 0, "
                      "then averaged with the 8-quarter mean → flat at $11.6bn.  NIE: cost trend +$0.16bn per quarter → PPNR falls"),
        ("Test result", "Actual NIR rose to $16.3bn with assets +39.6%; F's cumulative 9-quarter PPNR $30.2bn vs actual $52.9bn"),
    ])
    panels = [("Net interest income", "NII", "NII"), ("Non-interest revenue", "NIR", "NIR"),
              ("Non-interest expense", "NIE", "NIE"), ("PPNR", "PPNR", "PPNR_F")]
    for k, (title, col, fcol) in enumerate(panels):
        ax = fig.add_axes([0.06 + k * 0.235, top + 0.08, 0.19, 0.78 - top - 0.14])
        style(ax)
        ax.axvspan(o + 0.5, len(q) - 0.5, color="#f0efec", zorder=0)
        ax.plot(range(len(q)), d[col], color=ACTUAL, lw=2, label="Actual")
        ax.plot([o] + xt, [d[col][o]] + fp[fcol].tolist(), color=BLUE, lw=2, marker="o", ms=3.5, label="Model F")
        ax.plot([o] + xt, [d[col][o]] * (len(xt) + 1), color=GRAY, lw=2, ls=(0, (4, 3)), label=NOCHANGE)
        ax.set_title(title, loc="left", size=12, weight="bold", color=TXT)
        ax.set_xticks([0, o, len(q) - 1])
        ax.set_xticklabels([q[0], q[o], q[-1]], size=9)
        if k == 0:
            ax.set_ylabel("USD bn per quarter")
            ax.legend(loc="lower left", bbox_to_anchor=(0, 1.08), ncol=3, frameon=False, fontsize=10.5)
        lo = min(d[col].min(), fp[fcol].min())
        hi = max(d[col].max(), fp[fcol].max())
        pad = (hi - lo) * 0.15
        ax.set_ylim(lo - pad, hi + pad)
    save(fig, "03_forecast_walkthrough_2024Q2.png")


# =====================================================================
# 04  Accuracy by horizon (training)
# =====================================================================
def chart04():
    s = pd.read_csv(ROOT / SOURCES["f_by_lead"])
    fig = frame("In training, F beat no-change from the third quarter ahead",
                "PPNR MAPE by forecast horizon, 20 training origins (2017 Q2–2022 Q1), lower is better", tag="ACCURACY")
    top = card(fig, [
        ("Model F", F_SHORT),
        ("Benchmark", "No-change: every component (II, IE, NIR, NIE) held at its last reported quarter"),
        ("Overall", "180 forecasts: MAPE 19.2% vs 28.7%; MAE $0.69bn vs $1.02bn; out-of-sample R² vs no-change +0.53. "
                    "F beats no-change at 16 of 20 origins. Caveat: F was chosen among ~11 candidates on these same forecasts"),
    ])
    ax = fig.add_axes([0.08, top + 0.09, 0.84, 0.78 - top - 0.11])
    style(ax)
    h = s["Group"].tolist()
    ax.plot(h, s["Candidate_MAPE"], color=BLUE, lw=2.2, marker="o", ms=7, label="Model F")
    ax.plot(h, s["Benchmark_MAPE"], color=GRAY, lw=2.2, marker="o", ms=7, label=NOCHANGE)
    for x, a, b in zip(h, s["Candidate_MAPE"], s["Benchmark_MAPE"]):
        fa, fb = ((0, 9), (0, -16)) if a > b else ((0, -16), (0, 9))
        ax.annotate(f"{a:.1f}", (x, a), xytext=fa, textcoords="offset points", ha="center", size=10, color=TXT)
        ax.annotate(f"{b:.1f}", (x, b), xytext=fb, textcoords="offset points", ha="center", size=10, color=SEC)
    ax.set_xticks(h)
    ax.set_xticklabels([f"{i}q" for i in h])
    ax.set_xlabel("Quarters ahead")
    ax.set_ylabel("PPNR MAPE, %")
    ax.set_ylim(0, 45)
    ax.legend(loc="upper left", frameon=False, fontsize=11)
    save(fig, "04_accuracy_by_horizon_training.png")


# =====================================================================
# 05  Test path
# =====================================================================
def chart05():
    d = lines_df()
    d = d[d["Quarter"] >= "2019 Q1"].reset_index(drop=True)
    q = d["Quarter"].tolist()
    x = list(range(len(q)))
    origin = q.index("2024 Q2")
    fpath = f_path()["PPNR_F"].tolist()
    rl = 4.153
    xt = x[origin + 1:]
    fig = frame("On the 2024–26 test, F missed the boom; no-change did better",
                "Quarterly PPNR, USD bn. Forecast frozen at 2024 Q2 for 9 quarters; test scored once", tag="TEST")
    top = card(fig, [
        ("Model F", F_SHORT),
        ("Training", "MAPE 19.2% (no-change 28.7%), MAE $0.69bn, out-of-sample R² vs no-change +0.53"),
        ("Test", "MAPE 40.3% vs no-change 27.2%;  MAE $2.52bn vs $1.72bn;  out-of-sample R² −1.01;  "
                 "worse than no-change in 9 of 9 quarters;  cumulative $30.2bn vs actual $52.9bn (80% band $22.1–38.3bn)"),
    ])
    ax = fig.add_axes([0.07, top + 0.08, 0.80, 0.78 - top - 0.08])
    style(ax)
    ax.axvspan(origin + 0.5, len(q) - 0.5, color="#f0efec", zorder=0)
    ax.text(origin + 0.7, 7.75, "Test period (unseen when the model was frozen)", size=10, color=SEC, va="top")
    ax.plot(x, d["PPNR"], color=ACTUAL, lw=2.2, label="Actual PPNR", zorder=3)
    ax.plot([origin] + xt, [d["PPNR"][origin]] + fpath, color=BLUE, lw=2.2, marker="o", ms=5, label="Model F", zorder=4)
    ax.plot([origin] + xt, [rl] * (len(xt) + 1), color=GRAY, lw=2.2, ls=(0, (4, 3)), label=NOCHANGE, zorder=3)
    ax.axvline(origin, color=MUTED, lw=1)
    ax.text(origin - 0.2, 0.25, "Forecast origin\n2024 Q2", ha="right", size=9.5, color=SEC)
    for lab, yv in [("Actual  $6.62bn", d["PPNR"].iloc[-1]), ("F  $2.89bn", fpath[-1]), ("No-change  $4.15bn", rl)]:
        ax.annotate(lab, (x[-1], yv), xytext=(8, 0), textcoords="offset points", va="center", size=10.5)
    ticks = [i for i in x if q[i].endswith("Q1") or i == x[-1]]
    ax.set_xticks(ticks)
    ax.set_xticklabels([q[i] for i in ticks])
    ax.set_xlim(-0.5, len(q) - 0.5)
    ax.set_ylim(0, 8)
    ax.set_ylabel("USD bn per quarter")
    ax.legend(loc="upper left", frameon=False, fontsize=10.5)
    save(fig, "05_test_path_actual_vs_F.png")


# =====================================================================
# 06  Where the test error came from
# =====================================================================
def chart06():
    fig = frame("Both missed the revenue boom; F lost the rest on costs",
                "Contribution to the cumulative 9-quarter PPNR error on the test, USD bn (forecast − actual)", tag="TEST")
    top = card(fig, [
        ("Model F", F_SHORT),
        ("Component MAPE", "F vs no-change:  NII 8.2% vs 8.7%;  NIR 21.1% vs 20.0%;  NIE 7.0% vs 11.8%;  PPNR 40.3% vs 27.2%. "
                           "Both under-forecast revenue by ~$28–29bn; no-change's flat costs offset more of it (+13.8 vs +8.2)"),
        ("Why", "Total assets +39.6% and an industry-wide capital-markets boom (trading, investment banking, wealth fees). "
                "F's NIR equation has no asset term; in a separate asset-scaled training test, the realized asset path cut NIR error ~38%, "
                "but no asset rule usable at the origin helped"),
    ])
    ax = fig.add_axes([0.24, top + 0.08, 0.40, 0.78 - top - 0.10])
    style(ax, grid_axis="x")
    labels = ["Net interest income", "Non-interest revenue", "Non-interest expense\n(costs under-forecast too)", "PPNR total"]
    f = [-1.40, -29.46, 8.20, -22.66]
    n = [-1.30, -27.98, 13.76, -15.52]
    y = [3, 2, 1, 0]
    hgt = 0.36
    b1 = ax.barh([v + hgt / 2 + 0.01 for v in y], f, hgt, color=BLUE, label="Model F")
    b2 = ax.barh([v - hgt / 2 - 0.01 for v in y], n, hgt, color=GRAY, label=NOCHANGE)
    bar_label(ax, b1, lambda v: f"{v:+.1f}", horizontal=True, size=11)
    bar_label(ax, b2, lambda v: f"{v:+.1f}", horizontal=True, size=11)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, size=11)
    ax.axvline(0, color=MUTED, lw=1)
    ax.axhline(0.5, color=GRID, lw=1)
    ax.set_xlim(-34, 18)
    ax.set_xlabel("USD bn, cumulative over 9 quarters (negative = under-forecast)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncol=2, frameon=False, fontsize=10.5)
    # NII bridge panel
    ax2 = fig.add_axes([0.73, top + 0.08, 0.22, 0.78 - top - 0.10])
    style(ax2)
    vals = [1.182, -0.380, 0.802]
    bottoms = [0, 0.802, 0]
    heights = [1.182, 0.380, 0.802]
    bars = ax2.bar([0, 1, 2], heights, 0.55, bottom=bottoms, color=[BLUE, RED, DARK])
    for b, v in zip(bars, vals):
        ax2.text(b.get_x() + b.get_width() / 2, b.get_y() + b.get_height() + 0.03, f"{v:+.2f}", ha="center", size=11, weight="bold")
    ax2.set_xticks([0, 1, 2])
    ax2.set_xticklabels(["Asset\nscale", "Margin", "ΔNII"], size=10)
    ax2.set_ylim(0, 1.45)
    ax2.set_title("NII 2024 Q2 → 2026 Q3, $bn/qtr:\nscale up, margin down", loc="left", size=11, color=TXT)
    save(fig, "06_test_error_by_component.png")


# =====================================================================
# 07  All candidate models on training
# =====================================================================
def chart07():
    fig = frame("None of ten alternatives beat F on the training data",
                "Training PPNR MAPE, same 20 origins × 9 quarters (lower is better)", tag="MODEL SELECTION")
    top = card(fig, [
        ("Rule", "Decided on training only: a candidate must beat F on PPNR MAE and MAPE over the same 180 forecasts. "
                 "Differences of a few tenths (e.g. 19.2 vs 19.3) are within noise on overlapping forecasts"),
        ("Metrics", "Training MAPE; OOS R² = 1 − MSE(model)/MSE(no-change) on training, where computed.  Test MAPE is descriptive "
                    "(period already used to judge F); the blend and run-rate models were scored on MAE only: $2.12bn and $2.45bn vs F $2.52bn"),
    ])
    ax = fig.add_axes([0.40, top + 0.07, 0.38, 0.80 - top - 0.10])
    style(ax, grid_axis="x")
    rows = [
        ("Model F (macro + cost bridge)", 19.16, "+0.53", "40.3%"),
        ("F + Hamilton output gap (1-quarter lag)", 19.32, "–", "40.9%"),
        ("F with a full cost bridge for expenses", 20.24, "–", "–"),
        ("F with an ensemble NII model", 20.47, "–", "41.0%"),
        ("50/50 blend of F and no-change", 21.80, "+0.42", "–"),
        ("F with fee income at its 4-quarter mean", 22.62, "+0.34", "41.8%"),
        ("F with a fee bridge (IB + fee rate × assets)", 23.47, "+0.35", "35.2%"),
        ("Two VARs: NII and net non-interest", 24.09, "–", "–"),
        ("Simple run-rate model", 26.70, "+0.04", "–"),
        ("Direct net non-interest equation", 26.97, "–", "28.6%"),
        (NOCHANGE, 28.69, "0", "27.2%"),
    ]
    y = list(range(len(rows)))[::-1]
    cols = [BLUE] + [LIGHTGRAY] * (len(rows) - 2) + [GRAY]
    bars = ax.barh(y, [r[1] for r in rows], 0.62, color=cols)
    bar_label(ax, bars, lambda v: f"{v:.1f}%", horizontal=True, size=10.5)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], size=10.5)
    ax.set_xlim(0, 34)
    ax.set_xlabel("Training PPNR MAPE, %")
    ax.axvline(19.16, color=BLUE, lw=1)
    for xpos, head, idx in [(1.08, "OOS R²\n(training)", 2), (1.28, "Test\nMAPE", 3)]:
        ax.text(xpos, 1.01, head, transform=ax.transAxes, ha="center", va="bottom", size=10, weight="bold", color=SEC)
        for yi, r in zip(y, rows):
            ax.text(xpos, yi, r[idx], transform=ax.get_yaxis_transform(), ha="center", va="center", size=10.5)
    save(fig, "07_alternatives_tried_training.png")


# =====================================================================
# 08  R²: in-sample vs out-of-sample
# =====================================================================
def chart08():
    fig = frame("R²: a good in-sample fit does not mean a good forecast",
                "In-sample R² (fit vs the sample mean) and out-of-sample R² (4-quarter forecasts vs no-change), training period",
                tag="R²")
    top = card(fig, [
        ("Two R²", "In-sample R² = share of the dependent variable's variance fitted on the estimation sample (adjusted in brackets). "
                   "Out-of-sample R² = 1 − MSE(model)/MSE(no-change) on rolling forecasts; negative = worse than no-change. "
                   "They use different baselines, so read them as two separate tests"),
        ("Models", "(1) VAR: Nasdaq returns + fee line (BHCK C888: investment banking, advisory and underwriting fees; MS also books asset-management fees here)/assets.  "
                   "(2) VAR: CBO natural unemployment + PPNR/assets.  (3) Bayesian VAR for NII: level R² from a one-step fit "
                   "(rewards persistence; on quarterly changes the same model fits 37.4%, adj. 16.5%)"),
    ])
    ax = fig.add_axes([0.30, top + 0.08, 0.62, 0.78 - top - 0.10])
    style(ax, grid_axis="x")
    names = ["(1) Fee income\nNasdaq VAR", "(2) PPNR\nunemployment VAR", "(3) Net interest income\nBayesian VAR (level)"]
    ins = [86.2, 44.3, 89.5]
    adj = ["84.9", "39.3", "86.0"]
    oos = [-16.7, 5.7, 0.8]
    y = [2, 1, 0]
    h = 0.34
    b1 = ax.barh([v + h / 2 + 0.01 for v in y], ins, h, color=LIGHTBLUE, label="In-sample R²")
    b2 = ax.barh([v - h / 2 - 0.01 for v in y], oos, h, color=BLUE, label="Out-of-sample R², 4 quarters ahead")
    for r, a in zip(b1, adj):
        ax.annotate(f"{r.get_width():.1f}%  (adj. {a}%)", (r.get_width(), r.get_y() + r.get_height() / 2),
                    xytext=(4, 0), textcoords="offset points", va="center", size=11)
    bar_label(ax, b2, lambda v: f"{v:+.1f}%", horizontal=True, size=11)
    ax.set_yticks(y)
    ax.set_yticklabels(names, size=11.5)
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_xlim(-30, 115)
    ax.set_xlabel("R², %")
    ax.legend(loc="lower right", frameon=False, fontsize=11)
    save(fig, "08_r2_in_vs_out_of_sample.png")


# =====================================================================
# 09  VAR decomposition: macro vs bank
# =====================================================================
def chart09():
    fig = frame("VAR: macro shocks explain under 10% of total revenue and cost swings",
                "Forecast-error variance decomposition at 4 quarters, training VAR (fee income is the exception at 26%)", tag="VAR")
    top = card(fig, [
        ("Model", "Block-exogenous VAR(1) on 2009 Q1–2024 Q2 (61 quarters). Macro block: real GDP growth, Nasdaq return, "
                  "Chicago Fed credit conditions (NFCI); bank block: NIR/assets and NIE/assets, or trading (A220) and fee income (C888) "
                  "per assets. Conditional on the 3-month T-bill path; Cholesky order GDP → equity → credit → bank"),
        ("Metrics", "Share of 4-quarter forecast-error variance. Macro share 95% interval: NIR 3.8–22.0%, NIE 6.3–16.4%; "
                    "up to 25.8% / 22.7% under alternative specifications"),
        ("Right panel", "2024 Q3–2026 Q3: NIR/assets above the model's no-shock path by 72.9 bp of assets summed over 9 quarters; "
                        "bank shocks +73.4, macro −0.6. The ratio ended near its 2024 Q2 level, so asset growth explains the dollar rise"),
    ])
    ax = fig.add_axes([0.22, top + 0.08, 0.40, 0.78 - top - 0.12])
    style(ax, grid_axis="x")
    rows = [("Non-interest revenue (NIR)", 1.72, 5.44, 0.04, 92.80),
            ("Non-interest expense (NIE)", 0.62, 8.12, 0.00, 91.26),
            ("Net non-interest (NIR − NIE)", 0.80, 1.05, 0.04, 98.11),
            ("Trading revenue (A220)", 4.73, 1.59, 0.02, 93.66),
            ("Fee income (C888)", 0.04, 25.72, 0.21, 74.04)]
    y = list(range(len(rows)))[::-1]
    left = [0] * len(rows)
    for k, (lab, col) in enumerate([("GDP", AQUA), ("Equity (Nasdaq)", ORANGE), ("Credit (≈0)", VIOLET),
                                    ("Bank's own shocks", LIGHTGRAY)]):
        vals = [r[k + 1] for r in rows]
        ax.barh(y, vals, 0.6, left=left, color=col, label=lab, edgecolor=SURF, linewidth=1.5)
        left = [a + b for a, b in zip(left, vals)]
    for yi, r in zip(y, rows):
        macro = r[1] + r[2] + r[3]
        ax.text(macro + 1, yi, f"macro {macro:.1f}%", va="center", size=10.5)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], size=10.5)
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of 4-quarter forecast-error variance")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncol=4, frameon=False, fontsize=10)
    ax2 = fig.add_axes([0.72, top + 0.08, 0.23, 0.78 - top - 0.12])
    style(ax2)
    b = ax2.bar([0, 1], [-0.6, 73.4], 0.55, color=[ORANGE, LIGHTGRAY])
    bar_label(ax2, b, lambda v: f"{v:+.1f}", size=11.5)
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["GDP + equity\n+ credit", "Bank's own\nshocks"], size=10.5)
    ax2.axhline(0, color=MUTED, lw=1)
    ax2.set_ylim(-10, 85)
    ax2.set_ylabel("bp of assets, summed over 9 quarters")
    ax2.set_title("NIR/assets, 2024 Q3–2026 Q3", loc="left", size=11.5, color=TXT)
    save(fig, "09_var_macro_vs_bank.png")


# =====================================================================
# 10  VAR impulse responses
# =====================================================================
def chart10():
    d = pd.read_csv(ROOT / SOURCES["var_irf"])
    s = d[(d.system == "A") & (d["sample"] == "train") & (d.lags == 1) & (d.scale == "current_assets")
          & (d.variant == "ols") & (d.credit_proxy == "NFCICREDIT") & (d.order == "baseline")]
    fig = frame("VAR: equity moves revenue and costs together, within the quarter",
                "Response of quarterly NIR/assets and NIE/assets to a one-standard-deviation macro shock, bp of assets, 95% band",
                tag="VAR")
    top = card(fig, [
        ("Model", "Same block-exogenous VAR(1) as the variance chart: GDP growth, Nasdaq return, NFCI credit → NIR/assets, NIE/assets; "
                  "training 2009 Q1–2024 Q2; quarter dummies and lagged T-bill change as controls; Cholesky order GDP → equity → credit → bank"),
        ("Scale", "1 bp of assets ≈ $0.12bn per quarter at 2024 Q2 ($1.21tn). One s.d. equity shock = 8.5% Nasdaq quarter. "
                  "Responses die out within 2 quarters; net non-interest (NIR − NIE) barely moves (−0.39 bp on impact)"),
        ("Bands", "Recursive wild bootstrap, 1,999 draws; conditional on the ordering"),
    ])
    shocks = [("GDP", "GDP growth shock"), ("Equity", "Equity (Nasdaq) shock"), ("Credit", "Credit-conditions shock")]
    targets = [("NIR", "Revenue (NIR)", BLUE), ("NIE", "Expense (NIE)", ORANGE)]
    for j, (sh, stitle) in enumerate(shocks):
        ax = fig.add_axes([0.07 + j * 0.31, top + 0.08, 0.26, 0.78 - top - 0.14])
        style(ax)
        for t, tl, col in targets:
            z = s[(s.target == t) & (s.shock == sh)].sort_values("horizon")
            off = -0.08 if t == "NIR" else 0.08
            ax.fill_between(z.horizon + off, z.lo95, z.hi95, color=col, alpha=0.15, lw=0)
            ax.plot(z.horizon + off, z.estimate, color=col, lw=2, marker="o", ms=4, label=tl)
        ax.axhline(0, color=MUTED, lw=1)
        ax.set_ylim(-2.2, 3.4)
        ax.set_xticks(range(0, 9, 2))
        ax.set_xlabel("Quarters after shock")
        ax.set_title(stitle, loc="left", size=12, weight="bold", color=TXT)
        if j == 0:
            ax.set_ylabel("bp of assets")
            ax.legend(loc="lower left", bbox_to_anchor=(0, 1.08), ncol=2, frameon=False, fontsize=10.5)
    save(fig, "10_var_impulse_responses.png")


# =====================================================================
# 11  VAR screen of 44 variables
# =====================================================================
def chart11():
    fig = frame("VAR screen: 44 macro and balance-sheet variables, no robust driver",
                "Number of tests at each stage (ranges = three specification runs)", tag="VAR")
    top = card(fig, [
        ("Model", "Block-exogenous VAR, one candidate (or pair) at a time ahead of a bank block: NIR + NIE, PPNR, or fee income, "
                  "each per total assets. One lag, quarter dummies, expanding window, 26 rolling origins 2017 Q1–2023 Q2"),
        ("Candidates", "Term spread 10y−3m, output gaps (CBO, Hamilton, HP), GDP growth and level, deviation from trend, "
                       "MS total assets and balance-sheet lines, equity indices, credit spreads, unemployment, rates, inflation"),
        ("Test", "Nested OLS F-test (Granger-type) that the candidate's lags add to the bank block; Benjamini–Hochberg and Benjamini–Yekutieli "
                 "control the false-discovery rate. Forecast check: bank-only VAR 4-quarter OOS R² vs no-change NIR 38.4%, NIE 34.2%; "
                 "PPNR below no-change"),
    ])
    ax = fig.add_axes([0.08, top + 0.08, 0.84, 0.78 - top - 0.10])
    style(ax)
    stages = ["Tests run", "Nominally significant\n(p < 0.05)", "Expected by\nchance alone",
              "Survive Benjamini–\nHochberg (FDR 5%)", "Survive Benjamini–\nYekutieli (stricter)"]
    lo = [200, 14, 10, 1, 0]
    hi = [220, 26, 11, 1, 0]
    cols = [GRAY, BLUE, LIGHTGRAY, BLUE, BLUE]
    x = list(range(len(stages)))
    ax.bar(x, lo, 0.55, color=cols)
    ax.bar(x, [h - l for h, l in zip(hi, lo)], 0.55, bottom=lo, color=cols, alpha=0.45)
    for i, (l, h) in enumerate(zip(lo, hi)):
        lab = f"{l}" if l == h else f"{l}–{h}"
        yv = h * 1.15 if h > 0 else 0.6
        ax.text(i, yv, lab, ha="center", va="bottom", size=14, weight="bold")
    ax.text(3, 1.9, "CBO natural unemployment rate\n(unstable, likely spurious)", ha="center", va="bottom", size=10, color=SEC)
    ax.set_xticks(x)
    ax.set_xticklabels(stages, size=11)
    ax.set_yscale("log")
    ax.set_ylim(0.5, 400)
    ax.set_yticks([1, 10, 100])
    ax.set_yticklabels(["1", "10", "100"])
    ax.set_ylabel("Number of tests (log scale)")
    save(fig, "11_var_screen_44_variables.png")


# =====================================================================
# 12  Interest VAR: gross vs net
# =====================================================================
def chart12():
    fig = frame("Interest VAR: rates drive gross interest, but income and expense cancel in NII",
                "Bayesian VAR: variance shares at 4 quarters (left) and response to a +100 bp parallel rate shift (right)", tag="VAR")
    top = card(fig, [
        ("Model", "Bayesian VAR on quarterly changes, 2009–2024 Q2 (59 quarters). Rates: 3-month, 10-year, fed funds, curve slope. "
                  "Balance sheet: deposit share, loans, asset growth, repo, trading assets/liabilities. Interest: II/assets, IE/assets "
                  "(NII = II − IE)"),
        ("Fit", "In-sample R² on changes: II 72.7%, IE 79.6%, NII 37.4% (adj. 16.5%)"),
        ("Forecast", "4-quarter NII OOS R² vs no-change: this VAR +0.8%; F's damped-margin engine +18.9%; best model "
                     "(10-year margin VAR) +63.7%; 20 origins 2017 Q2–2022 Q1"),
    ])
    ax = fig.add_axes([0.15, top + 0.08, 0.42, 0.78 - top - 0.12])
    style(ax, grid_axis="x")
    rows = [("Interest income (II)", 83.7, 4.8, 11.5), ("Interest expense (IE)", 85.7, 3.2, 11.1),
            ("Net interest income (NII)", 7.8, 20.8, 71.3)]
    y = [2, 1, 0]
    left = [0, 0, 0]
    for k, (lab, col) in enumerate([("Rates", BLUE), ("Balance sheet", ORANGE), ("Bank's own interest shocks", LIGHTGRAY)]):
        vals = [r[k + 1] for r in rows]
        bars = ax.barh(y, vals, 0.6, left=left, color=col, label=lab, edgecolor=SURF, linewidth=1.5)
        if k == 0:
            for r, v, row in zip(bars, vals, rows):
                if v >= 15:
                    ax.text(v / 2, r.get_y() + r.get_height() / 2, f"rates {v:.1f}%", va="center", ha="center",
                            size=11, color="white", weight="bold")
                else:
                    ax.text(v + row[2] + 2, r.get_y() + r.get_height() / 2, f"rates only {v:.1f}%",
                            va="center", ha="left", size=11, weight="bold")
        left = [a + b for a, b in zip(left, vals)]
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], size=11)
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of 4-quarter forecast-error variance")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncol=3, frameon=False, fontsize=10)
    ax2 = fig.add_axes([0.66, top + 0.08, 0.29, 0.78 - top - 0.12])
    style(ax2)
    b = ax2.bar([0, 1, 2], [53, 57, -3.7], 0.55, color=[BLUE, BLUE, DARK])
    ax2.errorbar([2], [-3.7], yerr=[[4.2], [6.8]], fmt="none", ecolor=SEC, elinewidth=1.2, capsize=4)
    bar_label(ax2, b[:2], lambda v: f"+{v:.0f} bp", size=11.5)
    ax2.text(2, 8, "−3.7 bp\n[−7.9, +3.1]", ha="center", size=11)
    ax2.set_xticks([0, 1, 2])
    ax2.set_xticklabels(["Interest\nincome margin", "Interest\nexpense margin", "Net interest\nmargin"], size=10.5)
    ax2.axhline(0, color=MUTED, lw=1)
    ax2.set_ylim(-15, 70)
    ax2.set_ylabel("Annualized bp, by the 4th quarter")
    save(fig, "12_interest_var_gross_vs_net.png")


# =====================================================================
# 13  NII forecast comparison
# =====================================================================
def chart13():
    fig = frame("The new interest VARs did not beat the existing NII models",
                "Net interest income, 4 quarters ahead: RMSE in USD m (lower is better) and out-of-sample R² vs no-change",
                tag="VAR")
    top = card(fig, [
        ("Sample", "Training only: 32-quarter rolling window, 20 origins 2017 Q2–2022 Q1; assets frozen at each origin; quarterly dollar NII"),
        ("Models", "10-year margin VAR: net interest margin + 10-year Treasury.  NII ensemble: average of simple rate–margin models.  "
                   "F's engine: damped margin change (25% of predicted change).  New: rates-only VAR; deposit VAR (rates + deposit share); "
                   "VARX with survey rate paths; full Bayesian VAR (rates + balance sheet + margins)"),
    ])
    ax = fig.add_axes([0.36, top + 0.07, 0.48, 0.80 - top - 0.10])
    style(ax, grid_axis="x")
    rows = [("10-year margin VAR (earlier work)", 223, "+63.7%", BLUE),
            ("NII ensemble (earlier work)", 240, "+58.1%", BLUE),
            ("New: direct VARX, deposits + loans, flat rates", 251, "–", ORANGE),
            ("New: tight Bayesian VARX, flat rates", 253, "+53.4%", ORANGE),
            ("New: deposit VARX, survey rates", 261, "+50.2%", ORANGE),
            ("New: rates-only VAR", 263, "+49.4%", ORANGE),
            ("New: deposit VAR", 279, "+43.4%", ORANGE),
            ("Damped margin (model F's NII engine)", 334, "+18.9%", DARK),
            ("New: full Bayesian VAR", 369, "+0.8%", ORANGE),
            ("No-change NII", 370, "0", GRAY)]
    y = list(range(len(rows)))[::-1]
    bars = ax.barh(y, [r[1] for r in rows], 0.62, color=[r[3] for r in rows])
    bar_label(ax, bars, lambda v: f"${v:.0f}m", horizontal=True, size=10.5)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], size=10.5)
    ax.set_xlim(0, 430)
    ax.set_xlabel("4-quarter-ahead RMSE, USD m")
    ax.text(1.10, 1.01, "OOS R² vs\nno-change", transform=ax.transAxes, ha="center", va="bottom", size=10, weight="bold", color=SEC)
    for yi, r in zip(y, rows):
        ax.text(1.10, yi, r[2], transform=ax.get_yaxis_transform(), ha="center", va="center", size=10.5)
    save(fig, "13_nii_forecast_models.png")


# =====================================================================
# 14  Using F for scenarios (Fed 2026)
# =====================================================================
def chart14():
    c = pd.read_csv(ROOT / SOURCES["fed2026"])
    fig = frame("Using F for a scenario: the Fed's 2026 stress paths",
                "Cumulative 9-quarter PPNR, USD bn (left) and what moves it from baseline to severely adverse (right)", tag="FORECASTING")
    top = card(fig, [
        ("You supply", "Fed 2026 domestic paths for 2026 Q1–2028 Q1: 3-month and 10-year Treasury, real GDP growth, equity index, "
                       "CRE prices, CPI; BBB spread mapped to the credit index; unemployment mapped to the vacancy ratio. "
                       "2024 Q3–2025 Q4 bridged with 2025 baseline values"),
        ("Held fixed", "Coefficients from 2024 Q2; Morgan Stanley assets and liabilities at 2024 Q2 ($1.21tn, vs $1.69tn actual in 2026 Q3) — "
                       "one reason F's baseline sits below the Fed's severe figure. GDP (+2.49) and CRE (−5.42) come from insignificant coefficients"),
        ("Read with care", "Severe PPNR is very sensitive to how spreads and unemployment are mapped into F (range $13.2bn without "
                           "those links to −$0.4bn with both). The Fed's own severe projection for MS is $41.9bn"),
    ])
    ax = fig.add_axes([0.08, top + 0.08, 0.36, 0.78 - top - 0.12])
    style(ax)
    labs = ["F baseline", "F severe,\nno spread/labor link", "F severe,\nwith both links", "Fed's severe\nprojection for MS"]
    vals = [31.33, 13.24, -0.41, 41.9]
    b = ax.bar(range(4), vals, 0.6, color=[BLUE, LIGHTBLUE, ORANGE, GRAY])
    bar_label(ax, b, lambda v: ("−" if v < 0 else "") + f"${abs(v):.1f}bn", size=11)
    ax.axhline(0, color=MUTED, lw=1)
    ax.set_xticks(range(4))
    ax.set_xticklabels(labs, size=10)
    ax.set_ylim(-5, 50)
    ax.set_ylabel("Cumulative 9-quarter PPNR, USD bn")
    ax2 = fig.add_axes([0.62, top + 0.08, 0.33, 0.78 - top - 0.12])
    style(ax2, grid_axis="x")
    c = c.sort_values("PPNR")
    yy = list(range(len(c)))
    cols = [RED if v < 0 else BLUE for v in c["PPNR"]]
    bars = ax2.barh(yy, c["PPNR"], 0.6, color=cols)
    bar_label(ax2, bars, lambda v: f"{v:+.2f}", horizontal=True, size=10.5)
    ax2.set_yticks(yy)
    ax2.set_yticklabels(c["Channel"].tolist(), size=10.5)
    ax2.axvline(0, color=MUTED, lw=1)
    ax2.set_xlim(-19, 6)
    ax2.set_xlabel("Contribution to the −$31.7bn change, USD bn")
    ax2.set_title("Baseline → severe (with both links), by input channel", loc="left", size=11.5, color=TXT)
    save(fig, "14_scenario_use_fed_2026.png")


# =====================================================================
# 15  Realistic accuracy and next steps
# =====================================================================
def chart15():
    fig = frame("What accuracy to expect, and what we do next",
                "Planning ranges for PPNR MAPE by forecast type vs what we measured", tag="NEXT STEPS")
    top = card(fig, [
        ("Ranges", "Our planning ranges from the training backtests and the literature (Guerrieri–Welch; Bolotnyy–Edge–Guerrieri), "
                   "to be checked against no-change on new quarters; a large regime shift can push errors above them"),
        ("Measured", "Model F: training MAPE 19.2% (180 forecasts, chosen on this sample, so optimistic); test MAPE 40.3% (9 quarters). "
                     "No-change: test 27.2%"),
        ("Next step", "Live log: from each new quarter's data, freeze F, challengers and no-change before Morgan Stanley reports; "
                      "first freeze before MS reports 2026 Q4 on 14 Jan 2027 (a nowcast for 2026 Q4, forecasts for 2027 Q1 onward). Add an asset-path input to F"),
    ])
    ax = fig.add_axes([0.25, top + 0.08, 0.68, 0.78 - top - 0.10])
    style(ax, grid_axis="x")
    rows = [("Just before earnings\n(peer results known)", 10, 12), ("1 quarter ahead, rolling", 12, 20),
            ("Fixed 9-quarter path", 20, 30)]
    y = [2, 1, 0]
    for yi, (lab, lo, hi) in zip(y, rows):
        ax.barh(yi, hi - lo, 0.5, left=lo, color=LIGHTBLUE)
        ax.text(hi + 0.6, yi, f"{lo}–{hi}%", va="center", size=11.5, weight="bold")
    for v, lab, col in [(19.2, "F training\n19.2%", BLUE), (27.2, "No-change\ntest 27.2%", GRAY), (40.3, "F test\n40.3%", ORANGE)]:
        ax.scatter([v], [0], s=110, color=col, zorder=3, edgecolor=SURF, linewidth=2)
        ax.annotate(lab, (v, 0), xytext=(0, -30), textcoords="offset points", ha="center", va="top", size=10)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], size=11.5)
    ax.set_xlim(0, 45)
    ax.set_ylim(-0.9, 2.5)
    ax.set_xlabel("PPNR MAPE, %")
    save(fig, "15_accuracy_expectations_next_steps.png")


# =====================================================================
# A1  Management claims: explanatory power
# =====================================================================
def chartA1():
    fig = frame("Appendix: what the banks say partly holds up as explanation",
                "Adjusted R² of the training regression without → with the driver management cites (2009–2024 Q2)", tag="APPENDIX")
    top = card(fig, [
        ("Program", "Drivers cited in Morgan Stanley and peer earnings commentary (GS, JPM, BAC, C, Schwab); 39 tests registered before "
                    "estimation. Multiple-testing (this program pre-registered q ≤ 0.10, the VAR screen used 5%): Benjamini–Hochberg keeps 3; the stricter Benjamini–Yekutieli keeps 0"),
        ("Regressions", "Compensation: comp. expense on same-quarter net revenue.  Industry cycle: change in MS NIR on peers' IB + Equities "
                        "YoY growth.  Peer IB: MS IB revenue on peer IB revenue.  Trading and NII: claimed market and balance-sheet drivers"),
        ("Forecasting", "None of 24 forecasting tests met the adoption rule (≥5% lower MAE and positive R² vs every benchmark)"),
    ])
    ax = fig.add_axes([0.33, top + 0.08, 0.40, 0.78 - top - 0.10])
    style(ax, grid_axis="x")
    rows = [("Compensation follows revenue\n+$0.24 per $1 net revenue (n = 60)", 0.26, 0.52, "p = 0.005 · survives BH"),
            ("Industry capital-markets cycle\npeers' IB + Equities (n = 34)", 0.41, 0.53, "p = 0.005 · survives BH"),
            ("Peer IB revenue → MS investment banking", -0.01, 0.25, "p = 0.019 · fails BH"),
            ("Trading ← market volume, volatility", None, None, "p = 0.51 · not supported"),
            ("NII ← rates, deposit mix, lending", None, None, "p = 0.95 · not supported;\nslopes changed between eras")]
    y = list(range(len(rows)))[::-1]
    for yi, r in zip(y, rows):
        if r[1] is None:
            ax.text(0.0, yi, "no explanatory gain", va="center", size=10.5, color=MUTED)
        else:
            ax.plot([r[1], r[2]], [yi, yi], color=GRID, lw=3, zorder=1)
            ax.scatter([r[1]], [yi], s=90, color=GRAY, zorder=2, label="Without the driver" if yi == y[0] else None)
            ax.scatter([r[2]], [yi], s=90, color=BLUE, zorder=3, label="With the driver" if yi == y[0] else None)
            ax.annotate(f"{r[1]:.2f}", (r[1], yi), xytext=(0, 10), textcoords="offset points", ha="center", size=10, color=SEC)
            ax.annotate(f"{r[2]:.2f}", (r[2], yi), xytext=(0, 10), textcoords="offset points", ha="center", size=10.5, weight="bold")
        ax.text(1.04, yi, r[3], transform=ax.get_yaxis_transform(), va="center", size=10.5)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], size=10.5)
    ax.set_xlim(-0.1, 0.65)
    ax.set_ylim(-0.6, len(rows) - 0.3)
    ax.set_xlabel("Adjusted R²")
    ax.legend(loc="upper left", frameon=False, fontsize=10.5)
    save(fig, "A1_management_claims_explanation.png")


# =====================================================================
# A2  Management claims on the test period
# =====================================================================
def chartA2():
    fig = frame("Appendix: as forecasts, the cited drivers add little",
                "Best models frozen on training, scored on 2024 Q3–2026 Q3 (descriptive: period already used for F)", tag="APPENDIX")
    top = card(fig, [
        ("9-quarter PPNR", "F with compensation set by the $0.24 revenue link. OOS R² vs no-change −0.95; vs F: 3 wins, 4 losses, 2 ties"),
        ("NII 4 quarters", "NII base model + cited block (rates, deposit mix, lending, balance sheet), 9 origins. OOS R² vs no-change +0.69; "
                           "the cited block adds 4.6% (better in 5 of 9 quarters)"),
        ("Before earnings", "Investment-banking estimate from SEC filings + peer IB results, 9 targets. Lost to the same model without peers. "
                            "Orange = the comparison model in each panel"),
    ])
    panels = [("9-quarter PPNR path", "MAPE, %", [("With driver", 39.9), ("Model F", 40.3), ("No-change", 27.2)], "{:.1f}%"),
              ("NII, 4 quarters ahead", "MAE, USD bn", [("With driver", 0.259), ("Without", 0.271), ("No-change", 0.484)], "{:.3f}"),
              ("IB estimate before earnings", "MAE, USD bn", [("With peers", 0.222), ("Without", 0.179), ("No-change", 0.245)], "{:.3f}")]
    for j, (title, ylab, bars, fmt) in enumerate(panels):
        ax = fig.add_axes([0.07 + j * 0.31, top + 0.08, 0.25, 0.78 - top - 0.14])
        style(ax)
        b = ax.bar([0, 1, 2], [v for _, v in bars], 0.6, color=[BLUE, ORANGE, GRAY])
        bar_label(ax, b, lambda v, f=fmt: f.format(v), size=11)
        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels([n for n, _ in bars], size=10)
        ax.set_ylim(0, max(v for _, v in bars) * 1.2)
        ax.set_title(title, loc="left", size=12.5, weight="bold", color=TXT)
        ax.set_ylabel(ylab)
    save(fig, "A2_management_claims_test.png")


# =====================================================================
# PDF: cover + all charts in presentation order
# =====================================================================
CONTENTS = [
    ("MODEL", ["01  How model F is built", "02  Equations, coefficients and fit", "03  Forecast walkthrough at 2024 Q2"]),
    ("ACCURACY AND TEST", ["04  Accuracy by horizon (training)", "05  Test 2024 Q3–2026 Q3", "06  Where the test error came from",
                           "07  Alternatives tried", "08  R²: in-sample vs out-of-sample"]),
    ("VAR", ["09  Macro vs bank shocks", "10  Impulse responses", "11  Screen of 44 variables", "12  Interest VAR",
             "13  NII forecast models"]),
    ("FORECASTING AND NEXT STEPS", ["14  Scenario use: Fed 2026 stress paths", "15  Accuracy expectations and next steps"]),
    ("APPENDIX", ["A1  Management explanations as drivers", "A2  Management explanations as forecasts"]),
]


def make_pdf(name="MS_PPNR_model_briefing.pdf"):
    from matplotlib.backends.backend_pdf import PdfPages
    pages = sorted(OUT.glob("[0-9][0-9]_*.png")) + sorted(OUT.glob("A[0-9]_*.png"))
    with PdfPages(OUT / name) as pdf:
        fig = plt.figure(figsize=(W, H))
        fig.patch.set_facecolor(SURF)
        fig.text(0.05, 0.86, "Morgan Stanley PPNR forecasting model", size=28, weight="bold", va="top")
        fig.text(0.05, 0.78, "What the model is made of, how it forecasts, how it performed, and what the VARs show",
                 size=15, color=SEC, va="top")
        fig.text(0.05, 0.72, "FR Y-9C PPNR = interest income − interest expense + non-interest income − non-interest expense.  "
                 "\nTraining 2009 Q1–2024 Q2; test 2024 Q3–2026 Q3; 9-quarter horizon from one origin.  27 November 2026",
                 size=11, color=SEC, va="top", linespacing=1.5)
        y = 0.60
        col_x = [0.05, 0.52]
        for i, (sec, items) in enumerate(CONTENTS):
            x = col_x[0] if i < 3 else col_x[1]
            if i == 3:
                y = 0.60
            fig.text(x, y, sec, size=10.5, weight="bold", color=SEC, va="top")
            y -= 0.037
            for it in items:
                fig.text(x, y, it, size=12, va="top")
                y -= 0.032
            y -= 0.02
        pdf.savefig(fig, facecolor=SURF)
        plt.close(fig)
        for pth in pages:
            img = plt.imread(pth)
            fig = plt.figure(figsize=(W, H))
            ax = fig.add_axes([0, 0, 1, 1])
            ax.imshow(img)
            ax.axis("off")
            pdf.savefig(fig, facecolor=SURF)
            plt.close(fig)
    print("wrote", name, "with", len(pages) + 1, "pages")


if __name__ == "__main__":
    for old in OUT.glob("*.png"):
        old.unlink()
    for fn in (chart01, chart02, chart03, chart04, chart05, chart06, chart07, chart08, chart09,
               chart10, chart11, chart12, chart13, chart14, chart15, chartA1, chartA2):
        fn()
    make_pdf()
