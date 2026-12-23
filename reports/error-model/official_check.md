# Official solutions in place of the references, on the verifier's own inputs

Total error is FAR + FRR. The plan and the predictions were committed before the runs.

| Verifier | reading | own reference | predicted (g + e) | observed | observed - predicted | observed - reading | observed - own reference | incorrect accepted: inputs of right / wrong / unusable references | correct rejected: the same | no usable inputs |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen 7B, held-out | 0.544 | 0.253 | 0.110 | 0.120 | +0.010 [-0.028, +0.054] | -0.424 [-0.520, -0.317] | -0.133 [-0.218, -0.057] | 10.8% / 3.7% / - | 0.2% / 33.0% / - | 70 of 3690 |
| Qwen 7B, MBPP+ | 0.538 | 0.376 | 0.185 | 0.149 | -0.036 [-0.112, +0.037] | -0.389 [-0.498, -0.276] | -0.226 [-0.329, -0.126] | 14.7% / 2.9% / 0.0% | 1.9% / 36.2% / 0.0% | 310 of 3000 |
| Qwen 14B, pilot | 0.432 | 0.271 | 0.182 | 0.138 | -0.044 [-0.156, +0.054] | -0.294 [-0.486, -0.115] | -0.133 [-0.250, -0.030] | 10.9% / 0.0% / - | 0.0% / 35.4% / - | 10 of 1200 |
| DeepSeek, held-out | 0.678 | 0.470 | 0.164 | 0.130 | -0.035 [-0.106, +0.038] | -0.549 [-0.667, -0.442] | -0.340 [-0.434, -0.252] | 14.3% / 3.2% / 4.3% | 0.8% / 20.2% / 0.0% | 830 of 3690 |
| Claude Haiku, held-out | 0.097 | 0.127 | 0.080 | 0.096 | +0.016 [-0.008, +0.050] | -0.002 [-0.055, +0.057] | -0.031 [-0.084, +0.014] | 6.9% / 0.6% / - | 1.1% / 31.0% / - | 0 of 3690 |
| Claude Sonnet, held-out | 0.082 | 0.093 | 0.051 | 0.065 | +0.015 [-0.007, +0.048] | -0.016 [-0.089, +0.054] | -0.027 [-0.080, +0.016] | 5.1% / 0.7% / - | 0.0% / 53.2% / - | 10 of 3690 |
| Claude Opus, held-out | 0.075 | 0.076 | 0.069 | 0.066 | -0.003 [-0.009, -0.000] | -0.010 [-0.052, +0.046] | -0.010 [-0.028, +0.001] | 6.3% / 0.0% / - | 0.5% / 0.0% / - | 10 of 3690 |
| Claude Opus, MBPP+ | 0.212 | 0.191 | 0.152 | 0.144 | -0.009 [-0.044, +0.031] | -0.069 [-0.149, +0.015] | -0.047 [-0.112, +0.015] | 12.9% / 0.0% / - | 2.3% / 29.3% / - | 10 of 3000 |

Qwen 7B, MBPP+: the official solution of Mbpp/737 does not equal its own second answer, so it rejects all correct code there. Without it: predicted 0.185, observed 0.133, observed - predicted -0.052 [-0.124, +0.011], observed - reading -0.405 [-0.514, -0.301].

Claude Opus, MBPP+: the official solution of Mbpp/737 does not equal its own second answer, so it rejects all correct code there. Without it: predicted 0.152, observed 0.129, observed - predicted -0.024 [-0.051, -0.007], observed - reading -0.085 [-0.168, -0.017].
