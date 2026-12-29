"""
visualization.py
================
All figures in the repository are produced by this module, which is called by both
`run_analysis.py` and the notebook.

Figure specification
--------------------
* Width: figures are drawn at the A4 text-block width (`A4_W`, 1 in margins) and
  placed at that width, so type prints at its nominal size.
* Minimum text size: 8 pt.
* All text is black. Grey is used only for reference lines and for coefficients
  below the significance cut-off.
* Categorical fills are opaque.
* Panels are lettered `A:`, `B:`, `C:`, `D:`.
* Bars are ordered by magnitude, descending.
* Output: PNG at 400 dpi and SVG.
* Likert agreement uses a single-hue ordinal ramp (light = Strongly Disagree,
  dark = Strongly Agree) that remains readable in greyscale. Correlations use a
  diverging ramp with a neutral zero.

Authors: P.S.U. Eneche and C.C. Okafor
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from scipy import stats as _st

import satisfaction_analysis as sa

# --------------------------------------------------------------------------- #
# Page geometry (inches) - figures are sized against the A4 text block
# --------------------------------------------------------------------------- #
# Figures are authored at the width they are PLACED at in the manuscript, so
# the type size is unchanged when they are embedded. A4 is 8.27in wide. With
# the 1in margins used by the manuscript template the usable text block is 6.27in.
A4_W = 6.27          # A4 text block width (A4 minus 1in margins each side)
HALF_A4_H = 4.85     # half the A4 text block height

# --------------------------------------------------------------------------- #
# Design tokens
# --------------------------------------------------------------------------- #
SURFACE = "#ffffff"
INK = "#000000"              # ALL text - ticks, labels, annotations, titles
REFERENCE = "#6f6e6a"        # threshold / cut-off / zero lines ONLY
BELOW_CUTOFF = "#8d8c87"     # forest marks below the significance cut-off
GRIDLINE = "#dcdbd4"

ACCENT = "#1f6fd0"           # rich primary blue
ACCENT_DEEP = "#0d366b"

# Single-hue ordinal ramp (validated: monotone lightness, adjacent steps >= 0.06
# apart, light end clears 2:1 on the surface).
LIKERT_RAMP = ["#9ec5f4", "#5598e7", "#1f6fd0", "#1c5cab", "#0d366b"]
LIKERT_LABELS = ["Strongly Disagree", "Disagree", "Not Sure",
                 "Agree", "Strongly Agree"]

DIVERGING = mpl.colors.LinearSegmentedColormap.from_list(
    "study_diverging",
    ["#0d366b", "#1f6fd0", "#9ec5f4", "#f4f3f0",
     "#eda28f", "#c9453c", "#7a1f1d"])

SIG_ALPHA = 0.05

# Type sizes are real printed points because the figures are embedded 1:1.
FS_MIN = 8.0        # never go below this
FS_TICK = 8.5
FS_LABEL = 9.0
FS_PANEL = 10.0
FS_SUPTITLE = 11.5

PANEL_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Short construct names for panels too narrow to carry the full label. Used only
# in titles. The caption and the axis labels supply the full meaning.
VARIABLE_TITLES = {
    "Density": "Residential density",
    "Gender": "Gender",
    "AgeGroup": "Age group",
    "Marital": "Marital status",
    "HouseType": "Dwelling type",
    "HomeRental": "Tenure",
    "EducationLevel": "Education",
    "Employment": "Employment",
    "MonthlyIncome": "Monthly income",
    "Persons": "Household size",
}

SHORT_COMPONENT = {
    "Consumer satisfaction": "Consumer satisfaction",
    "Post-subsidy removal behaviour": "Post-subsidy removal behaviour",
    "Perceived impact": "Perceived impact",
    "Renewable-energy perceptions, intentions and uptake readiness":
        "Renewable-energy index",
}

# Full construct names, broken over two lines where a panel is too narrow for
# one. These are the names the manuscript uses.
FIGURE_COMPONENT = {
    "Consumer satisfaction": "Consumer satisfaction",
    "Post-subsidy removal behaviour": "Post-subsidy removal behaviour",
    "Perceived impact": "Perceived impact",
    "Renewable-energy perceptions, intentions and uptake readiness":
        "Renewable-energy perceptions,\nintentions and uptake readiness",
}

# The same names for the four-panel figures, where each title shares a column
# with the panel beside it and the behaviour name also has to wrap.
PANEL_COMPONENT = {
    **FIGURE_COMPONENT,
    "Post-subsidy removal behaviour": "Post-subsidy removal\nbehaviour",
}

# Predictor labels are compacted so they stay on one line and leave the plotting
# rectangle enough width. The variable-name prefixes are shortened too: they
# repeat on every row, and the category that follows disambiguates them.
_ABBREV = [
    (r"^HouseType:", "House:"),
    (r"^HomeRental:", "Tenure:"),
    (r"^Employment:", "Job:"),
    (r"^EducationLevel$", "Education"),
    (r"^MonthlyIncome$", "Income"),
    (r"^AgeGroup$", "Age group"),
    (r"^Persons$", "Household size"),
    (r",000", "k"),
    (r"Years and Above", "y+"),
    (r" Years", " y"),
    (r"Detached/ ?Semi-detached", "Det./Semi-det."),
    (r"1 Bedroom Flat \(self-Con\)", "1-Bed Flat"),
    (r"2-4 Bedroom Flat", "2-4 Bed Flat"),
    (r"Civil/ ?Public Servant", "Civil/Public Servant"),
    (r"High-Density Layouts", "High Density"),
    (r"Low-Density Layouts", "Low Density"),
    (r"\s+", " "),
]


def short_label(text: str) -> str:
    """Compact a category label so it stays on one line."""
    for pattern, repl in _ABBREV:
        text = re.sub(pattern, repl, text)
    return text.strip()


def apply_style():
    """Global matplotlib style. Called by every figure function."""
    mpl.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": FS_TICK,
        "text.color": INK,
        "axes.labelcolor": INK,
        "axes.labelsize": FS_LABEL,
        "axes.titlesize": FS_PANEL,
        "axes.titlecolor": INK,
        "axes.edgecolor": "#4a4945",
        "axes.linewidth": 0.8,
        "xtick.color": INK,
        "ytick.color": INK,
        "xtick.labelcolor": INK,
        "ytick.labelcolor": INK,
        "xtick.labelsize": FS_TICK,
        "ytick.labelsize": FS_TICK,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "xtick.major.size": 2.5,
        "ytick.major.size": 2.5,
        "grid.color": GRIDLINE,
        "grid.linewidth": 0.6,
        "legend.frameon": False,
        "legend.fontsize": FS_LABEL,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "svg.fonttype": "none",     # keep text as text in the SVG
    })


def _panel_title(ax, letter, text, pad=4, loc="left", size=None):
    """Lettered panel title: 'A: Consumer Satisfaction'.

    `loc="center"` centres the title over the plotting area. Use it where long
    y-tick labels move the axes to the right and a left-aligned title would be
    clipped.
    """
    ax.set_title(f"{letter}: {text}", fontsize=size or FS_PANEL, color=INK,
                 weight="bold", loc=loc, pad=pad)


def _grid(ax, axis="x"):
    ax.grid(axis=axis, alpha=1.0, zorder=0)
    ax.set_axisbelow(True)


def save(fig, outstem, formats=("png", "svg")):
    """Write a figure as 400 dpi PNG and vector SVG. Returns the paths.

    `bbox_inches="tight"` is not used, because it changes the figure size and
    therefore the printed type size.
    """
    paths = []
    for ext in formats:
        p = f"{outstem}.{ext}"
        fig.savefig(p, dpi=400, facecolor=SURFACE)
        paths.append(p)
    return paths


# --------------------------------------------------------------------------- #
# Figure 1 - sample profile
# --------------------------------------------------------------------------- #
def fig_sample_profile(df, meta, outstem=None):
    """Demographic composition of the achieved sample.

    Single-series magnitude, so one rich hue and no legend. Every panel is sorted
    by frequency, descending, so the modal category comes first."""
    apply_style()
    variables = ["Density", "Gender", "AgeGroup", "Marital", "HouseType",
                 "HomeRental", "EducationLevel", "Employment", "MonthlyIncome"]
    fig, axes = plt.subplots(3, 3, figsize=(A4_W, 7.8))

    for i, (ax, var) in enumerate(zip(axes.ravel(), variables)):
        counts = df[var].value_counts().sort_values(ascending=True)
        labels = [short_label(sa.pretty_label(f"{var}_{v}", meta)
                              .split(": ", 1)[-1]) for v in counts.index]
        ys = np.arange(len(counts))
        ax.barh(ys, counts.values, height=0.72, color=ACCENT, zorder=3)
        ax.set_yticks(ys)
        ax.set_yticklabels(labels, fontsize=FS_TICK)
        pad = counts.max() * 0.02
        for y, n in zip(ys, counts.values):
            ax.text(n + pad, y, f"{n} ({100 * n / len(df):.0f}%)",
                    va="center", fontsize=FS_MIN, color=INK)
        ax.set_xlim(0, counts.max() * 1.62)
        _panel_title(ax, PANEL_LETTERS[i], VARIABLE_TITLES.get(var, var),
                     loc="center", size=FS_PANEL - 0.5)
        ax.set_xlabel("Respondents", fontsize=FS_LABEL)
        _grid(ax)

    fig.suptitle(f"Sample profile (n = {len(df)})", fontsize=FS_SUPTITLE,
                 weight="bold", color=INK, x=0.006, ha="left", y=0.996)
    fig.tight_layout(rect=[0.005, 0.004, 0.982, 0.968], w_pad=1.4, h_pad=1.5)
    if outstem:
        save(fig, outstem)
    return fig


# --------------------------------------------------------------------------- #
# Figure 2 - item-level Likert distributions
# --------------------------------------------------------------------------- #
def fig_likert_distributions(df, outstem=None):
    """Per-item response distribution for all four constructs.

    100% stacked bars on an ordinal single-hue ramp: darker = stronger agreement,
    which stays readable in greyscale.

    Items are ordered by mean score, highest at the top, and the mean is printed to
    the right of each bar. Item codes on the y-axis refer to the codebook.
    """
    apply_style()
    fig, axes = plt.subplots(2, 2, figsize=(A4_W, 7.3))

    for i, (ax, (label, composite)) in enumerate(
            zip(axes.ravel(), sa.COMPONENTS.items())):
        # highest mean first. invert_yaxis then puts it at the top of the panel
        items = sorted(sa.ITEMS[composite],
                       key=lambda it: df[it].mean(), reverse=True)
        for yi, item in enumerate(items):
            s = df[item].dropna()
            left = 0.0
            for value in range(5):
                width = 100 * (s == value + 1).sum() / len(s)
                if width <= 0:
                    continue
                ax.barh(yi, width, left=left, height=0.72,
                        color=LIKERT_RAMP[value], zorder=3,
                        edgecolor=SURFACE, linewidth=0.7)
                if width >= 8:
                    ax.text(left + width / 2, yi, f"{width:.0f}",
                            ha="center", va="center", fontsize=FS_MIN,
                            color="#ffffff" if value >= 2 else INK, zorder=4)
                left += width
            ax.text(102.5, yi, f"{s.mean():.2f}", ha="left", va="center",
                    fontsize=FS_MIN, color=INK, zorder=4)
        ax.set_yticks(np.arange(len(items)))
        ax.set_yticklabels(items, fontsize=FS_TICK)
        ax.invert_yaxis()
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.spines["right"].set_visible(False)
        ax.set_xlabel("Percentage of respondents", fontsize=FS_LABEL)
        ax.text(102.5, -1.0, "Mean", ha="left", va="center",
                fontsize=FS_MIN, color=INK, weight="bold")
        _panel_title(ax, PANEL_LETTERS[i], PANEL_COMPONENT.get(label, label))
        _grid(ax)

    # The legend carries the numeric scale as well as the wording, so a reader
    # can map a bar segment onto the 1-5 value the item means are computed from.
    handles = [Patch(facecolor=c, label=f"{v} {l}")
               for v, (c, l) in enumerate(zip(LIKERT_RAMP, LIKERT_LABELS), 1)]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False,
               fontsize=FS_LABEL, bbox_to_anchor=(0.5, 0.004),
               handlelength=1.4, columnspacing=1.2)
    fig.suptitle("Item-level response distributions", fontsize=FS_SUPTITLE,
                 weight="bold", color=INK, x=0.006, ha="left", y=0.996)
    fig.tight_layout(rect=[0.005, 0.030, 0.972, 0.968], w_pad=2.0, h_pad=1.8)
    if outstem:
        save(fig, outstem)
    return fig


# --------------------------------------------------------------------------- #
# Figure 3 - construct summary
# --------------------------------------------------------------------------- #
def fig_construct_summary(df, reliability, outstem=None):
    """Each construct's mean with a 95% CI against the scale midpoint, ordered
    descending."""
    apply_style()
    fig, ax = plt.subplots(figsize=(A4_W, 2.9))

    rows = []
    for label, composite in sa.COMPONENTS.items():
        s = df[composite].dropna()
        m, se = s.mean(), s.std(ddof=1) / np.sqrt(len(s))
        alpha = float(reliability.loc[reliability["construct"] == label,
                                      "cronbach_alpha"].iloc[0])
        rows.append((label, m, m - 1.96 * se, m + 1.96 * se, alpha))
    rows.sort(key=lambda r: r[1])

    ys = np.arange(len(rows))
    for y, (_, m, lo, hi, _a) in zip(ys, rows):
        ax.plot([lo, hi], [y, y], color=ACCENT, lw=1.8,
                solid_capstyle="round", zorder=3)
        ax.scatter(m, y, s=34, color=ACCENT, edgecolor=SURFACE, lw=0.8,
                   zorder=4)
        ax.text(hi + 0.045, y, f"{m:.2f}", va="center", fontsize=FS_TICK,
                color=INK, weight="bold")

    ax.axvline(3, color=REFERENCE, ls="--", lw=0.9, zorder=2)
    ax.text(3.02, len(rows) - 0.42, "scale midpoint", fontsize=FS_MIN,
            color=INK, va="center", ha="left")
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{FIGURE_COMPONENT.get(l, l)}  (α = {a:.2f})"
                        for l, _m, _lo, _hi, a in rows], fontsize=FS_TICK)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlim(1, 5.3)
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_xticklabels(["1\nStrongly\nDisagree", "2\nDisagree", "3\nNot Sure",
                        "4\nAgree", "5\nStrongly\nAgree"], fontsize=FS_MIN)
    ax.set_xlabel("Construct mean (95% CI)", fontsize=FS_LABEL, labelpad=3)
    # Anchored to the figure, not the axes: the construct names push the axes
    # to the right, and an axes-anchored title then runs off the canvas.
    fig.suptitle(f"Where the sample sits on each component (n = {len(df)})",
                 fontsize=FS_SUPTITLE, weight="bold", color=INK, x=0.006,
                 ha="left", y=0.985)
    _grid(ax)
    fig.tight_layout(rect=[0.005, 0.005, 0.995, 0.955])
    if outstem:
        save(fig, outstem)
    return fig


# --------------------------------------------------------------------------- #
# Figure 4 - construct correlations
# --------------------------------------------------------------------------- #
def fig_construct_correlations(df, outstem=None):
    """Correlations among the four components. Cell size is set from the text
    size."""
    apply_style()
    corr = sa.component_correlations(df)
    n = len(corr)

    # The full square matrix is shown so that every component is labelled on both
    # axes. The diagonal is masked - it is always 1.00 and carries no information.
    masked = np.ma.masked_where(np.eye(n, dtype=bool), corr.values)

    # Cell size is pinned in inches so the boxes stay proportional to the 7pt
    # numbers inside them, rather than stretching to fill the axes.
    cell = 0.72
    fig, ax = plt.subplots(figsize=(cell * n + 2.7, cell * n + 1.85))
    im = ax.imshow(masked, cmap=DIVERGING, vmin=-1, vmax=1, aspect="equal")

    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels([SHORT_COMPONENT.get(c, c) for c in corr.columns],
                       fontsize=FS_MIN, rotation=22, ha="right",
                       rotation_mode="anchor")
    ax.set_yticklabels([SHORT_COMPONENT.get(c, c) for c in corr.index],
                       fontsize=FS_MIN)

    for i in range(n):
        for j in range(n):
            if i == j:
                ax.text(j, i, "—", ha="center", va="center",
                        fontsize=FS_TICK, color=INK)
                continue
            v = corr.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                    fontsize=FS_TICK, weight="bold",
                    color="#ffffff" if abs(v) > 0.45 else INK)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(n + 1) - 0.5, minor=True)
    ax.set_yticks(np.arange(n + 1) - 0.5, minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=1.4)
    ax.tick_params(which="minor", length=0)
    ax.tick_params(length=0, pad=2.5)

    cb = fig.colorbar(im, ax=ax, shrink=0.70, pad=0.035, aspect=16)
    cb.set_label("Pearson r", fontsize=FS_MIN, color=INK, labelpad=3)
    cb.ax.tick_params(labelsize=FS_MIN, color=INK, labelcolor=INK,
                      length=2, pad=1.5)
    cb.set_ticks([-1, -0.5, 0, 0.5, 1])
    cb.outline.set_visible(False)
    ax.set_title("Correlations among the four components", fontsize=FS_PANEL,
                 weight="bold", color=INK, loc="left", pad=6)
    fig.tight_layout(rect=[0.005, 0.005, 0.995, 0.995])
    if outstem:
        save(fig, outstem)
    return fig


# --------------------------------------------------------------------------- #
# Figure 5 - collinearity
# --------------------------------------------------------------------------- #
def fig_collinearity(vif_table, outstem=None):
    """VIF for every predictor against the threshold, ordered descending."""
    apply_style()
    v = vif_table.sort_values("VIF")
    fig, ax = plt.subplots(figsize=(A4_W, 0.235 * len(v) + 1.15))
    ys = np.arange(len(v))
    ax.barh(ys, v["VIF"], height=0.72, color=ACCENT, zorder=3)
    ax.axvline(sa.VIF_THRESHOLD, color=REFERENCE, ls="--", lw=0.9, zorder=2)
    ax.text(sa.VIF_THRESHOLD + 0.05, -0.35,
            f"threshold = {sa.VIF_THRESHOLD:g}", fontsize=FS_MIN, color=INK,
            va="center")
    for y, val in zip(ys, v["VIF"]):
        ax.text(val + 0.05, y, f"{val:.2f}", va="center", fontsize=FS_MIN,
                color=INK)
    ax.set_yticks(ys)
    ax.set_yticklabels([short_label(p) for p in v["predictor"]],
                       fontsize=FS_TICK)
    ax.set_ylim(-0.75, len(v) - 0.4)
    ax.set_xlim(0, max(sa.VIF_THRESHOLD, v["VIF"].max()) * 1.14)
    ax.set_xlabel("Variance Inflation Factor", fontsize=FS_LABEL)
    ax.set_title("Multicollinearity of the adopted predictor set",
                 fontsize=FS_SUPTITLE, weight="bold", color=INK, loc="left",
                 pad=6)
    _grid(ax)
    fig.tight_layout(rect=[0.005, 0.005, 0.995, 0.995])
    if outstem:
        save(fig, outstem)
    return fig


# --------------------------------------------------------------------------- #
# Figure 6 - the forest grid (half A4)
# --------------------------------------------------------------------------- #
def fig_forest_grid(df, X, meta, outstem=None, components=None):
    """
    Four-panel coefficient forest plot on half an A4 sheet, one panel per
    component. Predictors are sorted by coefficient. Marks above the significance
    cut-off are blue and those below are grey. The legend states the cut-off.
    """
    apply_style()
    components = sa.COMPONENTS if components is None else components
    fig, axes = plt.subplots(2, 2, figsize=(A4_W, 8.4))

    for i, (ax, (label, col)) in enumerate(zip(axes.ravel(),
                                               components.items())):
        model, _ = sa.fit_component(df, X, col)
        ci = model.conf_int()
        rows = sorted([p for p in model.params.index if p != "const"],
                      key=lambda p, m=model: m.params[p])
        ys = np.arange(len(rows))
        for yi, p in zip(ys, rows):
            sig = model.pvalues[p] < SIG_ALPHA
            c = ACCENT if sig else BELOW_CUTOFF
            ax.plot([ci.loc[p, 0], ci.loc[p, 1]], [yi, yi], color=c, lw=1.5,
                    solid_capstyle="round", zorder=3)
            ax.scatter(model.params[p], yi, s=14, color=c, zorder=4,
                       edgecolor=SURFACE, lw=0.5)
        ax.axvline(0, color=REFERENCE, ls="--", lw=0.8, zorder=2)
        ax.set_yticks(ys)
        ax.set_yticklabels([short_label(sa.pretty_label(p, meta))
                            for p in rows], fontsize=FS_MIN)
        ax.set_ylim(-1.4, len(rows) - 0.1)
        # The panel title carries only the letter and name. R2 goes inside the
        # axes. A title long enough to hold both overruns the panel width once
        # the canvas is pinned to the text block, and gets clipped.
        # Right-aligned so a long name extends left over the tick labels, where
        # there is room, instead of past the edge of the canvas.
        _panel_title(ax, PANEL_LETTERS[i], PANEL_COMPONENT.get(label, label),
                     pad=4, loc="right", size=FS_PANEL - 0.5)
        ax.text(0.985, 0.015, f"R² = {model.rsquared:.2f}",
                transform=ax.transAxes, ha="right", va="bottom",
                fontsize=FS_MIN, color=INK)
        ax.set_xlabel("Coefficient (95% CI)", fontsize=FS_LABEL, labelpad=2)
        ax.tick_params(axis="x", pad=1.5)
        _grid(ax)

    legend = [Patch(color=ACCENT, label=f"Significant (p < {SIG_ALPHA:g})"),
              Patch(color=BELOW_CUTOFF, label="Not significant")]
    # The legend sits inside the canvas: with the saved size pinned to figsize,
    # anything placed below y=0 is cropped away rather than expanding the page.
    fig.legend(handles=legend, loc="lower center", ncol=2, frameon=False,
               fontsize=FS_LABEL, bbox_to_anchor=(0.5, 0.004),
               handlelength=1.3, columnspacing=2.0)
    fig.tight_layout(rect=[0.005, 0.030, 0.965, 0.992], w_pad=1.2, h_pad=1.6)
    if outstem:
        save(fig, outstem)
    return fig


# --------------------------------------------------------------------------- #
# Figure 7 - regression diagnostics (half A4)
# --------------------------------------------------------------------------- #
def fig_diagnostics(df, X, outstem=None, components=None):
    """One row per component on half an A4 sheet: residuals vs fitted, normal
    Q-Q, and Cook's distance. The visual counterpart to the diagnostics table."""
    apply_style()
    components = sa.COMPONENTS if components is None else components
    fig, axes = plt.subplots(len(components), 3,
                             figsize=(A4_W, 7.0))

    letter = 0
    for row, (label, col) in zip(axes, components.items()):
        model, diag = sa.fit_component(df, X, col)
        resid, fitted = model.resid, model.fittedvalues

        ax = row[0]
        ax.scatter(fitted, resid, s=5.0, color=ACCENT, edgecolor="none",
                   zorder=3)
        ax.axhline(0, color=REFERENCE, ls="--", lw=0.8, zorder=2)
        ax.set_xlabel("Fitted", fontsize=FS_MIN, labelpad=1.5)
        ax.set_ylabel("Residual", fontsize=FS_MIN, labelpad=1.5)
        _panel_title(ax, PANEL_LETTERS[letter],
                     SHORT_COMPONENT.get(label, label), pad=2.5,
                     loc="center", size=FS_PANEL - 0.5)
        _grid(ax, axis="y")

        ax = row[1]
        (osm, osr), (slope, inter, _) = _st.probplot(resid, dist="norm")
        ax.scatter(osm, osr, s=5.0, color=ACCENT, edgecolor="none", zorder=3)
        ax.plot(osm, slope * osm + inter, color=REFERENCE, lw=0.9, zorder=2)
        ax.set_xlabel("Theoretical quantiles", fontsize=FS_MIN, labelpad=1.5)
        ax.set_ylabel("Ordered resid.", fontsize=FS_MIN, labelpad=1.5)
        _panel_title(ax, PANEL_LETTERS[letter + 1],
                     f"Q–Q (W = {diag['shapiro_W']:.3f})", pad=2.5, loc="center",
                     size=FS_PANEL - 0.5)
        _grid(ax, axis="y")

        ax = row[2]
        cooks = model.get_influence().cooks_distance[0]
        thr = 4 / len(cooks)
        ax.vlines(np.arange(len(cooks)), 0, cooks, color=ACCENT, lw=0.5,
                  zorder=3)
        ax.axhline(thr, color=REFERENCE, ls="--", lw=0.8, zorder=2)
        ax.set_xlabel("Observation", fontsize=FS_MIN, labelpad=1.5)
        ax.set_ylabel("Cook's D", fontsize=FS_MIN, labelpad=1.5)
        _panel_title(ax, PANEL_LETTERS[letter + 2],
                     f"Influence ({diag['n_influential_cooks']} > 4/n)",
                     pad=2.5, loc="center", size=FS_PANEL - 0.5)
        _grid(ax, axis="y")

        for a in row:
            a.tick_params(labelsize=FS_MIN, pad=1.2)
        letter += 3

    fig.tight_layout(rect=[0.005, 0.005, 0.995, 0.995], w_pad=1.4, h_pad=1.3)
    if outstem:
        save(fig, outstem)
    return fig


