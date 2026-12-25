"""Exploratory: which assumptions does the ACT-R result depend on, and how certain is
the difference in crashes?

These analyses were added after the main results were known. They explain the main
result and never replace it: criteria K1-K7 use the main runs only.

To compare the parameters under equal conditions, the model does not drive here. It gets
the recorded situations of the main runs (learning on), in the recorded order.

Usage:  python -m analysis.sensitivity
"""

from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import pandas as pd

from agents.actr.actr_agent import ActrAgent
from analysis.criteria import (
    LAST_BLOCK,
    SUMMARY,
    load_decisions,
    load_episodes,
    practice,
    weighted_cost,
)
from env.knowledge import CUES, reference_decision

PAUSE_S = 1.0
# One factor at a time; "main" repeats the parameters of the main experiment.
VARIANTS: dict[str, dict] = {
    "main": {},
    "weaker prior knowledge (5 uses)": {"prior_uses": 5},
    "stronger prior knowledge (20 uses)": {"prior_uses": 20},
    "slower utility learning (:alpha 0.1)": {"extra_parameters": {"alpha": 0.1}},
    "faster utility learning (:alpha 0.4)": {"extra_parameters": {"alpha": 0.4}},
    "less selection noise (:egs 0.25)": {"extra_parameters": {"egs": 0.25}},
}


def replay(variant: str, scenario: str, seed: int, trials: list[dict]) -> pd.DataFrame:
    agent = ActrAgent(learning=True, seed=seed, **VARIANTS[variant])
    rows = []
    try:
        for trial in trials:
            cues = {name: trial[name] for name in CUES}
            result = agent.decide(cues)
            correct = result.decision == reference_decision(cues)
            agent.feedback(correct)
            agent.rest(PAUSE_S)
            rows.append(
                {
                    "block": trial["block"],
                    "facts_needed": trial["facts_needed"],
                    "cost": result.time_ms,
                    "automatic": result.retrievals == 0,
                    "correct": correct,
                }
            )
    finally:
        agent.close()
    return pd.DataFrame(rows).assign(variant=variant, scenario=scenario, run_seed=seed)


def paired_crashes() -> pd.DataFrame:
    """Learning on and off met the same traffic, so compare them episode by episode."""
    episodes = practice(load_episodes())
    episodes = episodes[episodes["architecture"] != "reference"]
    episodes = episodes.assign(crashed=episodes["outcome"] == "crashed")
    rows = []
    for (arch, scenario), group in episodes.groupby(["architecture", "scenario"]):
        for name, first_block in (("1-10", 1), ("6-10", 6)):
            pairs = group[group["block"] >= first_block].pivot(
                index=["run_seed", "env_seed"], columns="condition", values="crashed"
            )
            only_off = int((pairs["off"] & ~pairs["on"]).sum())
            only_on = int((~pairs["off"] & pairs["on"]).sum())
            n, low = only_off + only_on, min(only_off, only_on)
            p = min(1.0, 2 * sum(math.comb(n, k) for k in range(low + 1)) / 2**n)
            rows.append(
                {
                    "architecture": arch,
                    "scenario": scenario,
                    "blocks": name,
                    "episodes": len(pairs),
                    "crashed_off": int(pairs["off"].sum()),
                    "crashed_on": int(pairs["on"].sum()),
                    "only_off_crashed": only_off,
                    "only_on_crashed": only_on,
                    "sign_test_p": p,
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    SUMMARY.mkdir(parents=True, exist_ok=True)
    crashes = paired_crashes()
    crashes.to_csv(SUMMARY / "exploratory_paired_crashes.csv", index=False, float_format="%.4f")
    print(crashes.to_string(index=False), "\n")
    trials = practice(load_decisions())
    trials = trials[(trials["architecture"] == "actr") & (trials["condition"] == "on")]
    recorded = {
        key: group.to_dict("records") for key, group in trials.groupby(["scenario", "run_seed"])
    }
    keys = [(v, *key) for v, key in product(VARIANTS, recorded)]
    with ProcessPoolExecutor() as pool:
        parts = pool.map(replay, *zip(*keys, strict=True), [recorded[k[1:]] for k in keys])
        data = pd.concat(parts)
    rows = []
    for (variant, scenario), group in data.groupby(["variant", "scenario"]):
        hard = group[group["facts_needed"] > 0]
        first, last = hard[hard["block"] == 1], hard[hard["block"] == LAST_BLOCK]
        weights = first["facts_needed"].value_counts(normalize=True)
        rows.append(
            {
                "variant": variant,
                "scenario": scenario,
                "relative": 100 * weighted_cost(last, weights) / weighted_cost(first, weights),
                "automatic_block10": last["automatic"].mean(),
                "accuracy": group["correct"].mean(),
            }
        )
    table = pd.DataFrame(rows)
    table.to_csv(SUMMARY / "exploratory_sensitivity.csv", index=False, float_format="%.4f")
    print(table.pivot(index="variant", columns="scenario", values="relative").round(1))


if __name__ == "__main__":
    main()
