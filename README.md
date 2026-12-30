# Can a language model tell whether code is correct?

Final year project CCDS26-0044 (SC4079), College of Computing and Data Science, NTU, AY2026/27.
Supervisor: A/P Chee Wei Tan. Registered title: *Agentic Engineering for Collaborative Algorithm Design in OpenClaw*.

**[Live demo](https://saiharshaa.github.io/FYP/)** · [Results](reports/) · [Lab notebook](notebook/LAB_NOTEBOOK.md) · [Full setup and reproduction](docs/HANDOVER.md)

Coding agents often let one model write code and another approve it. This project measures how often that approval is wrong.
Programs whose correctness is known from strong hidden tests are shown to a *verifier* model, and every verdict is compared with the label.
Seven verifiers are measured, from 1.5B open models to frontier Claude models, with five ways of checking.

## Main result

A verifier can **read** the code and give a verdict. Or it can write its own simple **reference** solution and test inputs from the problem text, run both programs and compare the outputs.

| Verifier | Problems | Reading | Reference | Difference [95% CI] |
|---|---|---|---|---|
| Qwen2.5-Coder 7B | HumanEval+, 123 held out | 0.53 | 0.76 | **+0.23 [0.11, 0.35]** |
| Qwen2.5-Coder 7B | MBPP+, 276 unused | 0.48 | 0.62 | **+0.13 [0.05, 0.22]** |
| Qwen2.5-Coder 14B | HumanEval+, 123 held out | 0.69 | 0.74 | +0.06 [-0.07, 0.18] |
| Qwen2.5-Coder 14B | MBPP+, 276 unused | 0.53 | 0.63 | **+0.10 [0.02, 0.18]** |
| DeepSeek-Coder-V2-Lite | MBPP+, 276 unused | 0.18 | 0.50 | **+0.32 [0.21, 0.42]** |
| the same, better reading prompt | MBPP+, 276 unused | 0.45 | 0.50 | +0.06 [-0.03, 0.16] |
| DeepSeek-Coder-V2-Lite | HumanEval+, 123 held out | 0.37 | 0.47 | +0.11 [-0.05, 0.25] |
| Claude Haiku 5.5 | HumanEval+, 123 held out | 0.89 | 0.86 | -0.03 [-0.10, 0.04] |
| Claude Sonnet 5.5 | HumanEval+, 123 held out | 0.92 | 0.93 | 0.00 [-0.05, 0.05] |
| Claude Opus 5.5 | HumanEval+, 123 held out | 0.93 | 0.93 | 0.00 [-0.05, 0.04] |

*Matthews correlation with the true labels: 1 is perfect, 0 is no better than chance. Registered seed; every row is a pre-registered comparison. Over three seeds the
7B's MBPP+ gain is smaller, +0.09 [0.02, 0.17]. DeepSeek reads much better on MBPP+ when the prompt lists the answers in the other order, so it was tested against both orders. For the Qwen models the order used here was the better one wherever both were run. Against the other order the 7B's gain is larger on both benchmarks (+0.31 [0.22, 0.40] on MBPP+, also registered).*

- **A small model should not just read.** Reading, the 7B accepted 47% of the incorrect held-out programs, and with a reference 16%.
- **The better a model reads, the less a reference adds.** The 14B's reference helped on MBPP+, where false accepts fell from 31% to 19%. On HumanEval+ it was not clearly better: there the 14B reads much better than the 7B, but its references are no better.
- **Reading is not just set too leniently, at least for the 7B.** With the best order of the answers and the best cut-off on its own probabilities, chosen on the very problems it is tested on, its reading still trails its reference by 0.17 [0.04, 0.26] on HumanEval+.
  On MBPP+ the lead is no longer certain (+0.08 [-0.01, 0.13]; [results](reports/best-cutoff/best_cutoff.md), exploratory).
- **It is not shown for another model family.** DeepSeek's reference clearly beat only the weaker of its two reading prompts, and a better cut-off did as well.
- **But only on problems they can solve.** On newer LeetCode problems just a third of the 7B's references were right. Once a stronger model's code was added, no advantage was left (+0.02 [-0.14, 0.18], exploratory).
- **The three Claude models gain nothing from a reference**, because they already read this code well. They still missed most errors when another Claude model wrote the code: 65% for Opus by reading.
- **Why:** a reference wins on the problems that the verifier solved and loses on the others ([results](reports/error-model/solved_split.md)). On the same HumanEval+ problems it had to be right in about 53% of cases for the 7B, 80% for the 14B and nearly always for Claude. It was right in 81%, 80% and 91-97%.
  Even the benchmark's official solutions, used as references, reject correct code when the test inputs lie outside the problem ([results](reports/error-model/official_check.md)).
- **A stronger model is better used to write the program.** A reference is a program too. Keeping it as the answer did as well as using it to pick one of ten candidates, or better, in eleven of twelve runs, and one point worse in the other ([results](reports/own-program/own_program.md)).
- **A weak coder can hardly use a rejection.** When the 1.5B's rejected answers went back to it, 58% of the wrong ones came back as the same program. The pipeline solved 57.2% of 399 problems without a verifier, 58.5% with the 7B's reading and 59.6% with its reference.
  Throwing a rejected answer away and asking the task again would have solved 66.2% with the same reference ([results](reports/repair-pipeline/repair_pipeline.md)).
- **Some of what strong verifiers "miss" is doubtful in the benchmark itself.** How much depends on who judges the labels, so the results are given under several rules. The labels of correct programs hold up better: read one by one, about 1% were wrong ([results](reports/label-audit/label_audit.md)).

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

55 predictions, with their tests and settings, were committed here before the results that decide them. 45 predicted a direction, and 39 of these have been decided: 27 were confirmed, 11 were not,
and one was met only on its point estimate. The other 6 wait for runs that are under way. Nineteen of the 27 survive a correction for the number of tests ([details](reports/multiplicity/multiplicity.md)). The [lab notebook](notebook/LAB_NOTEBOOK.md) has every plan, result and correction with its date, including two faults found in the harness and what they changed.

## Repository

| Folder | Contents |
|---|---|
| `src/verifier/corpus` | writes candidate solutions and labels them with EvalPlus (HumanEval+, MBPP+) or LiveCodeBench |
| `src/verifier/strategies` | the prompts and verdict rules of each way of checking |
| `src/verifier/sandbox` | runs untrusted code |
| `src/verifier/harness` | model clients, logging and resuming |
| `src/verifier/analysis` | metrics, confidence intervals and every table in the report |
| `openclaw/`, `nemoir/` | the reference strategy as an OpenClaw skill, with an adapter for models that write tool calls as text, and as a NemoIR workflow |
| `web/` | the demo |
| `configs/`, `scripts/` | settings of each run and the scripts that ran them |
| `reports/` | results of every run |
| `notebook/` | the dated lab notebook |
| `tests/` | about 300 tests |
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
