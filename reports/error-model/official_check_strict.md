# Official solutions in place of the references, on the verifier's own inputs, strict comparison

Total error is FAR + FRR. The plan and the predictions were committed before the runs.

| Verifier | reading | own reference | predicted (g + e) | observed | observed - predicted | observed - reading | observed - own reference | incorrect accepted: inputs of right / wrong / unusable references | correct rejected: the same | no usable inputs |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen 7B, held-out | 0.544 | 0.235 | 0.084 | 0.101 | +0.018 [-0.015, +0.059] | -0.442 [-0.541, -0.335] | -0.133 [-0.218, -0.057] | 8.2% / 3.7% / - | 0.2% / 33.0% / - | 70 of 3690 |
| DeepSeek, held-out | 0.678 | 0.451 | 0.121 | 0.107 | -0.014 [-0.075, +0.047] | -0.571 [-0.681, -0.472] | -0.345 [-0.437, -0.257] | 10.0% / 3.4% / 4.3% | 0.8% / 20.2% / 0.0% | 830 of 3690 |
| Claude Haiku, held-out | 0.097 | 0.109 | 0.059 | 0.077 | +0.018 [-0.005, +0.051] | -0.020 [-0.064, +0.021] | -0.031 [-0.084, +0.014] | 4.8% / 0.6% / - | 1.1% / 31.0% / - | 0 of 3690 |
| Claude Sonnet, held-out | 0.082 | 0.074 | 0.030 | 0.047 | +0.017 [-0.004, +0.049] | -0.035 [-0.097, +0.017] | -0.027 [-0.080, +0.016] | 3.0% / 0.7% / - | 0.0% / 53.2% / - | 10 of 3690 |
| Claude Opus, held-out | 0.075 | 0.058 | 0.049 | 0.047 | -0.002 [-0.007, -0.000] | -0.028 [-0.062, -0.004] | -0.011 [-0.028, +0.000] | 4.4% / 0.0% / - | 0.5% / 0.0% / - | 10 of 3690 |