# --------------------------------------------------------------------------- #
# Figure 8 - electricity burden before and after
# --------------------------------------------------------------------------- #
def fig_energy_burden(burden, bounds, outstem=None):
    """
    Electricity expenditure as a share of income, before and after the tariff
    increase, with the 10% affordability threshold marked.

    Panel A gives the median burden by density, which is the statistic the
    banded data supports most directly. Panel B gives the share of households
    above the 10% threshold as an interval, because the bands cannot always
    place a household on one side of it. The bar is the share that is
    definitely above, and the lighter extension is the range still consistent
    with the data.
    """
    apply_style()
    fig, axes = plt.subplots(1, 2, figsize=(A4_W, 3.1))

    order = ["Low density", "Medium density", "High density"]
    b = burden.set_index("residential_density").reindex(order)
    n = bounds.set_index("residential_density").reindex(order)
    ys = np.arange(len(order))
    h = 0.34

    ax = axes[0]
    ax.barh(ys + h/2, b.median_burden_before_pct, height=h, color=LIKERT_RAMP[0],
            zorder=3, label="Before")
    ax.barh(ys - h/2, b.median_burden_after_pct, height=h, color=ACCENT_DEEP,
            zorder=3, label="After")
    for y, v in zip(ys + h/2, b.median_burden_before_pct):
        ax.text(v + 0.4, y, f"{v:.1f}", va="center", fontsize=FS_MIN, color=INK)
    for y, v in zip(ys - h/2, b.median_burden_after_pct):
        ax.text(v + 0.4, y, f"{v:.1f}", va="center", fontsize=FS_MIN, color=INK)
    ax.axvline(10, color=REFERENCE, ls="--", lw=0.9, zorder=2)
    ax.text(10.4, len(order) - 0.62, "10%\nthreshold", fontsize=FS_MIN,
            color=INK, va="top", linespacing=1.0)
    ax.set_yticks(ys); ax.set_yticklabels(order, fontsize=FS_TICK)
    ax.set_xlim(0, max(b.median_burden_after_pct) * 1.35)
    ax.set_xlabel("Estimated median share of income (%)",
                  fontsize=FS_LABEL)
    _panel_title(ax, "A", "Burden from band midpoints", loc="center",
                 size=FS_PANEL - 0.5)
    ax.legend(fontsize=FS_MIN, loc="lower right", handlelength=1.2)
    _grid(ax)

    ax = axes[1]
    for off, lo_c, hi_c, lab, lo, hi in [
            (h/2, LIKERT_RAMP[0], LIKERT_RAMP[0], "Before",
             n.before_definitely_above_pct, n.before_upper_bound_pct),
            (-h/2, ACCENT_DEEP, ACCENT_DEEP, "After",
             n.after_definitely_above_pct, n.after_upper_bound_pct)]:
        ax.barh(ys + off, lo, height=h, color=lo_c, zorder=3, label=lab)
        ax.barh(ys + off, hi - lo, left=lo, height=h, color=hi_c, alpha=0.30,
                zorder=3)
    ax.set_yticks(ys); ax.set_yticklabels([""] * len(order))
    ax.set_xlim(0, 105)
    ax.set_xlabel("Households above 10% of income (%)", fontsize=FS_LABEL)
    _panel_title(ax, "B", "Bounds from band edges", loc="center",
                 size=FS_PANEL - 0.5)
    _grid(ax)

    fig.tight_layout(rect=[0.005, 0.005, 0.995, 0.995], w_pad=1.2)
    if outstem:
        save(fig, outstem)
    return fig


# --------------------------------------------------------------------------- #
# Render the whole set
# --------------------------------------------------------------------------- #
def render_all(df, X, meta, vif_table, reliability, outdir,
               burden=None, bounds=None):
    """Produce every figure into `outdir`. Returns {name: [paths]}."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    made = {}
    specs = [
        ("fig1_sample_profile", lambda: fig_sample_profile(df, meta)),
        ("fig2_likert_distributions", lambda: fig_likert_distributions(df)),
        ("fig3_construct_summary", lambda: fig_construct_summary(df, reliability)),
        ("fig4_construct_correlations", lambda: fig_construct_correlations(df)),
        ("fig5_collinearity_vif", lambda: fig_collinearity(vif_table)),
        ("fig6_forest_grid", lambda: fig_forest_grid(df, X, meta)),
        ("fig7_diagnostics", lambda: fig_diagnostics(df, X)),
    ]
    if burden is not None and bounds is not None:
        specs.append(("fig8_energy_burden",
                      lambda: fig_energy_burden(burden, bounds)))
    for name, fn in specs:
        fig = fn()
        made[name] = save(fig, outdir / name)
        plt.close(fig)
    return made
