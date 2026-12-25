"""Soar and ACT-R side by side, plus Soar traces. Uses the definitions of criteria.py.

The criteria K1-K7 are computed in analysis/criteria.py and are not changed here. This file
adds what that file does not cover, and labels it as exploratory:
    - the cost of a hard decision relative to the same block without learning. K2 compares
      with block 1, but Soar has already learned most situations during block 1.
    - how much of the ACT-R speed-up comes from faster retrieval and how much from rules.
    - learned rules of Soar (K6 in criteria.py reads the ACT-R file only).

Usage:  python -m analysis.compare
"""

from __future__ import annotations

import importlib.util

import pandas as pd

from analysis.criteria import (
    DATA,
    GROUP,
    LAST_BLOCK,
    MIN_ENCOUNTERS,
    SUMMARY,
    first_automatic,
    load_decisions,
    load_episodes,
    practice,
    weighted_cost,
)
from analysis.plots import COLORS, MARKER, NAMES, legend, panels, save
from analysis.sensitivity import paired_crashes
from env.agent_api import CYCLE_S
from env.knowledge import reference_decision
from env.scenarios import POLICY_FREQ

HIGHWAY = dict(stream="lane", ahead="medium", side="long", speed="fast")
CROSSING = dict(stream="crossing", ahead="none", side="medium", speed="slow")


def cost_ms(decisions: pd.DataFrame) -> pd.Series:
    """ACT-R: time until the key press. Soar: cycles x 50 ms, without hand movement."""
    is_actr = decisions["architecture"] == "actr"
    return decisions["time_ms"].where(is_actr, decisions["steps"] * CYCLE_S * 1000)


def against_no_learning(decisions: pd.DataFrame) -> pd.DataFrame:
    """Cost of hard decisions with learning, as % of the cost without learning."""
    hard = practice(decisions)[lambda t: t["hard"]]
    rows = []
    for (arch, scenario, block), group in hard.groupby(["architecture", "scenario", "block"]):
        off, on = (group[group["condition"] == c] for c in ("off", "on"))
        weights = off["facts_needed"].value_counts(normalize=True)
        value, base = weighted_cost(on, weights), weighted_cost(off, weights)
        rows.append(
            {
                "architecture": arch,
                "scenario": scenario,
                "block": block,
                "cost_on": value,
                "cost_off": base,
                "relative": 100 * value / base,
                "automatic_on": on["automatic"].mean(),
            }
        )
    return pd.DataFrame(rows)


def no_learning_figure(table: pd.DataFrame) -> None:
    """Figure 4 (exploratory): what learning saves, measured in the same block."""
    figure, axes = panels()
    for (arch, scenario), rows in table.groupby(["architecture", "scenario"]):
        key = arch, "on"
        style = {"color": COLORS[key], "label": NAMES[key], **MARKER}
        axes[scenario].plot(rows["block"], rows["relative"], **style)
    for axis in axes.values():
        axis.set(ylim=(0, 105), xlabel="Block (5 episodes each)", xticks=range(1, 11))
    axes["highway"].set_ylabel("Decision cost\n(% of learning off)")
    legend(figure, axes["highway"])
    save(figure, "fig4_against_no_learning")


def response_times(decisions: pd.DataFrame) -> pd.DataFrame:
    """Mean time by number of facts, first and last block."""
    table = practice(decisions)
    table = table.assign(ms=cost_ms(table))
    table = table[table["block"].isin([1, LAST_BLOCK])]
    means = table.groupby([*GROUP, "facts_needed", "block"])["ms"].agg(["mean", "size"])
    return means.reset_index().rename(columns={"mean": "mean_ms", "size": "decisions"})


def encounters(decisions: pd.DataFrame) -> pd.DataFrame:
    """K3 in more detail: how the first automatic decision is distributed."""
    first = first_automatic(decisions)
    groups = first.groupby(["architecture", "scenario"])["first_automatic"]
    return groups.agg(
        cases="size",
        median="median",
        at_first=lambda x: (x == 1).mean(),
        by_second=lambda x: (x <= 2).mean(),
        reached=lambda x: (x < float("inf")).mean(),
    ).reset_index()


def relapses(decisions: pd.DataFrame) -> pd.DataFrame:
    """After its first automatic decision: how often is a situation still automatic?"""
    trials = practice(decisions)
    trials = trials[trials["hard"] & (trials["condition"] == "on")].copy()
    keys = ["architecture", "scenario", "run_seed", "situation"]
    trials["started"] = trials.groupby(keys)["automatic"].cummax()
    later = trials[trials["started"] & (trials.groupby(keys)["started"].cumsum() > 1)]
    later = later[later.groupby(keys)["automatic"].transform("size") >= MIN_ENCOUNTERS]
    return later.groupby(["architecture", "scenario"])["automatic"].mean().reset_index()


