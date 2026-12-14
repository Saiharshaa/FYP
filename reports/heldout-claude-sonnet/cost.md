# Cost per candidate judged: verify-heldout-claude-sonnet

1230 candidates, 10.0 per problem. Execution strategies' model cost is amortised over a problem's candidates.

| strategy | kind | model calls / cand | output tokens / cand | input tokens / cand | median call s | sandbox s / cand |
|---|---|---|---|---|---|---|
| diffref-v2 | execution | 0.10 | 48.9 | 50 | 0.0 | 0.043 |
| direct-swapped | judgement | 1.00 | 175.4 | 570 | 0.0 | – |

Latency depends on the power state, which varied between runs; tokens are comparable across runs.
