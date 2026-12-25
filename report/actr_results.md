# ACT-R side of the project: model, procedure and results

Material for the final report, in the order of the course template. Every number comes
from a file in `results/summary/`, named under each table. The Soar
model and the full comparison are in `soar_results.md`.

**Research question.** How do Soar's impasse-driven chunking and ACT-R's production
compilation, together with utility and base-level learning, differ in explaining the shift
from deliberate to automatic decisions when a driving agent repeatedly judges gaps in
traffic on a highway, at an intersection and at a roundabout?

**Hypotheses.** H1: decisions become faster only when learning is on. H2 (main): Soar
changes in one step after an impasse, ACT-R gradually. H3: ACT-R varies, Soar does not.
H4: practice transfers between scenarios that need the same knowledge. H5: faster
decisions make the driving safer.

## 1. Theoretical framework: the ACT-R account

### 1.1 Mechanisms

ACT-R (Anderson et al., 2004) explains the effect of practice with three mechanisms that
work at the same time.

- **Production compilation** (Taatgen & Lee, 2003). Two rules that fire in a row can be
  merged into one. If the first rule requested a fact and the second used it, the fact is
  built into the new rule and the retrieval disappears.
- **Utility learning.** Each rule has a utility *U*. After a decision,
  *U ← U + α (R − U)*, where *R* is the reward minus the time since the rule fired. The
  matching rule with the highest noisy utility fires. A compiled rule starts at utility 0
  and gains each time it is created again, so it takes over slowly.
- **Base-level learning.** The activation of a fact grows with use and decays with time:
  *B = ln(n / (1 − d)) − d ln(L)* for *n* uses over a lifetime of *L* seconds. Retrieval
  takes *F · e^(−A)* seconds, so practised facts are retrieved faster.

### 1.2 ACT-R column of the comparison table

| Criterion | ACT-R model |
| --- | --- |
| Representation | Symbolic chunks (situation, facts) and production rules, with numeric activation and utility |
| Memory and retrieval | One fact at a time; time and success depend on activation and noise |
| Learning and updating | Compilation of successive rules; utilities updated by reward; activation by use and time |
| Control and action | The matching rule with the highest noisy utility fires, one rule per 50 ms |
| Explanatory coverage | Choice, response time, gradual speed-up, variability, recall errors |
| Assumptions and limits | Perfect perception of symbolic cues; prior knowledge is assumed; parameters are not fitted to people |

### 1.3 CoALA map

CoALA (Sumers et al., 2024) was proposed for language agents. This model has no language
model; the framework names its memories, actions and decision cycle.

| CoALA element | In the ACT-R model | Information |
| --- | --- | --- |
| Working memory | `imaginal`, `goal`, `retrieval` buffers | Four cues; which gap is being judged; the current fact |
| Episodic memory | Not used | Single drives are not stored; they only change activations and utilities |
| Semantic memory | 27 facts | Is a gap of this size safe at this speed? For following, crossing and changing lane |
| Procedural memory | 16 hand-written rules plus compiled rules | When to retrieve, how to decide, what to do if recall fails |
| Internal actions | Retrieve, note the result, learn | Fetch a fact, move to the next question, update rules and activations |
| External actions | Key press: go, wait, change lane | Translated into the actions of highway-env |
| Decision cycle | Match → select by utility → fire → update | Starts when the situation changes, ends with the key press |

![Model](../results/figures/fig0_actr_model.png)

**Figure 0.** Information flow in the ACT-R model. Blue: one decision. Orange, dashed: learning.

## 2. Task and model

### 2.1 Scenarios, inputs and outputs

The models drive in highway-env 1.12.2 (Leurent, 2018).

| Scenario | Task | Gap that matters |
| --- | --- | --- |
| Highway | Three lanes, target speed 25 m/s, 30 s | To the car ahead; in the neighbouring lane |
| Intersection | Turn left without traffic lights, up to 40 s | Before crossing traffic; to the car ahead |
| Roundabout | Enter and leave on the opposite side, up to 40 s | Before cars on the ring or entering it; to the car ahead |

All scenarios ask one question: *is this gap large enough at my speed?* The model does not
see the simulation, but four symbolic cues that are assumed to be free of errors: `stream`
(neighbouring lane or crossing traffic), `ahead` and `side` (none, long, medium, short; borders
at 6, 3 and 1.5 s) and `speed` (slow, medium, fast; borders at 6 and 20 m/s). There are 96
combinations. The answer is go, wait or change lane. The scenario itself is not a cue.

