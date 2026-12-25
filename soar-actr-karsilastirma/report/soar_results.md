# Soar side of the project: model, results and comparison with ACT-R

Companion to `actr_results.md`. Scenarios, cues, facts, controls, traffic seeds and criteria are the same files for both models. Every
number comes from `results/summary/`.

## 1. Theoretical framework: the Soar account

- **Decision cycle.** Rules propose operators and state preferences between them. Soar selects one
  operator per cycle and applies it. All matching rules fire in parallel (Laird, 2022a).
- **Impasse and substate.** If the preferences do not single out one operator, a tie impasse
  occurs. Soar then opens a substate in which the model can reason about the choice.
- **Chunking.** When the substate returns a result, Soar compiles the reasoning behind it into a new
  rule (Laird et al., 1986). The rule applies the next time, so the impasse does not occur.

Production compilation in ACT-R also builds knowledge into rules, but a compiled rule starts with a
low utility and must win against the old path. A chunk is used at once. Laird (2022b) notes
that modelling human learning in Soar required a change so that rules have to be learned several
times before they are used. This project uses the standard behaviour.

| Criterion | Soar model |
| --- | --- |
| Representation | Symbolic working memory and rules; no numbers, no noise |
| Memory and retrieval | Facts are rules that match in the substate; retrieval cannot fail |
| Learning and updating | Chunking: one result of a substate becomes one rule, permanently |
| Control and action | Operators selected by preferences; an impasse leads to a substate |
| Explanatory coverage | Choice, two levels of cost (deliberate, automatic), sudden speed-up |
| Assumptions and limits | Perfect symbolic cues; 50 ms per cycle; no forgetting, variability or recall errors |

## 2. Model (`agents/soar/rules/gap.soar`)

![Model](../results/figures/fig0_soar_model.png)

**Figure 0b.** Information flow in the Soar model. Blue: one decision. Orange, dashed: learning.

| Step | What happens |
| --- | --- |
| Input | Four symbolic cues: `stream`, `ahead`, `side`, `speed` |
| Nobody close | Only *go* is proposed and selected: 1 decision cycle |
| Somebody close | *go*, *wait* (highway also *change*) are proposed without preferences: **tie impasse** |
| Substate | Judge one gap after the other with the 27 facts, in the same order as ACT-R |
| Result | A best preference for one answer: 3 cycles with one fact, 4 with two |
| Learning on | Chunking compiles the substate into one rule, cues → preference: 1 cycle from then on |

The model answers all 96 cue combinations like the reference decision (`tests/test_soar.py`). It
is deterministic, so the ten drivers differ only in the traffic they meet. One difference
in representation: the facts are rules in Soar (applied in the substate), but declarative
chunks with activation in ACT-R.

| CoALA element | Soar model | ACT-R model |
| --- | --- | --- |
| Working memory | State with cues, proposed answers, judged gaps | `imaginal`, `goal`, `retrieval` buffers |
| Semantic knowledge | 27 facts, encoded as rules | 27 facts in declarative memory |
| Procedural memory | Proposal, judging and result rules, plus chunks | 16 rules plus compiled rules |
| Episodic memory | Not used | Not used |
| Internal actions | Judge a gap in the substate; chunking | Retrieve a fact; compilation, utility and activation learning |
| External actions | go, wait, change | go, wait, change |
| Decision cycle | Propose → (impasse → substate) → select → apply | Match → select by utility → fire |

**Settings.** Soar 9.6.5 (package `soar-sml`, kernel 9.6.50).

| Setting | Learning off | Learning on | Status |
| --- | --- | --- | --- |
| Chunking | `chunk never` | `chunk always` | experimental factor |
| Time per decision cycle | 50 ms | same | assumption |
| Working memory | cleared before every decision | same; chunks are kept | project choice |

**Worked example.** Highway, fast, medium gap ahead, long gap beside. First encounter: tie
impasse, `follow-medium-fast` is unsafe, `change-long-fast` is safe, change lane; 4 cycles.
Second encounter: the chunk "fast, medium ahead, long beside → change" decides in 1 cycle. ACT-R
needed 17 uninterrupted encounters for the same rule. *Source: `soar_traces.txt`, `actr_traces.txt`.*

**Failure case.** Right answers can come too late here too. In one recorded highway episode (run 0,
traffic 1008) the driver without learning needed 3 to 4 cycles for each hard answer. All answers were
right when they were asked for, but two were outdated on arrival, and the car crashed. The learning driver
answered in 1 cycle and completed the same episode. *Source: `soar_traces.txt`.*

**Animations.** `demo_soar_*.gif` in `results/figures/` show the first drive and the drive after 50
practice drives, in the same traffic as the ACT-R animations.

## 3. Results against the criteria

58,568 Soar decisions in 3,150 episodes. H = highway, I = intersection, R = roundabout.

| Criterion | Rule | ACT-R (H / I / R) | Soar (H / I / R) | Soar outcome |
| --- | --- | --- | --- | --- |
| K1 Accuracy, learning on | ACT-R ≥ 95%, Soar 100% | 99.99 / 100 / 99.95% | 100 / 100 / 100% | Met |
| K2 Learning on, block 10 vs block 1 | ≤ 60% | 42.7 / 47.7 / 42.3% | 89.4 / 65.9 / 68.9% | **Not met** |
| K2 Learning off | 90–110% | 104.7 / 103.1 / 104.8% | 100 / 100 / 100% | Met |
| **K3 First automatic decision (median encounter)** | ACT-R later than Soar | 25 / 14 / 13.5 | **2 / 2 / 2** | **Met** |
| K4 Variability, learning on (SD) | ACT-R > 0, Soar 0 | 244 / 311 / 306 ms | 0 / 0.13 / 0 cycles | Not met at I |

