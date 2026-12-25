# Cognitive_Adas

How does a deliberate decision become automatic with practice? Two cognitive models, one in
Soar and one in ACT-R, drive in [highway-env](https://highway-env.farama.org/) and repeatedly
judge gaps in traffic: on a **highway**, at an **intersection** and at a **roundabout**. Both get
the same cues, the same knowledge, the same controls and the same traffic, so differences come
from the architectures. Thinking takes time, and the car keeps moving meanwhile.

Course project, Cognitive Architectures (CSE3271). Design, decisions and criteria: `CLAUDE.md`.
Tasks and schedule: `PROGRESS.md`.

| Part | Status |
| --- | --- |
| Scenarios, shared cues, experiment, analysis, tests | done |
| ACT-R model | done, results in `report/actr_results.md` |
| Soar model for this comparison (`agents/soar/gap_agent.py`) | done, results in `report/soar_results.md` |
| Report | `report/project_report.docx` |
| Soar highway demo (`run_soar.py`) | done, see `agents/soar/README.md` |

## Setup

Python 3.10 or newer. Run everything from the repository root.

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install highway-env==1.12.2 pandas matplotlib soar-sml pytest ruff
pytest -q
```

For ACT-R (tested on macOS, Apple Silicon); without it, its tests are skipped:

```bash
brew install sbcl
python -m tools.setup_actr      # downloads ACT-R 7.27.7 and builds it into third_party/
```

## Watch a driver

```bash
python -m env.runner --arch actr --scenarios intersection --seeds 0 --render
```

The same traffic, first drive and after 50 practice drives (`python -m analysis.demo`):

![Intersection, first drive and after practice](results/figures/demo_intersection.gif)

The Soar driver in the same traffic (`python -m analysis.demo intersection 2 --arch soar`):

![Intersection, Soar](results/figures/demo_soar_intersection.gif)

## Reproduce the results

```bash
python -m env.runner --arch reference
python -m env.runner --arch actr
python -m env.runner --arch soar
python -m analysis.criteria       # criteria K1-K7
python -m analysis.compare        # Soar and ACT-R side by side, Soar traces
python -m analysis.sensitivity    # exploratory runs
python -m analysis.traces         # worked examples
python -m analysis.plots          # figures
python -m analysis.diagram        # information flow of both models
python -m analysis.scenes         # one moment of each scenario with its cues
```

Every decision and episode is stored in `results/data/` and committed, so the analysis works
without installing ACT-R or Soar. The same seeds give the same numbers.

## Layout

| Path | Content |
| --- | --- |
| `env/knowledge.py` | The only source of knowledge: cues, 27 facts about gaps, reference decision |
| `env/scenarios.py`, `env/adapter.py` | highway-env scenarios and highway perception |
| `env/cues.py` | State of the simulation → cues; decision → action. Shared by both models |
| `env/agent_api.py`, `env/runner.py` | The interface of the models and the experiment |
| `agents/actr/` | `driver-model.lisp` (the model), `bridge.lisp` and `actr_agent.py` (connection) |
| `agents/soar/` | `gap_agent.py`, `rules/gap.soar` (comparison model) and the highway demo |
| `analysis/` | Criteria, figures, traces, exploratory runs, animation |

## How the Soar model was added

1. Write `agents/soar/gap_agent.py` with a class `SoarGapAgent(learning, seed)` that follows
   `Agent` in `env/agent_api.py`. It receives four symbolic cues and answers `go`, `wait` or
   `change`. The Python connection in `soar_agent.py` can be reused.
2. `Result.steps` is the number of decision cycles, `Result.impasse` must be `True` or `False`.
3. Situations that need thinking must lead to a tie impasse, and learning must be on
   (`chunk always`). Otherwise there is nothing that could become automatic.
4. Generate the facts with a `render_soar` function in `tools/gen_knowledge.py`. Do not write
   them by hand.
5. Run `python -m env.runner --arch soar`, then `python -m analysis.criteria` and
   `python -m analysis.plots`. The comparison (K3) and the Soar curves appear by themselves.
