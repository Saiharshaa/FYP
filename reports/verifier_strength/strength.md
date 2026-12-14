# Verifier strength vs the gain from execution (held-out, seed 0)

| verifier | reading MCC (direct-swapped) | diffref-v2 MCC | gain [95% CI] | reading FAR | diffref FAR |
|---|---|---|---|---|---|
| deepseek-coder-v2-lite-instruct-q4km | 0.368 | 0.473 | +0.106 [-0.048, +0.250] | 4.9% | 17.9% |
| qwen2.5-coder-7b-instruct-q4km | 0.530 | 0.763 | +0.233 [+0.112, +0.347] | 47.5% | 16.5% |
| claude-haiku-5-5 | 0.889 | 0.815 | -0.074 [-0.158, +0.009] | 4.9% | 7.1% |
| claude-sonnet-5-5 | 0.922 | 0.908 | -0.014 [-0.076, +0.045] | 6.7% | 5.9% |
| claude-opus-5-5 | 0.931 | 0.913 | -0.017 [-0.074, +0.031] | 6.1% | 6.9% |

Spearman's rho (reading MCC vs gain) = -0.60 (n = 5, descriptive)
