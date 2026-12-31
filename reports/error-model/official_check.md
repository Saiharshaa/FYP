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
| Qwen 7B, MBPP+ unused | 0.546 | 0.405 | 0.235 | 0.186 | -0.049 [-0.114, +0.016] | -0.359 [-0.432, -0.283] | -0.218 [-0.283, -0.157] | 18.6% / 1.8% / 9.1% | 2.9% / 37.3% / 28.6% | 679 of 8280 |
| Qwen 14B, MBPP+ unused | 0.478 | 0.366 | 0.189 | 0.177 | -0.012 [-0.056, +0.033] | -0.301 [-0.382, -0.222] | -0.189 [-0.255, -0.125] | 15.8% / 1.3% / - | 3.2% / 38.5% / - | 90 of 2760 |
| DeepSeek, MBPP+ unused | 0.888 | 0.488 | 0.258 | 0.196 | -0.061 [-0.130, +0.003] | -0.692 [-0.771, -0.617] | -0.292 [-0.374, -0.215] | 20.2% / 2.8% / 0.0% | 3.4% / 29.0% / 0.0% | 500 of 2760 |
| Qwen 14B, held-out | 0.304 | 0.256 | 0.106 | 0.093 | -0.013 [-0.051, +0.026] | -0.210 [-0.327, -0.105] | -0.162 [-0.265, -0.075] | 9.8% / 1.4% / - | 0.8% / 13.5% / - | 20 of 1230 |

Qwen 7B, MBPP+: the official solution of Mbpp/737 does not equal its own second answer, so it rejects all correct code there. Without it: predicted 0.185, observed 0.133, observed - predicted -0.052 [-0.124, +0.011], observed - reading -0.405 [-0.514, -0.301].

Claude Opus, MBPP+: the official solution of Mbpp/737 does not equal its own second answer, so it rejects all correct code there. Without it: predicted 0.152, observed 0.129, observed - predicted -0.024 [-0.051, -0.007], observed - reading -0.085 [-0.168, -0.017].

Qwen 7B, MBPP+ unused: the official solution of Mbpp/787, Mbpp/794 does not equal its own second answer, so it rejects all correct code there. Without it: predicted 0.235, observed 0.183, observed - predicted -0.052 [-0.114, +0.009], observed - reading -0.356 [-0.427, -0.281].

Qwen 14B, MBPP+ unused: the official solution of Mbpp/787, Mbpp/794 does not equal its own second answer, so it rejects all correct code there. Without it: predicted 0.189, observed 0.174, observed - predicted -0.015 [-0.060, +0.031], observed - reading -0.296 [-0.381, -0.218].

DeepSeek, MBPP+ unused: the official solution of Mbpp/787 does not equal its own second answer, so it rejects all correct code there. Without it: predicted 0.258, observed 0.193, observed - predicted -0.065 [-0.129, -0.002], observed - reading -0.695 [-0.766, -0.618].

## Only the inputs that came with a wrong or unusable reference

Where the verifier's reference is right, the official solution repeats its verdicts, so only these judgements can contradict the prediction.

| Verifier | judgements | incorrect accepted | correct rejected | total error | predicted (g + e) | difference |
|---|---|---|---|---|---|---|
| Qwen 7B, held-out | 640 of 3690 | 3.7% | 33.0% | 0.367 | 0.110 | +0.257 [-0.020, +0.535] |
| Qwen 7B, MBPP+ | 710 of 3000 | 2.9% | 34.2% | 0.371 | 0.185 | +0.186 [-0.129, +0.461] |
| Qwen 14B, pilot | 150 of 1200 | 0.0% | 35.4% | 0.354 | 0.182 | +0.171 [-0.205, +0.513] |
| DeepSeek, held-out | 770 of 3690 | 3.3% | 19.7% | 0.230 | 0.164 | +0.066 [-0.179, +0.321] |
| Claude Haiku, held-out | 340 of 3690 | 0.6% | 31.0% | 0.316 | 0.080 | +0.236 [-0.061, +0.579] |
| Claude Sonnet, held-out | 220 of 3690 | 0.7% | 53.2% | 0.539 | 0.051 | +0.488 [-0.062, +0.942] |
| Claude Opus, held-out | 90 of 3690 | 0.0% | 0.0% | 0.000 | 0.069 | -0.069 [-0.136, -0.015] |
| Claude Opus, MBPP+ | 320 of 3000 | 0.0% | 29.3% | 0.293 | 0.152 | +0.141 [-0.224, +0.670] |
| Qwen 7B, MBPP+ unused | 2571 of 8280 | 2.0% | 36.9% | 0.390 | 0.235 | +0.155 [-0.004, +0.303] |
| Qwen 14B, MBPP+ unused | 670 of 2760 | 1.3% | 38.5% | 0.398 | 0.189 | +0.209 [+0.015, +0.407] |
| DeepSeek, MBPP+ unused | 660 of 2760 | 2.8% | 27.9% | 0.307 | 0.258 | +0.049 [-0.133, +0.236] |
| Qwen 14B, held-out | 220 of 1230 | 1.4% | 13.5% | 0.149 | 0.106 | +0.043 [-0.155, +0.328] |
