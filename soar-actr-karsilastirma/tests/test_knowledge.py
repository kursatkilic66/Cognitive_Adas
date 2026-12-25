from itertools import product

from env.knowledge import (
    CUES,
    DECISIONS,
    FACTS,
    facts_needed,
    gap_bin,
    reference_decision,
    situation,
    speed_bin,
)

ALL_CUES = [dict(zip(CUES, values, strict=True)) for values in product(*CUES.values())]


def test_fact_table_is_locked():
    """The table follows from the formulas; changing a number must be a decision."""
    safe = {key for key, value in FACTS.items() if value == "safe"}
    assert len(FACTS) == 27
    assert safe == {
        *(("follow", "long", s) for s in ("slow", "medium", "fast")),
        ("follow", "medium", "slow"), ("follow", "medium", "medium"),
        *(("cross", "long", s) for s in ("slow", "medium", "fast")),
        ("cross", "medium", "medium"), ("cross", "medium", "fast"),
        *(("change", "long", s) for s in ("slow", "medium", "fast")),
        ("change", "medium", "slow"),
    }  # fmt: skip


def test_bins():
    assert [gap_bin(s) for s in (0, 1.5, 3, 6)] == ["short", "medium", "long", "none"]
    assert [speed_bin(v) for v in (0, 6, 20)] == ["slow", "medium", "fast"]


def test_reference_examples():
    lane = dict(stream="lane", ahead="medium", side="long", speed="fast")
    assert reference_decision(lane) == "change"
    assert reference_decision(lane | {"side": "short"}) == "wait"
    assert reference_decision(lane | {"ahead": "long"}) == "go"
    crossing = dict(stream="crossing", ahead="none", side="medium", speed="slow")
    assert reference_decision(crossing) == "wait"
    assert reference_decision(crossing | {"speed": "medium"}) == "go"


def test_every_situation_has_a_decision():
    assert len(ALL_CUES) == 96
    for cues in ALL_CUES:
        assert reference_decision(cues) in DECISIONS
        assert facts_needed(cues) in (0, 1, 2)
        if cues["stream"] == "crossing":
            assert reference_decision(cues) != "change"


def test_situation_drops_only_cues_that_cannot_matter():
    decisions = {}
    for cues in ALL_CUES:
        found = reference_decision(cues), facts_needed(cues)
        assert decisions.setdefault(situation(cues), found) == found
