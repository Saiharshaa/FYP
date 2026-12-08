# Cost per candidate judged: verify-mbpp100-mac-x7b

1000 candidates, 10.0 per problem. Execution strategies' model cost is amortised over a problem's candidates.

| strategy | kind | model calls / cand | output tokens / cand | input tokens / cand | median call s | sandbox s / cand |
|---|---|---|---|---|---|---|
| diffref-perf | execution | 0.10 | 44.4 | 37 | 34.5 | 0.858 |
| diffref-v2 | execution | 0.10 | 43.7 | 29 | 41.4 | 0.551 |
| direct | judgement | 1.00 | 7.1 | 237 | 1.3 | – |
| direct-swapped | judgement | 1.00 | 6.9 | 237 | 1.3 | – |
| selftest-v2 | execution | 0.10 | 20.6 | 23 | 16.8 | 0.085 |

Latency depends on the power state, which varied between runs; tokens are comparable across runs.
