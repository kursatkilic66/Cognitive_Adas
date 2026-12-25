"""Soar driver model behind the shared Agent interface (env/agent_api.py).

The rules are in rules/gap.soar, the facts about gaps in generated/knowledge.soar. The
model is deterministic: the seed only exists because the interface asks for it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import soar_sml as sml

from env.agent_api import CYCLE_S, Result
from env.knowledge import CUES

HERE = Path(__file__).resolve().parent
RULE_FILES = (HERE / "rules" / "gap.soar", HERE / "generated" / "knowledge.soar")
SUBSTATE_RULE = "judge*elaborate*name"  # fires when a tie impasse opens a substate


class SoarError(RuntimeError):
    """Soar rejected a command or gave no answer."""


class SoarGapAgent:
    def __init__(self, learning: bool, seed: int = 0) -> None:
        self._learning = learning
        # Without a listener on a network port, many models can run in parallel.
        self._kernel = sml.Kernel.CreateKernelInNewThread(sml.Kernel.kSuppressListener)
        if self._kernel.HadError():
            raise SoarError(self._kernel.GetLastErrorDescription())
        self._agent = self._kernel.CreateAgent("driver")
        for path in RULE_FILES:
            self.command(f'source "{path.as_posix()}"')
        self.command("chunk always" if learning else "chunk never")
        self._cues = None
        self._judged: list[str] = []
        self._impasse = False
        self._agent.RegisterForProductionEvent(
            sml.smlEVENT_AFTER_PRODUCTION_FIRED, self._on_fired, None
        )

    def decide(self, cues: dict[str, str]) -> Result:
        """One decision, starting from an empty working memory. Learned chunks remain."""
        if self._cues is not None:
            self._cues.DestroyWME()
            self._agent.Commit()
        self.command("init-soar")
        self._cues = self._agent.GetInputLink().CreateIdWME("cues")
        for name in CUES:
            self._cues.CreateStringWME(name, cues[name])
        self._agent.Commit()
        self._judged.clear()

        self._impasse = False
        before = self._agent.GetDecisionCycleCounter()
        self._agent.RunSelfTilOutput()
        cycles = self._agent.GetDecisionCycleCounter() - before
        decision = self._answer()
        if decision is None:
            raise SoarError(f"The model gave no response to {cues}")
        # Extra column of the decision log
        self.details = {"judged": " ".join(self._judged)}
        return Result(
            decision=decision,
            steps=cycles,
            impasse=self._impasse,
            learned_total=len(self._chunk_names()),
        )

    def feedback(self, correct: bool) -> None:
        pass  # chunking needs no reward

    def rest(self, seconds: float) -> None:
        pass  # chunks are not forgotten

    def close(self) -> None:
        self._kernel.DestroyAgent(self._agent)
        self._kernel.Shutdown()

    # Soar specific extras: used for the analysis, not by the experiment loop.

    def describe(self) -> dict[str, Any]:
        return {
            "version": self._kernel.GetSoarKernelVersion(),
            "chunking": "always" if self._learning else "never",
            "cycle_s": CYCLE_S,
        }

    def learned_rules(self) -> list[dict[str, Any]]:
        """Name and text of every chunk."""
        return [
            {"name": name, "text": self.command(f"print {name}").strip()}
            for name in self._chunk_names()
        ]

    def trace(self, cues: dict[str, str]) -> tuple[Result, list[str]]:
        """Decide once with the Soar trace switched on, for worked examples."""
        lines: list[str] = []
        self.command("watch 1 --productions --chunks")
        handler = self._agent.RegisterForPrintEvent(
            sml.smlEVENT_PRINT, lambda *event: lines.extend(event[-1].splitlines()), None
        )
        result = self.decide(cues)
        self._agent.UnregisterForPrintEvent(handler)
        self.command("watch 0")
        return result, lines

    def command(self, line: str) -> str:
        output = self._agent.ExecuteCommandLine(line)
        if not self._agent.GetLastCommandLineResult():
            raise SoarError(f"{line}: {output}")
        return output

    def _chunk_names(self) -> list[str]:
        words = [line.split()[0] for line in self.command("print --chunks").splitlines() if line]
        return [word for word in words if word.startswith("chunk")]

    def _on_fired(self, event, data, agent, name: str, instantiation: str) -> None:
        if name.startswith("fact*"):
            self._judged.append(name.removeprefix("fact*").replace("*", "-"))
        elif name == SUBSTATE_RULE:
            self._impasse = True

    def _answer(self) -> str | None:
        output = self._agent.GetOutputLink()
        for i in range(output.GetNumberChildren() if output is not None else 0):
            child = output.GetChild(i)
            if child.GetAttribute() == "answer":
                return child.ConvertToIdentifier().GetParameterValue("decision")
        return None
