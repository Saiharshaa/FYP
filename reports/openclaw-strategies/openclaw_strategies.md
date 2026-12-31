# The harness's strategies in OpenClaw (exploratory)

Qwen2.5-Coder 7B, 40 pilot problems, 400 candidates. OpenClaw / harness, same candidates and seeds. The reference as a skill is the third version, asked with a recorded request (`../openclaw-skill/reference_style.md`).

## As a skill that the agent loads

| strategy | seeds | no verdict | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|---|---|
| reference | 3 | 5.8% | 0.53 / 0.64 | 0.28 / 0.27 | 0.18 / 0.10 | -0.11 [-0.28, 0.06] |

## As an agent of its own

| strategy | seeds | no verdict | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|---|---|
| reference | 3 | 22.5% | 0.47 / 0.64 | 0.20 / 0.27 | 0.30 / 0.10 | -0.18 [-0.30, -0.04] |

## As an agent, the task's function name accepted

| strategy | seeds | no verdict | MCC | FAR | FRR | MCC difference [95% CI] |
|---|---|---|---|---|---|---|
| reference | 3 | 2.5% | 0.61 / 0.64 | 0.25 / 0.27 | 0.14 / 0.10 | -0.04 [-0.16, 0.09] |
