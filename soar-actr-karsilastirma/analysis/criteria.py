"""Evaluation criteria K1-K7, computed from results/data and written to results/summary.

These rules and definitions were committed before the evaluation runs were started.

cost        ACT-R: time_ms (situation appears -> key press). Soar: decision cycles.
hard        a decision that needs at least one fact (facts_needed > 0). The others are
            answered in one step from the beginning and cannot become faster.
situation   the cues that matter for the decision (env/knowledge.py, situation()).
practice    blocks 1-10. transfer: block 11, a scenario that was not practised.

K1  Accuracy. Share of practice decisions that match the reference decision.
    Rule: ACT-R at least 95%, Soar 100%, in every scenario.
K2  Effect of practice. Mean cost of hard decisions in block 10 relative to block 1.
    Decisions with one and with two facts are averaged separately and weighted by their
    share in block 1, because the traffic decides how many of each occur in a block.
    Rule: learning on at most 60%; learning off between 90% and 110%.
K3  Speed of automatisation (main criterion). For each run and hard situation met at
    least 10 times: at which encounter was the first automatic decision (ACT-R: no
    retrieval, Soar: no impasse)? Never counts as infinity.
    Rule: H2 is supported if the ACT-R median is larger than the Soar median.
K4  Variability. Standard deviation of the cost of one situation in block 10, averaged
    over situations with at least two observations.
    Rule: Soar 0, ACT-R above 0.
K5  Transfer. Cost of hard decisions in block 11, relative to an unpractised driver in
    the same scenario and the same traffic (its block 1), with the weighting of K2.
    Descriptive. Expected: lower between intersection and roundabout, which need the
    same facts, than from the highway to the roundabout.
K6  Inspectability. Number of learned rules, and the share that leads directly from
    cues to an action. Descriptive.
K7  Driving. Crashes, arrivals, speed, and the share of answers that were still right
    when they came, in blocks 6-10. The reference driver shows what is possible.
    Descriptive. Expected: learning on is closer to the reference than learning off.

Usage:  python -m analysis.criteria
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

from env.knowledge import CUES, situation

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results" / "data"
SUMMARY = ROOT / "results" / "summary"
LAST_BLOCK, TRANSFER_BLOCK = 10, 11
DRIVING_BLOCKS = range(6, 11)
MIN_ENCOUNTERS = 10
K1_RULE = {"actr": 0.95, "soar": 1.0}
GROUP = ["architecture", "condition", "scenario"]


def load_decisions(data: Path = DATA) -> pd.DataFrame:
    """The decisions of all models that have been run. The reference takes no time."""
    paths = [p for p in sorted(data.glob("*_decisions.csv.gz")) if "reference" not in p.name]
    if not paths:
        raise SystemExit("No results yet. Run: python -m env.runner --arch actr")
    # impasse stays text: joined with ACT-R's empty column, booleans become numbers
    frames = [
        pd.read_csv(p, keep_default_na=False, na_values=[""], dtype={"impasse": str}) for p in paths
    ]
    table = pd.concat(frames, ignore_index=True)
    is_actr = table["architecture"] == "actr"
    table["cost"] = table["time_ms"].where(is_actr, table["steps"])
    table["hard"] = table["facts_needed"] > 0
    table["automatic"] = (table["retrievals"] == 0).where(is_actr, table["impasse"] == "False")
    table["situation"] = [situation(cues) for cues in table[list(CUES)].to_dict("records")]
    return table


def load_episodes(data: Path = DATA) -> pd.DataFrame:
    paths = sorted(data.glob("*_episodes.csv"))
    return pd.concat([pd.read_csv(p) for p in paths], ignore_index=True)


def practice(table: pd.DataFrame) -> pd.DataFrame:
    return table[table["block"] <= LAST_BLOCK]


def accuracy(decisions: pd.DataFrame) -> pd.DataFrame:
    """K1"""
    groups = practice(decisions).groupby(GROUP)["correct"]
    table = groups.agg(
        decisions="size", errors=lambda x: int((x == 0).sum()), accuracy="mean"
    ).reset_index()
    table["rule"] = table["architecture"].map(K1_RULE)
    return table


def weighted_cost(hard: pd.DataFrame, weights: pd.Series, cost: str = "cost") -> float:
    """Mean cost with a fixed mix of one-fact and two-fact decisions."""
    means = hard.groupby("facts_needed")[cost].mean()
    known = weights.index.intersection(means.index)
    return float((means[known] * weights[known]).sum() / weights[known].sum())


def practice_curve(decisions: pd.DataFrame, cost: str = "cost") -> pd.DataFrame:
    """K2: cost of hard decisions per block, block 1 = 100."""
    rows = []
    hard = practice(decisions)[lambda t: t["hard"]]
    for key, group in hard.groupby(GROUP):
        weights = group[group["block"] == 1]["facts_needed"].value_counts(normalize=True)
        first = weighted_cost(group[group["block"] == 1], weights, cost)
        for block, trials in group.groupby("block"):
            value = weighted_cost(trials, weights, cost)
            rows.append(
                dict(zip(GROUP, key, strict=True))
                | {
                    "block": block,
                    "decisions": len(trials),
                    "cost": value,
                    "relative": 100 * value / first,
                    "relative_unweighted": 100 * trials[cost].mean() / first,
                    "automatic": trials["automatic"].mean(),
                }
            )
    return pd.DataFrame(rows)


def first_automatic(decisions: pd.DataFrame) -> pd.DataFrame:
    """K3: one row per run and situation."""
    trials = practice(decisions)
    trials = trials[trials["hard"] & (trials["condition"] == "on")].copy()
    keys = ["architecture", "scenario", "run_seed", "situation"]
    trials["encounter"] = trials.groupby(keys).cumcount() + 1
    seen = trials.groupby(keys).size().rename("encounters")
    first = trials[trials["automatic"]].groupby(keys)["encounter"].min().rename("first_automatic")
    table = pd.concat([seen, first], axis=1).reset_index()
    table["first_automatic"] = table["first_automatic"].fillna(math.inf)
    return table[table["encounters"] >= MIN_ENCOUNTERS]


def variability(decisions: pd.DataFrame, cost: str = "cost") -> pd.DataFrame:
    """K4"""
    last = decisions[(decisions["block"] == LAST_BLOCK) & decisions["hard"]]
    spread = last.groupby([*GROUP, "situation"])[cost].std().dropna()
    return spread.groupby(GROUP).mean().rename("mean_sd").reset_index()


def transfer(decisions: pd.DataFrame) -> pd.DataFrame:
    """K5"""
    rows = []
    hard = decisions[decisions["hard"] & (decisions["condition"] == "on")]
    for (arch, source, target), trials in hard[hard["block"] == TRANSFER_BLOCK].groupby(
        ["architecture", "practised", "scenario"]
    ):
        naive = hard[
            (hard["architecture"] == arch)
            & (hard["practised"] == target)
            & (hard["scenario"] == target)
            & (hard["block"] == 1)
        ]
        weights = naive["facts_needed"].value_counts(normalize=True)
        value, base = weighted_cost(trials, weights), weighted_cost(naive, weights)
        rows.append(
            {
                "architecture": arch,
                "practised": source,
                "new_scenario": target,
                "decisions": len(trials),
                "cost": value,
                "cost_unpractised": base,
                "relative": 100 * value / base,
                "automatic": trials["automatic"].mean(),
            }
        )
    return pd.DataFrame(rows)


def rule_kinds(data: Path = DATA) -> pd.DataFrame:
    """K6: what the compiled ACT-R rules save. One row per run and kind."""
    rules = pd.read_csv(data / "actr_rules.csv.gz")
    parts = rules["text"].str.split("==>", n=1, expand=True)
    starts = parts[0].str.contains("state start")
    answers = parts[1].str.contains("press-key")
    rules["kind"] = "saves a later retrieval"
    rules.loc[starts & ~answers, "kind"] = "saves the first retrieval"
    rules.loc[starts & answers, "kind"] = "cues -> action"
    return rules


def rule_summary(data: Path = DATA) -> pd.DataFrame:
    counts = rule_kinds(data).groupby(["practised", "run_seed", "kind"]).size()
    table = counts.unstack(fill_value=0)
    table["all rules"] = table.sum(axis=1)
    table = table.groupby("practised").mean().stack().rename("rules_per_run").reset_index()
    total = table[table["kind"] == "all rules"].set_index("practised")["rules_per_run"]
    table["share"] = table["rules_per_run"] / table["practised"].map(total)
    return table


def wilson(successes: int, n: int) -> tuple[float, float]:
    """95% interval of a proportion."""
    z, p = 1.96, successes / n
    centre = p + z**2 / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    return (centre - half) / (1 + z**2 / n), (centre + half) / (1 + z**2 / n)


def driving(episodes: pd.DataFrame, decisions: pd.DataFrame) -> pd.DataFrame:
    """K7"""
    rows = []
    late = decisions[decisions["block"].isin(DRIVING_BLOCKS)]
    still_right = late.groupby(GROUP)["still_right"].mean()
    for key, group in episodes[episodes["block"].isin(DRIVING_BLOCKS)].groupby(GROUP):
        crashed = int((group["outcome"] == "crashed").sum())
        low, high = wilson(crashed, len(group))
        rows.append(
            dict(zip(GROUP, key, strict=True))
            | {
                "episodes": len(group),
                "crashed": crashed,
                "crash_rate": crashed / len(group),
                "crash_low": low,
                "crash_high": high,
                "crashed_passive": int((group["crash_type"] == "passive").sum()),
                "arrived": (group["outcome"] == "arrived").mean()
                if key[2] != "highway"
                else math.nan,
                "not_arrived_blocked": int(
                    ((group["outcome"] == "not arrived") & (group["others_crashed"] > 0)).sum()
                ),
                "mean_speed_ms": group["mean_speed_ms"].mean(),
                "duration_s": group["duration_s"].mean(),
                "thinking_share": group["thinking_share"].mean(),
                "still_right": still_right.get(key, math.nan),
            }
        )
    return pd.DataFrame(rows)


def verdicts(decisions: pd.DataFrame) -> pd.DataFrame:
    """One line per criterion with a rule."""
    rows = []
    for r in accuracy(decisions).itertuples():
        evidence = f"{100 * r.accuracy:.2f}% correct ({r.errors} errors in {r.decisions})"
        rows.append(("K1", r.architecture, r.condition, r.scenario, evidence, r.accuracy >= r.rule))
    curve = practice_curve(decisions)
    for r in curve[curve["block"] == LAST_BLOCK].itertuples():
        met = r.relative <= 60 if r.condition == "on" else 90 <= r.relative <= 110
        evidence = f"block 10 at {r.relative:.1f}% of block 1"
        rows.append(("K2", r.architecture, r.condition, r.scenario, evidence, met))
    first = first_automatic(decisions)
    medians = {}
    for scenario in [*sorted(first["scenario"].unique()), "all"]:
        part = first if scenario == "all" else first[first["scenario"] == scenario]
        for arch, group in part.groupby("architecture"):
            median = group["first_automatic"].median()
            medians[arch, scenario] = median
            reached = 100 * (group["first_automatic"] < math.inf).mean()
            shown = f"{median:g}" if median < math.inf else "not reached"
            evidence = f"median encounter {shown}; reached in {reached:.0f}% of {len(group)} cases"
            rows.append(("K3", arch, "on", scenario, evidence, None))
        if ("actr", scenario) in medians and ("soar", scenario) in medians:
            met = medians["actr", scenario] > medians["soar", scenario]
            rows.append(("K3", "actr vs soar", "on", scenario, "ACT-R later than Soar", met))
        else:
            rows.append(("K3", "actr vs soar", "on", scenario, "needs both models", None))
    for r in variability(decisions).itertuples():
        met = r.mean_sd == 0 if r.architecture == "soar" else r.mean_sd > 0
        evidence = f"mean SD {r.mean_sd:.1f}"
        rows.append(("K4", r.architecture, r.condition, r.scenario, evidence, met))
    columns = ["criterion", "architecture", "condition", "scenario", "evidence", "met"]
    table = pd.DataFrame(rows, columns=columns)
    table["outcome"] = table.pop("met").map({True: "met", False: "NOT met"}).fillna("open")
    return table


def main() -> None:
    SUMMARY.mkdir(parents=True, exist_ok=True)
    decisions, episodes = load_decisions(), load_episodes()
    tables = {
        "criteria": verdicts(decisions),
        "k1_accuracy": accuracy(decisions),
        "k2_practice_curve": practice_curve(decisions),
        "k3_first_automatic": first_automatic(decisions),
        "k4_variability": variability(decisions),
        "k5_transfer": transfer(decisions),
        "k7_driving": driving(episodes, decisions),
    }
    if (DATA / "actr_rules.csv.gz").exists():
        tables["k6_learned_rules"] = rule_summary()
    for name, table in tables.items():
        table.to_csv(SUMMARY / f"{name}.csv", index=False, float_format="%.4f")
    print(tables["criteria"].to_string(index=False))


if __name__ == "__main__":
    main()
