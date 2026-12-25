"""Report figures from results/data. Soar is added as soon as its runs exist.

Usage:  python -m analysis.plots
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from analysis.criteria import (
    LAST_BLOCK,
    ROOT,
    driving,
    load_decisions,
    load_episodes,
    practice,
    practice_curve,
)

FIGURES = ROOT / "results" / "figures"
SCENARIOS = ("highway", "intersection", "roundabout")
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
# Each condition keeps its colour in every figure.
COLORS = {
    ("actr", "on"): "#257de0",
    ("soar", "on"): "#f47230",
    ("actr", "off"): "#00b894",
    ("soar", "off"): "#f2a600",
    ("reference", "none"): "#8a8a8a",
}
NAMES = {
    ("actr", "on"): "ACT-R, learning on",
    ("actr", "off"): "ACT-R, learning off",
    ("soar", "on"): "Soar, learning on",
    ("soar", "off"): "Soar, learning off",
    ("reference", "none"): "Ref. driver",
}
MAX_ENCOUNTER = 40

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 10,
        "text.color": INK,
        "axes.labelcolor": MUTED,
        "axes.edgecolor": GRID,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "lines.linewidth": 2,
        "lines.solid_capstyle": "round",
        "figure.dpi": 100,
        "savefig.dpi": 200,
    }
)
MARKER = {"marker": "o", "markersize": 5, "markeredgecolor": "white", "markeredgewidth": 0.8}


def save(figure: plt.Figure, name: str) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    figure.savefig(FIGURES / f"{name}.png", bbox_inches="tight", facecolor="white")
    plt.close(figure)
    print(f"results/figures/{name}.png")


def panels() -> tuple[plt.Figure, dict[str, plt.Axes]]:
    figure, axes = plt.subplots(1, 3, figsize=(8.4, 3.0), sharey=True)
    figure.subplots_adjust(wspace=0.12)
    for axis, scenario in zip(axes, SCENARIOS, strict=True):
        axis.set_title(scenario.capitalize(), loc="left", fontsize=10, weight="bold")
    return figure, dict(zip(SCENARIOS, axes, strict=True))


def legend(figure: plt.Figure, axis: plt.Axes) -> None:
    handles, labels = axis.get_legend_handles_labels()
    figure.legend(
        handles,
        labels,
        frameon=False,
        loc="lower left",
        bbox_to_anchor=(0.115, 0.98),
        ncol=4,
        fontsize=9,
        columnspacing=1.3,
    )


def practice_figure(decisions: pd.DataFrame) -> None:
    """Figure 1: cost of hard decisions per block, relative to block 1 (K2)."""
    curve = practice_curve(decisions)
    figure, axes = panels()
    for (arch, condition, scenario), rows in curve.groupby(
        ["architecture", "condition", "scenario"]
    ):
        key = arch, condition
        axes[scenario].plot(
            rows["block"], rows["relative"], color=COLORS[key], label=NAMES[key], **MARKER
        )
    for scenario, axis in axes.items():
        axis.axhline(60, color=MUTED, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
        axis.set(ylim=(0, 130), xlabel="Block (5 episodes each)", xticks=range(1, 11))
        if scenario == "highway":
            axis.text(10.2, 62, "K2 target: 60%", color=MUTED, ha="right", va="bottom", fontsize=8)
            axis.set_ylabel("Decision cost\n(% of block 1)")
    legend(figure, axes["highway"])
    save(figure, "fig1_practice")


def automatic_figure(decisions: pd.DataFrame) -> None:
    """Figure 2: how often a situation is decided automatically at its n-th encounter (K3)."""
    trials = practice(decisions)
    trials = trials[trials["hard"] & (trials["condition"] == "on")].copy()
    keys = ["architecture", "scenario", "run_seed", "situation"]
    trials["encounter"] = trials.groupby(keys).cumcount() + 1
    # Only situations met often enough, so that every point describes the same cases
    trials = trials[trials.groupby(keys)["encounter"].transform("max") >= MAX_ENCOUNTER]
    trials = trials[trials["encounter"] <= MAX_ENCOUNTER]
    figure, axes = panels()
    for (arch, scenario), rows in trials.groupby(["architecture", "scenario"]):
        share = 100 * rows.groupby("encounter")["automatic"].mean()
        key = arch, "on"
        axes[scenario].plot(share.index, share, color=COLORS[key], label=NAMES[key])
        cases = rows.groupby(["run_seed", "situation"]).ngroups
        text = f"{arch.replace('actr', 'ACT-R').replace('soar', 'Soar')}: {cases} situations x runs"
        y = 88 if arch == "soar" else 95
        axes[scenario].text(3, y, text, color=MUTED, va="top", fontsize=8)
    for scenario, axis in axes.items():
        axis.set(ylim=(0, 104), yticks=range(0, 101, 20), xlim=(0, MAX_ENCOUNTER + 1))
        axis.set_xlabel("Encounter with a situation")
        if scenario == "highway":
            axis.set_ylabel("Automatic decisions (%)")
    legend(figure, axes["highway"])
    save(figure, "fig2_automatic")


def driving_figure(episodes: pd.DataFrame, decisions: pd.DataFrame) -> None:
    """Figure 3: crashes in the second half of practice (K7)."""
    table = driving(episodes, decisions).set_index(["architecture", "condition"])
    order = [key for key in COLORS if key in set(table.index)]
    order.sort(key=lambda k: (k[0] != "reference", k[0], k[1] == "on"))
    figure, axes = panels()
    for scenario, axis in axes.items():
        for position, key in enumerate(order):
            rows = table.loc[[key]]
            row = rows[rows["scenario"] == scenario].iloc[0]
            rate = 100 * row["crash_rate"]
            low, high = 100 * row["crash_low"], 100 * row["crash_high"]
            axis.plot([position, position], [low, high], color=COLORS[key], linewidth=2)
            dot = MARKER | {"markersize": 9, "clip_on": False}
            axis.plot(position, rate, color=COLORS[key], **dot)
            axis.text(position, high + 0.4, f"{rate:.1f}%", ha="center", va="bottom", fontsize=8.5)
        axis.set_xticks(
            range(len(order)),
            [NAMES[k].replace(", learning ", "\n").replace(" d", "\nd") for k in order],
        )
        axis.tick_params(axis="x", labelsize=8, pad=7)
        axis.set(xlim=(-0.5, len(order) - 0.3), ylim=(0, 100 * table["crash_high"].max() + 2.5))
        axis.set_xlabel("on / off: learning")
    axes["highway"].set_ylabel(f"Episodes with a crash (%)\nblocks 6-{LAST_BLOCK}")
    save(figure, "fig3_crashes")


def main() -> None:
    decisions, episodes = load_decisions(), load_episodes()
    practice_figure(decisions)
    automatic_figure(decisions)
    driving_figure(episodes, decisions)


if __name__ == "__main__":
    main()
