"""A driver that applies env/knowledge.py without errors and without taking time.

It shows how well the shared cues and controls can drive at best.
"""

from __future__ import annotations

from env.agent_api import Result
from env.knowledge import solve


class ReferenceAgent:
    def decide(self, cues: dict[str, str]) -> Result:
        decision, _ = solve(cues)
        return Result(decision=decision, steps=0)

    def feedback(self, correct: bool) -> None:
        pass

    def rest(self, seconds: float) -> None:
        pass

    def close(self) -> None:
        pass
