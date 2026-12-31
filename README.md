# Can a language model tell whether code is correct?

Final year project CCDS26-0044 (SC4079), College of Computing and Data Science, NTU, AY2026/27.
Supervisor: A/P Chee Wei Tan. Registered title: *Agentic Engineering for Collaborative Algorithm Design in OpenClaw*.

**[Live demo](https://saiharshaa.github.io/FYP/)** · [3-minute video](https://saiharshaa.github.io/FYP/demo.mp4) · [Results](reports/) · [Lab notebook](notebook/LAB_NOTEBOOK.md) · [Full setup and reproduction](docs/HANDOVER.md)

Coding agents often let one model write code and another approve it. This project measures how often that approval is wrong.
Programs whose correctness is known from strong hidden tests are shown to a *verifier* model, and every verdict is compared with the label.
Seven verifiers are measured, from 1.5B open models to frontier Claude models, with five ways of checking.

## Main result

A verifier can **read** the code and give a verdict. Or it can write its own simple **reference** solution and test inputs from the problem text, run both programs and compare the outputs. Without any model, one can also just **run the examples** that the problem prints.

Most programs here were written by a small model with 1.5 billion parameters, so mistakes are common and often easy to see. A strong author's mistakes are harder to catch (see below).

Three choices decide how good a verifier looks:

1. **What it is compared with.** Running the printed examples does at least as well as any of the three small verifiers here. On the first 100 MBPP+ problems even Claude Opus led only narrowly: by +0.06 [-0.03, 0.14] when reading and by +0.10 [0.02, 0.18] with its reference ([results](reports/statement-examples/statement_examples.md)). A small model is most useful on top of them. How much it adds depends on how many examples there are. If each held-out problem had only one, the examples alone would reach 0.61, clearly behind the 7B's reference. With two they are level with it ([results](reports/statement-examples/how_many.md), exploratory). Over all 539 older problems the examples alone let through 31% of the wrong programs.
   With the 7B's reference as well, which the examples check first, it is 16%, and 7% instead of 1% of the right programs are rejected ([results](reports/checked-reference/checked_reference.md), exploratory).
2. **Which answer the prompt lists first.** With CORRECT before INCORRECT the small verifiers accept 16 to 45 points more wrong programs. Only the 7B's reference beats reading in both orders on both benchmarks. The 14B's clearly beats only the weaker of the two orders, and DeepSeek's does so on MBPP+ only.
3. **Whose labels are used.** Strong models read this code well and gain nothing from a reference. Some of what they still "miss" is doubtful in the benchmark itself, and how much depends on who judges the labels, so results are given under several rules ([results](reports/label-agreement/)).

| Verifier | Problems | Reference | Reading, INCORRECT listed first | Gain | Reading, CORRECT listed first | Gain | Reference checked by the examples |
|---|---|---|---|---|---|---|---|
| *No model, examples only* | HumanEval+, 123 held out | | | | | | *0.75* |
| Qwen2.5-Coder 7B | | 0.76 | 0.53 | **+0.23 [0.11, 0.35]** | 0.40 | **+0.36 [0.25, 0.46]** † | **0.84** |
| Qwen2.5-Coder 14B | | 0.74 | 0.69 | +0.06 [-0.07, 0.18] | 0.63 | **+0.12 [0.004, 0.22]** | 0.79 |
| DeepSeek-Coder-V2-Lite | | 0.47 | 0.37 | +0.11 [-0.05, 0.25] | 0.40 | +0.07 [-0.09, 0.23] † | 0.81 |
| Claude Haiku 5.5 | | 0.86 | 0.89 | -0.03 [-0.10, 0.04] | not run | | **0.86** |
| Claude Sonnet 5.5 | | 0.93 | 0.92 | 0.00 [-0.05, 0.05] | not run | | **0.92** |
| Claude Opus 5.5 | | 0.93 | 0.93 | 0.00 [-0.05, 0.04] | not run | | **0.93** |
| *No model, examples only* | MBPP+, 276 unused | | | | | | *0.74* |
| Qwen2.5-Coder 7B | | 0.62 | 0.48 | **+0.13 [0.05, 0.22]** | 0.31 | **+0.31 [0.22, 0.40]** | 0.75 |
| Qwen2.5-Coder 14B | | 0.63 | 0.53 | **+0.10 [0.02, 0.18]** | 0.56 | +0.06 [-0.01, 0.14] | 0.74 |
| DeepSeek-Coder-V2-Lite | | 0.50 | 0.18 | **+0.32 [0.21, 0.42]** | 0.45 | +0.06 [-0.03, 0.16] | 0.71 |

*Programs by the 1.5B model. Matthews correlation with the true labels: 1 is perfect, 0 is no better than chance. Gains are reference minus reading with 95% intervals, bold if the interval excludes zero. In the last column bold means clearly better than the examples alone. Registered seed.
Every gain is a pre-registered comparison except the two marked †. The examples and the last column came at the end and are exploratory. Over three seeds the 7B's gain on MBPP+ is smaller, +0.09 [0.02, 0.17], and its checked reference differs from the examples by +0.07 [0.01, 0.14] on HumanEval+ and -0.02 [-0.07, 0.03] on MBPP+.*

What else was found:

- **A model should not check its own code.** Of its wrong programs that pass the printed examples, a model's own reference stopped 11%, another model's 35% (-24 points [-32, -17], pre-registered, five models). A model that got a problem wrong once mostly gets it wrong again. Another model also rejects a few more right programs, and for the strongest writer, Opus, no other model was clearly better. These programs were written as simple reference solutions, and almost a third of the wrong ones that pass the examples are only too slow. Without those the gap is -26 points [-36, -18] ([results](reports/shared-mistakes/he.md)).
- **Two agents in OpenClaw point the same way, less certainly.** One writes a program, the other checks it with a solution of its own, and a rejected answer is thrown away and asked again, at most twice. Of the wrong first answers that pass the printed examples, a checker of the same model stopped 27%, one of the other model 41% (-14 points [-25, -3], pre-registered). That holds only by a rule that was amended before the run. By the first rule it would just have missed (-9.4 points [-19.4, 0.1]). Most of the gap comes from DeepSeek's programs (25% against 47%), less from the 7B's (28% against 34%). With the examples alone 10.0% of the runs ended with a wrong program that was accepted, with the other model as a checker 6.8%. But the second check throws right programs away too: runs that ended with a right accepted one fell from 80.8% to 74.3% ([results](reports/team/he_as_it_stands.md)).
- **Reading is not just set too leniently, at least for the 7B.** With the best order and the best cut-off on its own probabilities, chosen on the very problems it is tested on, its reading still trails its reference by 0.17 [0.04, 0.26] on HumanEval+. On MBPP+ the lead is no longer certain (+0.08 [-0.01, 0.13]). For DeepSeek a better cut-off does as well as a reference ([results](reports/best-cutoff/best_cutoff.md), exploratory).
- **Reasoning first made the 7B a worse verifier.** With step-by-step reasoning before its verdict it reached 0.30 on HumanEval+, against 0.53 by reading (-0.23 [-0.33, -0.13]), and an answer took 317 tokens instead of 7. In 20 of 30 wrong rejections that were read, it named an error that the program doesn't have ([results](reports/reasoning-order/reasoning_order.md), exploratory).
- **Three different models voting do no better than the best of them.** With their references the 7B, the 14B and DeepSeek together reach 0.77 on HumanEval+ and 0.62 on MBPP+, level with the 7B's alone ([results](reports/model-vote/model_vote.md), exploratory).
- **A reference helps only on problems that the verifier can solve.** It wins on those and loses on the others ([results](reports/error-model/solved_split.md)). On newer LeetCode problems just a third of the 7B's references were right, and no advantage was left once a stronger model's code was added (+0.02 [-0.14, 0.18]).
- **Memory explains at most part of it.** Without the problems on which the 7B's reference nearly copies the official solution, its gain is +0.20 [0.08, 0.32] on HumanEval+ and +0.10 [-0.002, 0.20] on MBPP+ ([results](reports/recall-similarity/recall_similarity.md), exploratory). On the 79 held-out problems whose statement the 7B cannot go on with word for word it is +0.32 [0.19, 0.45] ([results](reports/recite/recite_split.md), exploratory). A model can still know a problem without reciting it.
- **A stronger author is much harder to check.** About 93% of Claude Haiku's programs were right, and no check helped to choose among them, but only 7 of the 123 problems had both right and wrong ones. The examples caught only 12% of its errors on HumanEval+. Of these 83, the 7B's checked reference missed 75% [44, 100] and Opus by reading 76% [50, 93]. They come from just 13 problems, and some of the labels are disputed ([results](reports/reader-checks/reader_checks.md)).
- **Opus reads well without hidden reasoning.** It gave 64% of its verdicts without any, on the easier programs, and there it reached 0.95, against 0.69 for the 7B ([results](reports/silent-verdicts/silent_verdicts.md), exploratory).
- **A stronger model is better used to write the program.** Keeping its reference as the answer did as well as using it to pick one of ten candidates, or better, in eleven of twelve runs ([results](reports/own-program/own_program.md)).
- **A weak coder can hardly use a rejection.** When the 1.5B's rejected answers went back to it, 58% of the wrong ones came back as the same program. The pipeline solved 57.2% of 399 problems without a verifier, 58.5% with the 7B's reading and 59.6% with its reference. Throwing them away and asking again would have solved 66.2% with the reference and 67.7% with the printed examples alone. With the checked reference that is 68.3%, no clear gain, but wrong answers passed on as good fall from 16% of all runs to 9% ([results](reports/repair-pipeline/repair_pipeline.md)).
- **A skill that works for one model can fail for another.** Packaged as an OpenClaw skill, the reference strategy worked as planned with Claude Haiku. With the 7B it failed its pre-registered test: 63% of the runs gave a usable reference where 80% were asked for, and only 36% gave a right one, against 81% without OpenClaw ([results](reports/openclaw-skill/openclaw_skill.md)). Two repairs of the skill reached 44% and 64%, and the same text as the standing instructions of an agent of its own 76%. Only this agent was clearly better than asking the 7B for a verdict inside OpenClaw, and only it added something clear to running the printed examples (MCC +0.07 [0.01, 0.14], exploratory, [results](reports/openclaw-skill/checked.md)).
- **The labels of correct programs hold up.** About 1% were found to be wrong ([results](reports/label-audit/label_audit.md)).

## How it works

```
 laptop: model calls only                       GitHub Actions: runs code, no models
 ------------------------                       ------------------------------------
 1. write 10 solutions per problem   ------->   2. label them with the hidden tests
 3. verifier reads the code, or
 4. verifier writes tests or a       ------->   5. run them against each solution
    reference
 6. analyse the logged verdicts      <-------      in an isolated sandbox
```

The machine that calls the models never runs their code. The sandbox has its own network namespace and refuses to start without one.
Every prompt, reply and setting is logged, and verdicts are always worked out from the log.

## Predictions made in advance

74 predictions, with their tests and settings, were committed here before the results that decide them. 61 predicted a direction, and 52 of these have been decided: 34 were confirmed, 16 were not,
and two were met only on their point estimates. The other 9 wait for runs that are under way. Twenty-three of the 34 survive a correction for the number of tests ([details](reports/multiplicity/multiplicity.md)). GitHub's own clock shows that each prediction was public before the sandbox run that decides it ([table](docs/REGISTRATION_TIMES.md), with the exceptions). The [lab notebook](notebook/LAB_NOTEBOOK.md) has every plan, result and correction with its date, including two faults found in the harness and what they changed.

## Repository

| Folder | Contents |
|---|---|
| `src/verifier/corpus` | writes candidate solutions and labels them with EvalPlus (HumanEval+, MBPP+) or LiveCodeBench |
| `src/verifier/strategies` | the prompts and verdict rules of each way of checking |
| `src/verifier/sandbox` | runs untrusted code |
| `src/verifier/harness` | model clients, logging and resuming |
| `src/verifier/analysis` | metrics, confidence intervals and every table in the report |
| `openclaw/`, `nemoir/` | all five strategies as OpenClaw skills and agents, two agents that write and check, and adapters for models that cannot call tools ([guide](openclaw/README.md)); the reference strategy as a NemoIR workflow |
| `web/` | the demo |
| `configs/`, `scripts/` | settings of each run and the scripts that ran them |
| `reports/` | results of every run |
| `notebook/` | the dated lab notebook |
| `tests/` | more than 400 tests |
| `scripts/independent_check.py` | works out the registered comparisons a second time, without the project's analysis code (same estimates) |

## Setup

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e ".[dev]" --no-deps
pytest
```

Tests that run code need Linux and are skipped on other systems. GitHub Actions runs all of them on every pull request.
[`docs/HANDOVER.md`](docs/HANDOVER.md) explains how to serve the models and repeat each experiment.

The logs with the models' verdicts are not published, so the reports can be read here but not recomputed without new model calls.
