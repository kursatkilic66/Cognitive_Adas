"""Write the fact files of each architecture from env/knowledge.py.

Usage:  python -m tools.gen_knowledge
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from env.knowledge import gap_facts

ROOT = Path(__file__).resolve().parents[1]
HEADER = "GENERATED from env/knowledge.py by tools/gen_knowledge.py -- DO NOT EDIT"


def render_actr() -> str:
    """One declarative chunk per fact."""
    lines = [f";;; {HEADER}", "", "(add-dm"]
    for (relation, gap, speed), result in gap_facts().items():
        lines.append(
            f"  ({relation}-{gap}-{speed} isa gap-fact relation {relation}"
            f" gap {gap} speed {speed} result {result})"
        )
    return "\n".join(lines) + ")\n"


def render_soar() -> str:
    """One rule per fact. It applies the "judge" operator of agents/soar/rules/gap.soar."""
    lines = [f"# {HEADER}"]
    for (relation, gap, speed), result in gap_facts().items():
        lines.append(
            f"""
sp {{fact*{relation}*{gap}*{speed}
   (state <s> ^operator <o>)
   (<o> ^name judge ^relation {relation} ^gap {gap} ^speed {speed})
-->
   (<s> ^judged <j>)
   (<j> ^relation {relation} ^result {result})}}"""
        )
    return "\n".join(lines) + "\n"


TARGETS: dict[str, Callable[[], str]] = {
    "agents/actr/generated/facts.lisp": render_actr,
    "agents/soar/generated/knowledge.soar": render_soar,
}


def main() -> None:
    for name, render in TARGETS.items():
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render())
        print(name)


if __name__ == "__main__":
    main()