The 27 facts follow from formulas with assumed values (`env/knowledge.py`). For example, a
following gap is safe if it covers a reaction time of 1 s and the difference between own
braking (3 m/s²) and hard braking of the car ahead (5 m/s²).

### 2.2 Decision rules

| Situation | Rules | Facts |
| --- | --- | --- |
| Nobody close | `open-lane`, `open-crossing` → go | 0 |
| Highway, car ahead | `judge-lane` → go if the gap is safe, change if it is unsafe and the next lane is free | 1 |
| Highway, both lanes occupied | … → `judge-side-lane` → change or wait | 2 |
| Crossing traffic | `judge-crossing` → wait if unsafe, go if safe and nobody is ahead | 1 |
| Crossing traffic and a car ahead | … → `crossing-safe-judge-ahead` → go or wait | 2 |
| A fact cannot be recalled | `fact-forgotten-wait` → wait, the safe default | |

### 2.3 Parameters

None of these values was fitted to data.

| Parameter | Learning off | Learning on | Status |
| --- | --- | --- | --- |
| `:epl` production compilation, `:ul` utility learning | off | on | experimental factor |
| `:bll` base-level decay *d* | off | 0.5 | experimental factor |
| `:alpha` utility learning rate α | – | 0.2 | ACT-R default |
| `:ans` activation noise, `:egs` utility noise | 0.25, 0.5 | same | project choice |
| `:lf` latency factor *F*, `:rt` retrieval threshold | 0.5, −2 | same | project choice |
| Reward | 10 correct, 0 wrong | same | project choice |
| Earlier uses of each fact | fixed activation −0.46 | 10 uses in 1000 s | assumption (see 5) |

### 2.4 Worked example

Highway, fast, medium gap ahead, long gap in the neighbouring lane. First encounter:

| Step | Time (ms) | Observed input / state | Retrieved information | Action and rationale | Resulting state |
| --- | --- | --- | --- | --- | --- |
| 1 | 50 | Car ahead, medium gap, fast | – | `judge-lane`: ask whether the gap is safe | Retrieval requested |
| 2 | 646 | Judging the lane | `follow-medium-fast`: unsafe | `judge-side-lane`: ask about the other lane | Second retrieval |
| 3 | 2215 | Judging the side lane | `change-long-fast`: safe | `side-lane-safe-change` | Key `c` requested |
| 4 | 2615 | Done | – | Hand movement | **Change lane** (correct) |

When the situation is repeated without interruption, one compiled rule answers at the 17th
encounter, in 200 ms and without retrieval: *fast, medium gap ahead, long gap beside → change
lane*. Part of the difference (250 ms) is hand preparation, which ACT-R skips when the same
key is pressed again.

**Failure case.** Right answers can come too late. In one recorded intersection episode (run
0, traffic 1002) the model without learning needed 1943 ms to answer "wait". By then the car
could no longer stop before the entry, and it crashed. The learning model answered the same
situation in 1097 ms, stopped, and arrived.

*Source: `actr_traces.txt`, traces A to E.*

## 3. Implementation and procedure

The model runs in the official ACT-R 7.27.7, built from source with SBCL 2.6.11. Python sends
the cues to the Lisp process and reads the answer.

- **Thinking takes time.** Until the answer is there, the car continues with its previous
  decision. The model is asked again when the cues change, at the earliest after 0.6 s.
- **Design.** Three scenarios × learning off/on, 10 simulated drivers each. A driver practises
  one scenario for 10 blocks of 5 episodes. Both conditions meet the same traffic.
- **Transfer.** With learning on, block 11 is a scenario that was not practised.
- **Reference driver.** It applies the facts without errors and without needing time, and shows
  how safely the shared perception and controls can drive.
- **Separate traffic.** Perception and controls were adjusted with the reference driver on
  seeds 0–99 only. All results use seeds 1000–1499.

The criteria were committed before the evaluation runs. A first set of runs was discarded:
the intersection of highway-env changed the behaviour of other cars in later episodes, so the
conditions did not meet the same traffic. After the correction all runs were repeated with
unchanged criteria and parameters.