*Source: `criteria.csv`.*

**K3.** In all 253 cases Soar was automatic at the second encounter and stayed so. ACT-R
reached a first automatic decision in 79% of its cases, and afterwards only about half of the
decisions were automatic.

![Automatic decisions](../results/figures/fig2_automatic.png)

**Why Soar misses K2.** The rule compares with block 1, but Soar learns most situations *during*
block 1: 96%, 73% and 77% of its hard decisions there were already automatic. The baseline
is therefore almost at the floor. It does not mean that Soar learns less. The criterion was
fixed before the runs and is reported as not met. An exploratory measure, added after seeing this,
compares with the driver without learning in the same block:

| Cost, % of learning off | Block 1 (H / I / R) | Block 10 (H / I / R) |
| --- | --- | --- |
| ACT-R | 67 / 91 / 95% | 27 / 43 / 38% |
| Soar | 32 / 51 / 48% | 29 / 34 / 33% |

![Against no learning](../results/figures/fig4_against_no_learning.png)

*Source: `compare_against_no_learning.csv`.*

**Why K4 is missed at the intersection.** Two rare situations were met for the first time in
block 10 (runs 6 and 7) and needed thinking once. Repeated situations always cost the same.

## 4. Transfer, learned rules and driving (descriptive)

| K5: practised → new | ACT-R | Soar |
| --- | --- | --- |
| Intersection → roundabout | 52.1% | 70.6% |
| Roundabout → intersection | 46.6% | 70.3% |
| Highway → roundabout | 103.7% | 100.0% |

Cost relative to an unpractised driver. Both models transfer only between scenarios that share
facts. The Soar percentages are higher because the unpractised Soar driver also learns within
that block; 99% and 96% of the transferred Soar decisions were automatic.

K6: a Soar driver learned 21.1 / 13.5 / 9.0 chunks on average (H / I / R, counted after
the transfer block), all of them direct rules from cues to an answer. ACT-R compiled 28.8 / 13.7 /
9.3 rules, 69 / 83 / 98% of them direct.

| K7: crashes, blocks 6–10 (250 episodes each) | Highway | Intersection | Roundabout |
| --- | --- | --- | --- |
| Reference driver | 0% | 0.8% | 0.8% |
| ACT-R off → on | 11.2 → 4.0% | 19.6 → 4.0% | 5.6 → 1.2% |
| Soar off → on | 3.6 → 0% | 0.8 → 0.8% | 0.8 → 0.8% |

In Soar, learning reduced crashes only on the highway (all blocks: 20 episodes crashed only
without learning, none only with it; sign test p < .001).
*Source: `k7_driving.csv`, `exploratory_paired_crashes.csv`.*

## 5. Limits of the comparison

- **The crash rates of the two models must not be compared directly.** A hard decision takes Soar
  150–200 ms (3–4 cycles × an assumed 50 ms, no hand movement). ACT-R without learning
  needs about 1.2–2.2 s, including retrieval and the key press. Knowledge and accuracy are practically
  equal, so the difference in crashes follows from these time assumptions. Compare each model
  with its own learning-off condition instead.
- The simulation moves in steps of 0.2 s, and thinking time is rounded to them. A Soar decision
  therefore costs either no step (1 cycle) or one step (3 or 4 cycles).
- Learning after one encounter follows from the noise-free symbolic cues and `chunk always`.
- No human data were used. The results show what the mechanisms produce, not how people drive.

## 6. Hypotheses

| Hypothesis | Result |
| --- | --- |
| H1 Faster only with learning | Without learning, neither model speeds up. With learning both do, but Soar misses the K2 threshold |
| H2 Soar in one step, ACT-R gradually (main) | Supported in all three scenarios |
| H3 ACT-R varies, Soar does not | Supported for repeated situations; the K4 rule fails at the intersection |
| H4 Transfer needs shared knowledge | Supported for both models |
| H5 Learning makes driving safer | ACT-R: in all scenarios. Soar: on the highway only |

**Answer to the research question.** Soar explains automatisation as the result of one resolved
impasse: all or nothing, and without variation. ACT-R explains it as competition between an old
and a new path: gradual, variable and never complete in these runs.

## 7. ACT-R analyses without a Soar counterpart

| ACT-R analysis | Why Soar has none |
| --- | --- |
| Parameter sensitivity (`exploratory_sensitivity.csv`) | It varies prior uses of the facts, learning rate and utility noise. The Soar model has none of them |
| Forced recall failure (trace D) | Facts are rules, so they cannot be forgotten |
| Retrieval times, and time with and without hand movement | No timed retrieval and no motor module; only cycles are counted |
| Rule utilities | Chunks have no utility here; they apply whenever they match |

The assumption with a comparable role in Soar is the 50 ms cycle. It scales the thinking time and so
affects the driving results (K7). It does not change how many encounters a situation needs.

## 8. References

Title and authors were checked against the publisher or arXiv page.

- Laird, J. E. (2022a). *Introduction to Soar*. arXiv. https://arxiv.org/abs/2205.03854
- Laird, J. E. (2022b). *An analysis and comparison of ACT-R and Soar*. arXiv.
  https://arxiv.org/abs/2201.09305
- Laird, J. E., Rosenbloom, P. S., & Newell, A. (1986). Chunking in Soar: The anatomy of a general
  learning mechanism. *Machine Learning, 1*, 11–46. https://doi.org/10.1007/BF00116249
