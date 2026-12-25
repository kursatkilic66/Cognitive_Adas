"""Tests of the shared perception, the controls and the episode loop."""

import subprocess
import sys

import pytest

from agents.reference_agent import ReferenceAgent
from env.cues import View, observe, to_action
from env.knowledge import CUES, SAFE_DEFAULT
from env.runner import SCENARIOS, TRANSFER_BLOCK, env_seeds, parse_seeds, run_episode
from env.scenarios import make_env

TUNING_SEEDS = range(3)  # never one of the evaluation seeds


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_cues_use_the_shared_vocabulary(scenario):
    env = make_env(scenario)
    env.reset(seed=0)
    cues = observe(env, scenario).cues
    env.close()
    assert list(cues) == list(CUES)
    assert all(cues[name] in CUES[name] for name in CUES)
    assert cues["stream"] == ("lane" if scenario == "highway" else "crossing")


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_the_reference_driver_does_not_crash(scenario):
    for seed in TUNING_SEEDS:
        rows, episode = run_episode(ReferenceAgent(), scenario, seed)
        assert episode["outcome"] != "crashed"
        assert rows and all(row["correct"] for row in rows)


def test_episodes_are_reproducible():
    first, second = (run_episode(ReferenceAgent(), "roundabout", 5) for _ in range(2))
    assert first == second


def test_an_intersection_does_not_change_later_traffic():
    """highway-env's intersection changes class settings of all other cars."""
    run_episode(ReferenceAgent(), "intersection", 0)
    rows, episode = run_episode(ReferenceAgent(), "highway", 13)
    code = (
        "from agents.reference_agent import ReferenceAgent; from env.runner import run_episode;"
        "rows, episode = run_episode(ReferenceAgent(), 'highway', 13);"
        "print(len(rows), episode['duration_s'], round(episode['mean_speed_ms'], 6))"
    )
    fresh = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    here = f"{len(rows)} {episode['duration_s']} {round(episode['mean_speed_ms'], 6)}"
    assert fresh.stdout.strip().splitlines()[-1] == here


def test_thinking_delays_the_answer():
    class Slow(ReferenceAgent):
        def decide(self, cues):
            result = super().decide(cues)
            result.time_ms = 1000
            return result

    _, quick = run_episode(ReferenceAgent(), "roundabout", 0)
    _, slow = run_episode(Slow(), "roundabout", 0)
    assert quick["thinking_share"] == 0
    assert slow["thinking_share"] > 0.2


def test_controls():
    cues = dict(stream="crossing", ahead="none", side="short", speed="medium")
    near = View(cues=cues, speed=8.0, target_speed=9.0, to_entry=10.0)
    assert to_action(SAFE_DEFAULT, near, "intersection") == "SLOWER"
    assert to_action("go", near, "intersection") == "IDLE"
    highway = View(cues=cues | {"stream": "lane"}, speed=15.0, side="LANE_RIGHT")
    assert to_action("go", highway, "highway") == "FASTER"
    assert to_action("change", highway, "highway") == "LANE_RIGHT"
    highway.busy = True
    assert to_action("change", highway, "highway") == "IDLE"


def test_every_run_has_its_own_traffic():
    seeds = [s for run in range(10) for block in range(1, 11) for s in env_seeds(run, block)]
    assert len(set(seeds)) == 500 and min(seeds) >= 1000
    assert env_seeds(3, TRANSFER_BLOCK) == env_seeds(3, 1)


def test_parse_seeds():
    assert parse_seeds("0-3") == [0, 1, 2, 3]
    assert parse_seeds("0,4-5") == [0, 4, 5]
