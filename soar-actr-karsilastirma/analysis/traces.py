"""Worked examples for the report: ACT-R traces of single decisions.

Usage:  python -m analysis.traces
"""

from __future__ import annotations

from agents.actr.actr_agent import ActrAgent
from analysis.criteria import SUMMARY, load_decisions, load_episodes
from env.knowledge import reference_decision
from env.scenarios import POLICY_FREQ

HIGHWAY = dict(stream="lane", ahead="medium", side="long", speed="fast")
CROSSING = dict(stream="crossing", ahead="none", side="medium", speed="slow")
Case = tuple[str, dict, object, list[str]]


def practised_decision() -> list[Case]:
    """The same situation seen for the first time and after compilation took over."""
    agent = ActrAgent(learning=True, seed=1)
    try:
        cases = []
        for encounter in range(1, 201):
            result, lines = agent.trace(HIGHWAY)
            agent.feedback(result.decision == reference_decision(HIGHWAY))
            agent.rest(1)
            if encounter == 1:
                cases.append(("A. First encounter: deliberation", HIGHWAY, result, lines))
            if result.retrievals == 0:
                fired = next(line.split()[-1] for line in lines if "PRODUCTION-FIRED" in line)
                rule = next(r for r in agent.learned_rules() if r["name"] == fired.lower())
                text = [
                    "",
                    "   The rule that fired, as ACT-R prints it:",
                    *rule["text"].split("\n"),
                ]
                title = f"B. Encounter {encounter} in a row: the first fully compiled response"
                cases.append((title, HIGHWAY, result, lines + text))
                break
        return cases
    finally:
        agent.close()


def single(title: str, cues: dict, **parameters) -> Case:
    agent = ActrAgent(learning=False, seed=1, extra_parameters=parameters)
    try:
        result, lines = agent.trace(cues)
        return title, cues, result, lines
    finally:
        agent.close()


def late_answer() -> list[str]:
    """The first recorded intersection episode that only the driver without learning crashed."""
    episodes = load_episodes().query(
        "architecture == 'actr' and practised == 'intersection' and block <= 10"
    )
    outcomes = episodes.pivot(
        index=["run_seed", "env_seed"], columns="condition", values="outcome"
    ).sort_index()
    run_seed, env_seed = outcomes.query("off == 'crashed' and on == 'arrived'").index[0]
    decisions = load_decisions().query(
        "architecture == 'actr' and practised == 'intersection' and block <= 10"
        " and run_seed == @run_seed and env_seed == @env_seed"
    )
    lines = [
        "E. Driving failure: the answers are right, but they come too late",
        f"   intersection, run {run_seed}, traffic {env_seed}, recorded in results/data",
    ]
    for condition in ("off", "on"):
        lines.append(f"   learning {condition}: {outcomes.loc[(run_seed, env_seed), condition]}")
        for row in decisions[decisions["condition"] == condition].itertuples():
            right = {1: "still right", 0: "no longer right"}.get(row.still_right, "never came")
            lines.append(
                f"   {row.step / POLICY_FREQ:6.1f} s  ahead {row.ahead:<6} side {row.side:<6} "
                f"speed {row.speed:<6} -> {row.decision:<4} after {row.time_ms:4.0f} ms, {right}"
            )
    return [*lines, ""]


def main() -> None:
    cases = [
        *practised_decision(),
        single("C. Intersection: one fact is enough, the gap is too small to start", CROSSING),
        single(
            "D. Failure case, forced by a high retrieval threshold (:rt 5): recall fails",
            HIGHWAY,
            rt=5,
        ),
    ]
    parts = []
    for title, cues, result, lines in cases:
        shown = ", ".join(f"{name}={value}" for name, value in cues.items())
        parts += [
            title,
            f"   cues: {shown}",
            f"   answer: {result.decision} (reference: {reference_decision(cues)}), "
            f"{result.time_ms} ms, {result.steps} productions, {result.retrievals} retrievals",
            *[line for line in lines if line.strip()],
            "",
        ]
    parts += late_answer()
    SUMMARY.mkdir(parents=True, exist_ok=True)
    (SUMMARY / "actr_traces.txt").write_text("\n".join(parts))
    print("results/summary/actr_traces.txt")


if __name__ == "__main__":
    main()
