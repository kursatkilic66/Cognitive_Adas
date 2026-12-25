"""Runs a model through the three scenarios and stores every decision and episode.

Usage:  python -m env.runner --arch actr
        python -m env.runner --arch reference
        python -m env.runner --arch actr --scenarios intersection --seeds 0 --render

One run is one driver who practises one scenario for 10 blocks of 5 episodes. Thinking
takes time: until the answer is there, the car keeps doing what it did before. After
practice, the driver gets one block of a scenario that was not practised (transfer).

Every model meets the same traffic: run r uses the environment seeds 1000 + 50 r onwards.
Seeds 0-99 were used to adjust the shared perception and are never evaluated.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
from concurrent.futures import ProcessPoolExecutor, as_completed
from importlib.metadata import version
from itertools import product
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from env.agent_api import CONDITIONS, Agent, make_agent
from env.cues import observe, to_action
from env.knowledge import CUES, facts_needed, reference_decision
from env.scenarios import POLICY_FREQ, make_env, reset_env

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results" / "data"
SCENARIOS = ("highway", "intersection", "roundabout")
N_BLOCKS = 10
EPISODES_PER_BLOCK = 5
EPISODES = N_BLOCKS * EPISODES_PER_BLOCK
FIRST_ENV_SEED = 1000
TRANSFER_BLOCK = N_BLOCKS + 1
# practised scenario -> new scenario. Intersection and roundabout need the same facts.
TRANSFER = {
    "highway": "roundabout",
    "intersection": "roundabout",
    "roundabout": "intersection",
}
DURATION_S = {"highway": 30.0}  # shorter than the junctions: decisions are far more frequent
START_SPEED_MS = 15.0  # highway
MIN_INTERVAL_S = 0.6  # a new decision at the earliest this long after the last one
REST_BETWEEN_EPISODES_S = 10.0


def env_seeds(run_seed: int, block: int) -> range:
    """The traffic of one block. The transfer block repeats block 1 of the new scenario,
    so that a practised and an unpractised driver can be compared in the same traffic."""
    first = FIRST_ENV_SEED + EPISODES * run_seed
    if block < TRANSFER_BLOCK:
        first += EPISODES_PER_BLOCK * (block - 1)
    return range(first, first + EPISODES_PER_BLOCK)


def has_arrived(env, scenario: str) -> bool:
    if scenario == "intersection":
        return bool(env.unwrapped.has_arrived(env.unwrapped.vehicle))
    if scenario == "roundabout":
        return env.unwrapped.vehicle.lane_index[0] in ("nx", "nxs")
    return False


def run_episode(
    agent: Agent, scenario: str, env_seed: int, render_mode: str | None = None, on_step=None
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Drive one episode. Returns one row per decision and one row for the episode."""
    env = make_env(
        scenario,
        render=render_mode is not None,
        duration=DURATION_S.get(scenario),
        render_mode=render_mode or "human",
    )
    try:
        if scenario == "highway":
            reset_env(env, env_seed, START_SPEED_MS)
            for vehicle in env.unwrapped.road.vehicles:  # saves time, as in highway-fast-v0
                vehicle.check_collisions = vehicle is env.unwrapped.vehicle
        else:
            env.reset(seed=env_seed)
        return _drive(env, agent, scenario, env_seed, on_step)
    finally:
        env.close()


def _drive(env, agent: Agent, scenario: str, env_seed: int, on_step):
    world = env.unwrapped
    ego = world.vehicle
    actions = world.action_type.actions_indexes
    rows: list[dict[str, Any]] = []
    speeds: list[float] = []
    decision, answer = "go", None  # the car is already moving when the episode starts
    thinking = 0  # steps until the answer is there
    waited = MIN_INTERVAL_S  # since the last decision
    thinking_steps, step, last_cues = 0, 0, None
    arrived = ended = False
    while not (ended or arrived):
        view = observe(env, scenario)
        if answer is None and not view.busy and waited >= MIN_INTERVAL_S - 1e-9:
            if view.cues != last_cues or decision == "change":
                agent.rest(waited)
                result = agent.decide(view.cues)
                correct = result.decision == reference_decision(view.cues)
                agent.feedback(correct)
                rows.append(
                    {
                        "step": step,
                        **view.cues,
                        "decision": result.decision,
                        "reference": reference_decision(view.cues),
                        "correct": int(correct),
                        "facts_needed": facts_needed(view.cues),
                        "steps": result.steps,
                        "time_ms": result.time_ms,
                        "retrievals": result.retrievals,
                        "impasse": result.impasse,
                        "learned_total": result.learned_total,
                        **getattr(agent, "details", {}),
                    }
                )
                last_cues, answer = view.cues, result
                thinking = round(result.thinking_s * POLICY_FREQ)
        if answer is not None and thinking == 0:
            decision, answer, waited = answer.decision, None, 0.0
            # Is the answer still right for the situation that exists by now?
            rows[-1]["still_right"] = int(decision == reference_decision(view.cues))
        action = to_action(decision, view, scenario)
        if on_step is not None:
            on_step(env, view, decision, action, answer, rows)
        _, _, terminated, truncated, _ = env.step(actions[action])
        step += 1
        if answer is not None:
            thinking -= 1
            thinking_steps += 1
        else:
            waited += 1 / POLICY_FREQ
        speeds.append(float(ego.speed))
        arrived = has_arrived(env, scenario) and not ego.crashed
        ended = terminated or truncated
    if ego.crashed:
        outcome = "crashed"
    elif scenario == "highway":
        outcome = "completed"
    else:
        outcome = "arrived" if arrived else "not arrived"
    others = [v for v in world.road.vehicles if v is not ego]
    episode = {
        "outcome": outcome,
        "crash_type": ("passive" if ego.speed < 0.5 else "active") if ego.crashed else None,
        "duration_s": step / POLICY_FREQ,
        "mean_speed_ms": float(np.mean(speeds)),
        "decisions": len(rows),
        "thinking_share": thinking_steps / step,
        "others_crashed": sum(bool(v.crashed) for v in others),
    }
    return rows, episode


