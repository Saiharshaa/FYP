# Cost per candidate judged: verify-mbpp100-claude

1000 candidates, 10.0 per problem. Execution strategies' model cost is amortised over a problem's candidates.

| strategy | kind | model calls / cand | output tokens / cand | input tokens / cand | median call s | sandbox s / cand |
|---|---|---|---|---|---|---|
| diffref-v2 | execution | 0.10 | 50.7 | 38 | 0.0 | 0.273 |
| direct-swapped | judgement | 1.00 | 69.3 | 304 | 0.0 | – |

Latency depends on the power state, which varied between runs; tokens are comparable across runs.
