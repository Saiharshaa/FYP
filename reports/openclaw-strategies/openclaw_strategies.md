# The harness's strategies in OpenClaw (exploratory)

Qwen2.5-Coder 7B, 40 pilot problems, 400 candidates. OpenClaw / harness, same candidates and seeds. The reference as a skill is the third version, asked with a recorded request (`../openclaw-skill/reference_style.md`).

## As a skill that the agent loads

| strategy | seeds | no verdict | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|---|---|
| reading | 1 | 0.0% | 0.30 / 0.44 | 0.14 / 0.65 | 0.56 / 0.03 | -0.14 [-0.36, 0.08] |
| reasoning | 1 | 10.2% | 0.03 / 0.19 | 0.74 / 0.83 | 0.24 / 0.05 | -0.17 [-0.43, 0.08] |
| self-written tests | 3 | 5.0% | 0.35 / 0.38 | 0.09 / 0.06 | 0.56 / 0.56 | -0.04 [-0.15, 0.07] |
| reference | 3 | 5.8% | 0.53 / 0.64 | 0.28 / 0.27 | 0.18 / 0.10 | -0.11 [-0.28, 0.06] |

Replies that repeat their instructions and do not answer: reading 0, reasoning 2, self-written tests 0.

## As an agent of its own

| strategy | seeds | no verdict | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|---|---|
| reference | 3 | 22.5% | 0.47 / 0.64 | 0.20 / 0.27 | 0.30 / 0.10 | -0.18 [-0.30, -0.04] |

## As an agent, the task's function name accepted

| strategy | seeds | no verdict | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|---|---|
| reference | 3 | 2.5% | 0.61 / 0.64 | 0.25 / 0.27 | 0.14 / 0.10 | -0.04 [-0.16, 0.09] |