`intersection-v0` and `roundabout-v0` are used, because in the newer versions some simulated
cars drive backwards and cause artificial crashes.

## 4. Results

### 4.1 Evaluation against the criteria

"Hard" decisions need at least one fact. The others take one step from the beginning.

| Criterion | Rule | Highway | Intersection | Roundabout | Outcome |
| --- | --- | --- | --- | --- | --- |
| K1 Accuracy, off / on | ≥ 95% | 99.92% / 99.99% | 99.88% / 100% | 99.94% / 99.95% | Met |
| K2 Practice, learning on | block 10 ≤ 60% of block 1 | 42.7% | 47.7% | 42.3% | Met |
| K2 Practice, learning off | 90–110% | 104.7% | 103.1% | 104.8% | Met |
| K3 First automatic decision (median encounter) | ACT-R later than Soar | 25 (Soar: 2) | 14 (Soar: 2) | 13.5 (Soar: 2) | Met |
| K4 Variability, learning on (SD) | ACT-R > 0, Soar = 0 | 244 ms | 311 ms | 306 ms | Met for ACT-R; Soar: 0, except 0.13 cycles at the intersection (not met) |

*Source: `criteria.csv`.* All 13 errors were recall failures that led to "wait". K4 is a weak
test for ACT-R, because noise is part of the model.

### 4.2 Decisions become faster (K2)

![Practice](../results/figures/fig1_practice.png)

**Figure 1.** Cost of hard decisions per block, relative to block 1.

With learning on, a hard intersection decision falls from 1079 ms to 515 ms. Without learning
nothing changes. *Source: `k2_practice_curve.csv`.*

### 4.3 Automatic decisions appear gradually (K3)

![Automatic decisions](../results/figures/fig2_automatic.png)

**Figure 2.** Share of hard decisions made without any retrieval, by encounter with the same
situation. Only situations met at least 40 times in a run.

In the first eight encounters almost every decision is deliberate. After that the share of
automatic decisions rises gradually and then varies between about 25% and 80%. It does not reach
100%: retrievals have become so fast by then that the compiled rule has only a small advantage,
and noise often selects the old path. Over all scenarios, 79% of the situations were decided
automatically at least once, at the 16th encounter in the median. Soar shows the single
step that H2 predicts: every situation was automatic from the second encounter on.

### 4.4 Transfer depends on shared knowledge (K5)

| Practised | New scenario | Cost relative to an unpractised driver | Automatic decisions |
| --- | --- | --- | --- |
| Intersection | Roundabout | **52.1%** | 46% |
| Roundabout | Intersection | **46.6%** | 50% |
| Highway | Roundabout | 103.7% | 3% |

*Source: `k5_transfer.csv`. Same traffic in both groups.*

A driver who practised at the intersection starts at the roundabout almost as fast as one who
practised there. Practice on the highway does not help. This was predicted: the intersection
and the roundabout need the same facts about crossing traffic, and the compiled rules contain
only the cues, not the scenario.

### 4.5 Learned rules (K6)

| Practised | Rules per driver | Direct rules (cues → action) |
| --- | --- | --- |
| Highway | 28.8 | 69% |
| Intersection | 13.7 | 83% |
| Roundabout | 9.3 | 98% |

*Counted after the transfer block. Source: `k6_learned_rules.csv`.* Every rule can be read as
text (`results/data/actr_rules.csv.gz`).

### 4.6 Faster decisions make driving safer (K7)

![Crashes](../results/figures/fig3_crashes.png)

**Figure 3.** Episodes with a crash in blocks 6–10 (250 per point, 95% intervals).

| Blocks 6–10 | Learning | Crashes | Time spent thinking | Answers still right when they came |
| --- | --- | --- | --- | --- |
| Highway | off / on | 11.2% / 4.0% | 70% / 43% | 71% / 85% |
| Intersection | off / on | 19.6% / 4.0% | 34% / 17% | 87% / 93% |
| Roundabout | off / on | 5.6% / 1.2% | 45% / 27% | 80% / 87% |

*Source: `k7_driving.csv`.*

Both models know the same facts and are almost always right. The difference is time: without
learning, more answers are outdated when they arrive. With learning, the crash rate moves
towards that of the reference driver (0–0.8%). At the intersection the learning driver is slower on
average (4.5 instead of 6.0 m/s), because it stops in time more often.

