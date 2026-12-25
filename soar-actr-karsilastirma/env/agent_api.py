"""The interface that both models implement for the comparison (env/runner.py).

agents/base.py is the older interface of run_soar.py, which drives with numeric input.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

CYCLE_S = 0.050  # assumed duration of one Soar decision cycle


@dataclass
class Result:
    decision: str  # "go" | "wait" | "change"
    steps: int  # Soar: decision cycles, ACT-R: productions fired
    time_ms: float | None = None  # ACT-R: until the key press. Soar: None
    retrievals: int | None = None  # ACT-R only
    impasse: bool | None = None  # Soar only: did a substate have to be opened?
    learned_total: int = 0  # chunks or compiled productions so far

    @property
    def thinking_s(self) -> float:
        """How long the car keeps doing what it did before."""
        return self.time_ms / 1000 if self.time_ms is not None else self.steps * CYCLE_S


class Agent(Protocol):
    def decide(self, cues: dict[str, str]) -> Result: ...

    def feedback(self, correct: bool) -> None: ...  # ACT-R: reward. Soar: nothing to do

    def rest(self, seconds: float) -> None: ...  # time without a decision, for forgetting

    def close(self) -> None: ...


# "off" and "on" switch learning. The reference driver knows everything and needs no time.
CONDITIONS = {"actr": ("off", "on"), "soar": ("off", "on"), "reference": ("none",)}


def make_agent(arch: str, condition: str, seed: int) -> Agent:
    """Create a fresh model. Imports are lazy so each model can run without the other."""
    if condition not in CONDITIONS[arch]:
        raise ValueError(f"{arch} has no condition {condition!r}")
    if arch == "reference":
        from agents.reference_agent import ReferenceAgent

        return ReferenceAgent()
    if arch == "actr":
        from agents.actr.actr_agent import ActrAgent

        return ActrAgent(learning=condition == "on", seed=seed)
    from agents.soar.gap_agent import SoarGapAgent  # to be added by the Soar side

    return SoarGapAgent(learning=condition == "on", seed=seed)
