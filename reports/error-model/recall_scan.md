# Reference replies that name the benchmark (exploratory)

The prompt never names it.

| Verifier, problems | replies | name the benchmark | problems |
|---|---|---|---|
| Qwen 7B, held-out | 369 | 0 | 0 |
| Qwen 7B, MBPP+ | 300 | 0 | 0 |
| Qwen 7B, LiveCodeBench | 150 | 3 | 1 |
| DeepSeek, held-out | 369 | 0 | 0 |
| Claude Haiku, held-out | 369 | 1 | 1 |
| Claude Sonnet, held-out | 369 | 47 | 19 |
| Claude Opus, held-out | 369 | 35 | 20 |
| Claude Opus, MBPP+ | 300 | 36 | 19 |
| Claude Opus, LiveCodeBench | 150 | 10 | 4 |

| Without the named problems | problems left | MCC reading | MCC reference | difference |
|---|---|---|---|---|
| Claude Haiku, held-out | 122 | 0.898 | 0.867 | -0.031 [-0.097, +0.032] |
| Claude Sonnet, held-out | 104 | 0.934 | 0.925 | -0.009 [-0.076, +0.056] |
| Claude Opus, held-out | 103 | 0.966 | 0.968 | +0.001 [-0.053, +0.049] |
| Claude Opus, MBPP+ | 81 | 0.855 | 0.874 | +0.019 [-0.033, +0.076] |