def run_one(arch: str, condition: str, scenario: str, seed: int) -> dict[str, Any]:
    """One driver: practice, and with learning on also the transfer block."""
    agent = make_agent(arch, condition, seed)
    decisions, episodes = [], []
    try:
        plan = [(scenario, block) for block in range(1, N_BLOCKS + 1)]
        if condition == "on":
            plan.append((TRANSFER[scenario], TRANSFER_BLOCK))
        for where, block in plan:
            for env_seed in env_seeds(seed, block):
                rows, episode = run_episode(agent, where, env_seed)
                agent.rest(REST_BETWEEN_EPISODES_S)
                key = {
                    "architecture": arch,
                    "condition": condition,
                    "practised": scenario,
                    "scenario": where,
                    "run_seed": seed,
                    "block": block,
                    "env_seed": env_seed,
                }
                decisions += [key | row for row in rows]
                episodes.append(key | episode)
        return {
            "decisions": decisions,
            "episodes": episodes,
            "rules": agent.learned_rules() if hasattr(agent, "learned_rules") else [],
            "agent": agent.describe() if hasattr(agent, "describe") else {},
        }
    finally:
        agent.close()


def run_all(arch: str, conditions, scenarios, seeds, jobs: int) -> None:
    """Run everything in parallel and write one set of files per architecture."""
    keys = list(product([arch], conditions, scenarios, seeds))
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        futures = {pool.submit(run_one, *key): key for key in keys}
        for count, future in enumerate(as_completed(futures), start=1):
            print(f"{count}/{len(keys)} done:", *futures[future], flush=True)
        results = [future.result() for future in futures]
    DATA.mkdir(parents=True, exist_ok=True)
    decisions = pd.DataFrame([row for r in results for row in r["decisions"]])
    # mtime=0 keeps the file identical when the results are identical
    compression = {"method": "gzip", "mtime": 0}
    path = DATA / f"{arch}_decisions.csv.gz"
    decisions.to_csv(path, index=False, compression=compression)
    episodes = pd.DataFrame([row for r in results for row in r["episodes"]])
    episodes.to_csv(DATA / f"{arch}_episodes.csv", index=False, float_format="%.4f")
    rules = [
        dict(condition=c, practised=s, run_seed=n, **rule)
        for (_, c, s, n), r in zip(keys, results, strict=True)
        for rule in r["rules"]
    ]
    if rules:
        pd.DataFrame(rules).to_csv(
            DATA / f"{arch}_rules.csv.gz", index=False, compression=compression
        )
    meta = {
        "architecture": arch,
        "conditions": list(conditions),
        "scenarios": list(scenarios),
        "run_seeds": list(seeds),
        "blocks": N_BLOCKS,
        "episodes_per_block": EPISODES_PER_BLOCK,
        "first_env_seed": FIRST_ENV_SEED,
        "transfer": TRANSFER,
        "duration_s": DURATION_S,
        "min_interval_s": MIN_INTERVAL_S,
        "cues": {name: list(values) for name, values in CUES.items()},
        "python": platform.python_version(),
        "highway_env": version("highway-env"),
        "agent": {c: results[keys.index((arch, c, scenarios[0], seeds[0]))]["agent"]
                  for c in conditions},
    }  # fmt: skip
    (DATA / f"{arch}_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{len(decisions)} decisions in {len(episodes)} episodes -> {DATA.relative_to(ROOT)}")


def parse_seeds(text: str) -> list[int]:
    """'0-4' -> [0, 1, 2, 3, 4];  '0,3' -> [0, 3]"""
    seeds: list[int] = []
    for part in text.split(","):
        first, _, last = part.partition("-")
        seeds += range(int(first), int(last or first) + 1)
    return seeds


def show(arch: str, condition: str, scenario: str, seed: int) -> None:
    """Watch one driver in a window and print every decision."""
    agent = make_agent(arch, condition, seed)
    try:
        for env_seed in env_seeds(seed, 1):
            rows, episode = run_episode(agent, scenario, env_seed, render_mode="human")
            for row in rows:
                cues = " ".join(f"{name}={row[name]}" for name in CUES)
                print(f"{row['step'] / POLICY_FREQ:5.1f} s  {cues}  -> {row['decision']}"
                      f"  ({row['time_ms'] or 0} ms, {row.get('productions', '')})")  # fmt: skip
            print(f"seed {env_seed}: {episode['outcome']}\n")
    finally:
        agent.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--arch", choices=list(CONDITIONS), required=True)
    parser.add_argument("--conditions", nargs="+", help="default: all of this architecture")
    parser.add_argument("--scenarios", nargs="+", choices=SCENARIOS, default=list(SCENARIOS))
    parser.add_argument("--seeds", type=parse_seeds, default=parse_seeds("0-9"))
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--render", action="store_true", help="watch one block, store nothing")
    args = parser.parse_args()
    conditions = args.conditions or CONDITIONS[args.arch]
    if args.render:
        show(args.arch, conditions[-1], args.scenarios[0], args.seeds[0])
        return
    run_all(args.arch, conditions, args.scenarios, args.seeds, args.jobs)


if __name__ == "__main__":
    main()
