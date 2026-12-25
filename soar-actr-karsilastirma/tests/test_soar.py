"""Tests of the Soar gap model. They need the soar-sml package."""

from itertools import product

import pytest

pytest.importorskip("soar_sml")

from agents.soar.gap_agent import SoarGapAgent
from env.knowledge import CUES, facts_needed, reference_decision, situation

SITUATIONS = [dict(zip(CUES, values, strict=True)) for values in product(*CUES.values())]
HARD = dict(stream="lane", ahead="medium", side="short", speed="fast")


@pytest.fixture
def make_agent():
    agents = []

    def make(**kwargs):
        agents.append(SoarGapAgent(**kwargs))
        return agents[-1]

    yield make
    for agent in agents:
        agent.close()


def test_without_learning_every_situation_is_thought_through_every_time(make_agent):
    agent = make_agent(learning=False)
    for _ in range(2):
        for cues in SITUATIONS:
            result = agent.decide(cues)
            needed = facts_needed(cues)
            assert result.decision == reference_decision(cues), cues
            assert result.impasse == (needed > 0), cues
            assert len(agent.details["judged"].split()) == needed, cues
            assert result.steps == (needed + 2 if needed else 1), cues
            assert result.learned_total == 0


def test_with_learning_a_situation_needs_thinking_only_once(make_agent):
    agent = make_agent(learning=True)
    seen = set()
    for _ in range(2):
        for cues in SITUATIONS:
            result = agent.decide(cues)
            first_time = situation(cues) not in seen
            assert result.decision == reference_decision(cues), cues
            assert result.impasse == (facts_needed(cues) > 0 and first_time), cues
            seen.add(situation(cues))


def test_a_chunk_leads_directly_from_cues_to_an_answer(make_agent):
    agent = make_agent(learning=True)
    agent.decide(HARD)
    (chunk,) = agent.learned_rules()
    for value in HARD.values():
        assert value in chunk["text"]
    assert agent.decide(HARD).steps == 1


def test_facts_match_the_table():
    import re

    from agents.soar.gap_agent import RULE_FILES
    from env.knowledge import gap_facts

    text = RULE_FILES[1].read_text()
    pattern = r"\^relation (\w+) \^gap (\w+) \^speed (\w+)\).*?\^result (\w+)\)"
    facts = re.findall(pattern, text, re.S)
    assert {(r, g, s): v for r, g, s, v in facts} == gap_facts()
    assert len(facts) == 27
