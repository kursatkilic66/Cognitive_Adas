"""The analysis must also work once Soar results are added, so fake both models."""

import math

import pandas as pd
import pytest

from analysis import criteria
from env.knowledge import facts_needed, reference_decision

SITUATIONS = [
    dict(stream="lane", ahead="long", side="none", speed="fast"),
    dict(stream="lane", ahead="medium", side="short", speed="fast"),
    dict(stream="lane", ahead="none", side="none", speed="fast"),
]


def write_fake_model(folder, arch, automatic_from):
    """A model that becomes automatic at a known encounter with each situation."""
    rows = []
    for practised, transfer in (("highway", "roundabout"), ("roundabout", "highway")):
        for block in range(1, 12):
            for repeat in range(4):
                for cues in SITUATIONS:
                    encounter = 4 * (block - 1) + repeat + 1
                    hard = facts_needed(cues) > 0 and encounter < automatic_from
                    decision = reference_decision(cues)
                    rows.append(
                        dict(
                            architecture=arch, condition="on", practised=practised,
                            scenario=practised if block < 11 else transfer, run_seed=0,
                            block=block, env_seed=1, step=0, **cues, decision=decision,
                            reference=decision, correct=1, facts_needed=facts_needed(cues),
                            steps=9 if hard else 1, learned_total=0, still_right=1,
                            time_ms=(1000 if hard else 250) if arch == "actr" else None,
                            retrievals=(2 if hard else 0) if arch == "actr" else None,
                            impasse=hard if arch == "soar" else None,
                        )
                    )  # fmt: skip
    path = folder / f"{arch}_decisions.csv.gz"
    pd.DataFrame(rows).to_csv(path, index=False)


@pytest.fixture
def decisions(tmp_path):
    write_fake_model(tmp_path, "soar", automatic_from=2)
    write_fake_model(tmp_path, "actr", automatic_from=9)
    return criteria.load_decisions(tmp_path)


def test_first_automatic_encounter(decisions):
    table = criteria.first_automatic(decisions)
    assert table.groupby("architecture")["first_automatic"].median().to_dict() == {
        "actr": 9,
        "soar": 2,
    }


def test_never_automatic_counts_as_infinity(tmp_path):
    write_fake_model(tmp_path, "actr", automatic_from=999)
    table = criteria.first_automatic(criteria.load_decisions(tmp_path))
    assert set(table["first_automatic"]) == {math.inf}


def test_practice_curve_starts_at_100_and_ignores_easy_decisions(decisions):
    table = criteria.practice_curve(decisions[decisions["architecture"] == "actr"])
    assert set(table[table["block"] == 1]["relative"]) == {100.0}
    assert set(table[table["block"] == 10]["relative"]) == {25.0}


def test_weighting_removes_the_effect_of_the_mix():
    hard = pd.DataFrame({"facts_needed": [1, 2, 2, 2], "cost": [500, 900, 900, 900]})
    assert criteria.weighted_cost(hard, pd.Series({1: 0.5, 2: 0.5})) == 700


def test_verdicts_compare_the_models(decisions):
    table = criteria.verdicts(decisions)
    main = table[(table["criterion"] == "K3") & (table["architecture"] == "actr vs soar")]
    assert set(main["outcome"]) == {"met"}
    assert set(table[table["criterion"] == "K1"]["outcome"]) == {"met"}


def test_transfer_is_compared_with_an_unpractised_driver(decisions):
    table = criteria.transfer(decisions).set_index("architecture")
    assert (table.loc["actr", "relative"] == 25).all()


def test_wilson_interval():
    low, high = criteria.wilson(5, 50)
    assert low == pytest.approx(0.0435, abs=1e-3) and high == pytest.approx(0.2136, abs=1e-3)