In many episodes that did not reach the exit, other cars had crashed and blocked the road.
They are counted as "not arrived", not as crashes.

## 5. Exploratory analyses

These were added **after** the main results were known and do not change any criterion.

**How certain is the difference in crashes?** Both conditions met the same 500 episodes per
scenario. Counting only episodes that one condition crashed and the other did not:

| All blocks | Only without learning | Only with learning | Sign test |
| --- | --- | --- | --- |
| Highway | 34 | 16 | p = .015 |
| Intersection | 76 | 15 | p < .001 |
| Roundabout | 24 | 1 | p < .001 |

*Source: `exploratory_paired_crashes.csv`.* The episodes of one driver are not independent, so
the p-values are approximate. The highway result is the weakest of the three.

**Does K2 depend on the assumptions?** The recorded situations were replayed with other
parameters. Values: cost in block 10 relative to block 1.

| Variant | Highway | Intersection | Roundabout |
| --- | --- | --- | --- |
| Main parameters | 42.2% | 45.1% | 40.5% |
| Prior knowledge: 5 / 20 uses (main: 10) | 31.4% / 55.5% | 31.2% / 58.4% | 29.3% / 56.0% |
| Learning rate α: 0.1 / 0.4 (main: 0.2) | 40.2% / 45.1% | 46.0% / 43.7% | 49.1% / 40.8% |
| Utility noise 0.25 (main: 0.5) | 41.5% | 42.9% | 41.8% |

*Source: `exploratory_sensitivity.csv`.* K2 would be met with every variant. The assumed prior
knowledge matters most: the better the facts are known at the start, the less there is to gain.

## 6. Interpretation and limits

- **H1 supported.** Decisions became faster only with learning.
- **H2 supported.** ACT-R became automatic gradually (median encounter 16), Soar in one step
  (encounter 2), in all three scenarios.
- **H3 supported for ACT-R.** The same situation takes different times. Errors were rare.
- **H4 supported.** Practice transferred only between scenarios that share knowledge.
- **H5 supported,** clearly at the intersection and the roundabout, less strongly on the highway.

**What the results show.** Compilation, utility learning and base-level learning can together
produce a gradual shift from deliberate to automatic decisions. In a moving car this matters
even when knowledge does not change, because a right answer can come too late.

**What they do not show.** No human data were collected or compared. The thinking times follow
from assumed parameters and must not be read as driver reaction times. The crash rates describe
this simulation, not road safety.

**Limitations and possible improvements.**

- The cues are symbolic and free of errors, so uncertain perception cannot cause mistakes.
- The knowledge is given and correct. The model learns to use it faster, not to know more.
- A learning driver decides more often per episode, because it spends less time thinking. The
  two conditions therefore differ slightly in the number and mix of situations. K2 corrects for
  the number of facts, not for every situation.
- The utility noise and the reward control how often a compiled rule wins and are not fitted.

## 7. References

Anderson and Taatgen were checked against Crossref, Sumers against arXiv. Check the others
before submission.

- Anderson, J. R., Bothell, D., Byrne, M. D., Douglass, S., Lebiere, C., & Qin, Y. (2004).
  An integrated theory of the mind. *Psychological Review, 111*(4), 1036–1060.
  https://doi.org/10.1037/0033-295X.111.4.1036
- Leurent, E. (2018). *An environment for autonomous driving decision-making* [Computer
  software]. GitHub. https://github.com/Farama-Foundation/HighwayEnv
- Sumers, T. R., Yao, S., Narasimhan, K., & Griffiths, T. L. (2024). Cognitive architectures
  for language agents. *Transactions on Machine Learning Research*.
  https://arxiv.org/abs/2309.02427
- Taatgen, N. A., & Lee, F. J. (2003). Production compilation: A simple mechanism to model
  complex skill acquisition. *Human Factors, 45*(1), 61–76.
  https://doi.org/10.1518/hfes.45.1.61.27224
- ACT-R 7.27.7 [Computer software]. http://act-r.psy.cmu.edu/software/

## 8. Use of generative AI

*Adapt to the instructor's directions.* The ACT-R model, the shared experiment and analysis
code and a first version of this text were written with Claude Code (Anthropic) from the team's
design decisions. The team must check the code, the numbers and the references, and be able to
explain all of them.
