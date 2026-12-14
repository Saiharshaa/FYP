# Cost per candidate judged: verify-lcb50-claude

500 candidates, 10.0 per problem. Execution strategies' model cost is amortised over a problem's candidates.

| strategy | kind | model calls / cand | output tokens / cand | input tokens / cand | median call s | sandbox s / cand |
|---|---|---|---|---|---|---|
| diffref-v2 | execution | 0.10 | 70.9 | 86 | 0.0 | 0.481 |
| direct-swapped | judgement | 1.00 | 33.5 | 1301 | 0.0 | – |

Latency depends on the power state, which varied between runs; tokens are comparable across runs.
