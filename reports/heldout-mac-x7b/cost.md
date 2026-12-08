# Cost per candidate judged: verify-heldout-mac-x7b

1230 candidates, 10.0 per problem. Execution strategies' model cost is amortised over a problem's candidates.

| strategy | kind | model calls / cand | output tokens / cand | input tokens / cand | median call s | sandbox s / cand |
|---|---|---|---|---|---|---|
| diffref-perf | execution | 0.10 | 45.7 | 45 | 39.7 | 0.263 |
| diffref-v2 | execution | 0.10 | 40.7 | 37 | 20.3 | 0.108 |
| direct | judgement | 1.00 | 7.1 | 435 | 2.3 | – |
| direct-swapped | judgement | 1.00 | 7.2 | 435 | 1.9 | – |
| selftest-v2 | execution | 0.10 | 23.5 | 31 | 13.0 | 0.049 |

Latency depends on the power state, which varied between runs; tokens are comparable across runs.
