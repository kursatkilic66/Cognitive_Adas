import re

import pytest

from env.knowledge import gap_facts
from tools.gen_knowledge import ROOT, TARGETS


@pytest.mark.parametrize("name", TARGETS)
def test_generated_file_is_current(name):
    assert (ROOT / name).read_text() == TARGETS[name]()


def test_actr_facts_match_the_table():
    text = (ROOT / "agents/actr/generated/facts.lisp").read_text()
    facts = re.findall(r"relation (\w+) gap (\w+) speed (\w+) result (\w+)", text)
    assert {(r, g, s): v for r, g, s, v in facts} == gap_facts()
    assert len(facts) == 27
