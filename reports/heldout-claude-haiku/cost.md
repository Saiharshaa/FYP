# Cost per candidate judged: verify-heldout-claude-haiku

1230 candidates, 10.0 per problem. Execution strategies' model cost is amortised over a problem's candidates.

| strategy | kind | model calls / cand | output tokens / cand | input tokens / cand | median call s | sandbox s / cand |
|---|---|---|---|---|---|---|
| diffref-v2 | execution | 0.10 | 90.5 | 50 | 0.0 | 0.065 |
| direct-swapped | judgement | 1.00 | 209.3 | 570 | 0.0 | – |

Latency depends on the power state, which varied between runs; tokens are comparable across runs.
