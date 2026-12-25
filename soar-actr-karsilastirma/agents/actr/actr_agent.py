"""ACT-R driver model behind the shared Agent interface.

Each agent owns one Lisp process running the official ACT-R code. The model is
never reset between trials, because a reset would erase what it has learned.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from env.agent_api import Result
from env.knowledge import PRIOR_FACT_AGE_S, PRIOR_FACT_USES
from tools.setup_actr import CORE_PATH, find_sbcl

HERE = Path(__file__).resolve().parent
DECISIONS = {"g": "go", "w": "wait", "c": "change"}
REWARD_CORRECT = 10
REWARD_WRONG = 0


class ActrError(RuntimeError):
    """The Lisp process failed or gave no answer."""


class ActrAgent:
    def __init__(
        self,
        learning: bool,
        seed: int,
        extra_parameters: dict[str, float] | None = None,
        prior_uses: int = PRIOR_FACT_USES,
    ) -> None:
        """The last two arguments exist for the sensitivity analysis only."""
        if not CORE_PATH.exists():
            raise ActrError("ACT-R is not built yet. Run: python -m tools.setup_actr")
        command = [find_sbcl(), "--core", str(CORE_PATH), "--noinform", "--no-sysinit"]
        command += ["--no-userinit", "--disable-debugger"]
        command += ["--load", str(HERE / "bridge.lisp"), "--eval", "(serve)"]
        self._prior_uses = prior_uses
        self._log: list[str] = []
        self._process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        extra = " ".join(f":{name} {value}" for name, value in (extra_parameters or {}).items())
        try:
            self._send(f"(setf *learning* {'t' if learning else 'nil'})")
            self._send(f"(defvar *run-seed* {int(seed)})")
            self._send(f"(defvar *prior-uses* {int(prior_uses)})")
            self._send(f"(defvar *prior-age* {PRIOR_FACT_AGE_S})")
            self._send(f"(defvar *extra-parameters* '({extra}))")
            self._info = self._ask(f'(start-model "{HERE / "driver-model.lisp"}")')
        except BaseException:
            self.close()
            raise

    def decide(self, cues: dict[str, str]) -> Result:
        # Nobody close is an empty slot, see driver-model.lisp
        slots = " ".join(f"{name} {value}" for name, value in cues.items() if value != "none")
        answer = self._ask(f"(decide '({slots}))")
        if answer["key"] is None:
            raise ActrError(f"The model gave no response to {cues}")
        # Extra columns of the decision log. decision_ms leaves out the hand movement.
        self.details = {
            "decision_ms": answer["productions"][-1][1],
            "productions": " ".join(name for name, _ in answer["productions"]),
            "retrieved": " ".join(name or "FAILURE" for name, _ in answer["retrievals"]),
            "retrieval_ms": " ".join(str(ms) for _, ms in answer["retrievals"]),
        }
        return Result(
            decision=DECISIONS[answer["key"]],
            steps=len(answer["productions"]),
            time_ms=answer["time_ms"],
            retrievals=len(answer["retrievals"]),
            learned_total=answer["learned_total"],
        )

    def feedback(self, correct: bool) -> None:
        self._ask(f"(feedback {REWARD_CORRECT if correct else REWARD_WRONG})")

    def rest(self, seconds: float) -> None:
        self._ask(f"(rest-for {seconds:.3f})")

    def close(self) -> None:
        if self._process.poll() is None:
            self._process.stdin.close()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait()
        self._process.stdout.close()

    # ACT-R specific extras: used for the analysis, not by the experiment loop.

    def describe(self) -> dict[str, Any]:
        """Software versions and the parameter values ACT-R reports as active."""
        return self._info | {
            "prior_fact_uses": self._prior_uses,
            "prior_fact_age_s": PRIOR_FACT_AGE_S,
            "reward_correct": REWARD_CORRECT,
            "reward_wrong": REWARD_WRONG,
        }

    def learned_rules(self) -> list[dict[str, Any]]:
        """Name, utility and text of every compiled production."""
        return self._ask("(learned-rules)")

    def trace(self, cues: dict[str, str]) -> tuple[Result, list[str]]:
        """Decide once with the ACT-R trace switched on, for worked examples."""
        self._send("(sgp :v t :trace-detail medium)")
        self._log.clear()
        result = self.decide(cues)
        lines = list(self._log)
        self._send("(sgp :v nil)")
        return result, lines

    def _send(self, form: str) -> None:
        self._process.stdin.write(form + "\n")
        self._process.stdin.flush()

    def _ask(self, form: str) -> Any:
        self._send(form)
        for line in self._process.stdout:
            if line.startswith("@@ "):
                answer = json.loads(line[3:])
                if isinstance(answer, dict) and "error" in answer:
                    raise ActrError(f"{form}: {answer['error']}")
                return answer
            self._log.append(line.rstrip("\n"))
        raise ActrError("ACT-R stopped unexpectedly:\n" + "\n".join(self._log[-20:]))
