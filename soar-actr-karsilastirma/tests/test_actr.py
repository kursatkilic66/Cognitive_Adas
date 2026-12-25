"""Tests of the ACT-R model. They need the ACT-R build from tools/setup_actr.py."""

from itertools import product

import pytest

from env.knowledge import CUES, facts_needed, reference_decision
from tools.setup_actr import CORE_PATH

if not CORE_PATH.exists():
    pytest.skip("ACT-R is not built", allow_module_level=True)

from agents.actr.actr_agent import ActrAgent

HARD = dict(stream="lane", ahead="medium", side="short", speed="fast")


@pytest.fixture
def make_agent():
    agents = []

    def make(**kwargs):
        agents.append(ActrAgent(**kwargs))
        return agents[-1]

    yield make
    for agent in agents:
        agent.close()


def play(agent, cues, n):
    results = []
    for _ in range(n):
        results.append(agent.decide(cues))
        agent.feedback(results[-1].decision == reference_decision(cues))
        agent.rest(1)
    return results


def test_all_situations_are_decided_correctly_with_the_expected_retrievals(make_agent):
    # Threshold far below any activation, so that no fact can be forgotten by chance
    agent = make_agent(learning=False, seed=0, extra_parameters={"rt": -20})
    for values in product(*CUES.values()):
        cues = dict(zip(CUES, values, strict=True))
        result = agent.decide(cues)
        assert result.decision == reference_decision(cues), cues
        assert result.retrievals == facts_needed(cues), cues
        agent.rest(1)


def test_forgotten_fact_leads_to_the_safe_default(make_agent):
    agent = make_agent(learning=False, seed=0, extra_parameters={"rt": 20})
    result = agent.decide(HARD | {"ahead": "long"})  # correct would be "go"
    assert result.decision == "wait"
    assert "fact-forgotten-wait" in agent.details["productions"]


def test_same_seed_gives_the_same_run(make_agent):
    first, second = (play(make_agent(learning=True, seed=3), HARD, 15) for _ in range(2))
    assert first == second


@pytest.mark.parametrize(
    "cues",
    [
        HARD,
        HARD | {"side": "none"},
        HARD | {"ahead": "long"},
        dict(stream="crossing", ahead="none", side="short", speed="slow"),
        dict(stream="crossing", ahead="long", side="long", speed="medium"),
        dict(stream="crossing", ahead="short", side="none", speed="medium"),
    ],
)
def test_practice_builds_the_facts_into_rules(make_agent, cues):
    """Every path through the model must be open to production compilation."""
    agent = make_agent(learning=True, seed=1)
    results = play(agent, cues, 60)
    assert results[0].retrievals == facts_needed(cues)
    assert min(r.retrievals for r in results) == 0
    assert all(r.decision == reference_decision(cues) for r in results)


def test_without_learning_nothing_changes(make_agent):
    results = play(make_agent(learning=False, seed=1), HARD, 40)
    assert {r.learned_total for r in results} == {0}
    assert {r.retrievals for r in results} == {2}