def actr_sources(decisions: pd.DataFrame) -> pd.DataFrame:
    """Where the ACT-R speed-up comes from: decisions with and without a retrieval."""
    table = practice(decisions)
    table = table[(table["architecture"] == "actr") & (table["condition"] == "on")]
    table = table[table["hard"] & table["block"].isin([1, LAST_BLOCK])]
    table = table.assign(path=table["automatic"].map({True: "automatic", False: "retrieval"}))
    means = table.groupby(["scenario", "facts_needed", "path", "block"])["cost"]
    return means.agg(["mean", "size"]).reset_index().rename(columns={"mean": "mean_ms"})


def soar_rules() -> pd.DataFrame:
    rules = pd.read_csv(DATA / "soar_rules.csv.gz")
    per_run = rules.groupby(["practised", "run_seed"]).size()
    return per_run.groupby("practised").agg(["mean", "min", "max"]).reset_index()


def soar_traces() -> str:
    from agents.soar.gap_agent import SoarGapAgent

    parts = []
    for name, cues in (("Highway", HIGHWAY), ("Intersection", CROSSING)):
        agent = SoarGapAgent(learning=True)
        try:
            for title in ("first encounter: tie impasse", "second encounter: the chunk decides"):
                result, lines = agent.trace(cues)
                parts += [
                    f"{name}, {title}",
                    "   cues: " + ", ".join(f"{k}={v}" for k, v in cues.items()),
                    f"   answer: {result.decision} (reference: {reference_decision(cues)}), "
                    f"{result.steps} cycles, facts: {agent.details['judged'] or 'none'}",
                    *[line for line in lines if line.strip()],
                    "",
                ]
            parts += ["The learned rule:", agent.learned_rules()[0]["text"], ""]
        finally:
            agent.close()
    return "\n".join(parts)


def late_answer(shown: int = 8) -> str:
    """The first highway episode that only the Soar driver without learning crashed."""
    chosen = "architecture == 'soar' and practised == 'highway' and block <= @LAST_BLOCK"
    outcomes = (
        load_episodes()
        .query(chosen)
        .pivot(index=["run_seed", "env_seed"], columns="condition", values="outcome")
        .sort_index()
    )
    run_seed, env_seed = outcomes.query("off == 'crashed' and on == 'completed'").index[0]
    decisions = load_decisions().query(chosen + " and env_seed == @env_seed")
    lines = [
        "Driving failure: the answers are right, but some of them come too late",
        f"   highway, run {run_seed}, traffic {env_seed}, recorded in results/data",
    ]
    for condition in ("off", "on"):
        rows = decisions[decisions["condition"] == condition]
        lines.append(f"   learning {condition}: {outcomes.loc[(run_seed, env_seed), condition]}")
        for row in rows.head(shown).itertuples():
            right = {1: "still right", 0: "no longer right"}.get(row.still_right, "never came")
            lines.append(
                f"   {row.step / POLICY_FREQ:6.1f} s  ahead {row.ahead:<6} side {row.side:<6} "
                f"speed {row.speed:<6} -> {row.decision:<6} after {row.steps} cycles, {right}"
            )
        if len(rows) > shown:
            lines.append(f"           ... {len(rows) - shown} more decisions")
    return "\n".join([*lines, ""])


def main() -> None:
    decisions = load_decisions()
    tables = {
        "compare_against_no_learning": against_no_learning(decisions),
        "compare_response_ms": response_times(decisions),
        "compare_first_automatic": encounters(decisions),
        "compare_stays_automatic": relapses(decisions),
        "compare_actr_sources": actr_sources(decisions),
        "compare_soar_rules": soar_rules(),
        "exploratory_paired_crashes": paired_crashes(),
    }
    for name, table in tables.items():
        table.to_csv(SUMMARY / f"{name}.csv", index=False, float_format="%.4f")
        print(f"\n{name}\n{table.to_string(index=False)}")
    no_learning_figure(tables["compare_against_no_learning"])
    if importlib.util.find_spec("soar_sml"):  # the tables and the figure do not need Soar
        (SUMMARY / "soar_traces.txt").write_text(soar_traces() + "\n" + late_answer())


if __name__ == "__main__":
    main()
