# Reference against reading over all strictness settings (exploratory)

| Verifier, problems | verdicts per side | AUC reading | AUC reference | difference | incorrect code accepted if every reading must accept | total error, majority of references minus one | any reference minus one |
|---|---|---|---|---|---|---|---|
| Qwen 7B, held-out | 3 | 0.75 | 0.93 | +0.173 [+0.115, +0.231] | 43% | -0.047 [-0.085, -0.009] | +0.029 [-0.020, +0.081] |
| Qwen 7B, MBPP+ | 3 | 0.75 | 0.86 | +0.106 [+0.038, +0.174] | 43% | -0.018 [-0.060, +0.024] | -0.034 [-0.090, +0.020] |
| Qwen 7B, MBPP+ unused | 3 | 0.76 | 0.85 | +0.097 [+0.061, +0.136] | 38% | -0.030 [-0.058, -0.002] | -0.066 [-0.106, -0.026] |
| DeepSeek, held-out | 2 | 0.75 | 0.84 | +0.090 [+0.022, +0.158] | 5% | - | - |

The area for reading is too low here, because two of its three seeds give almost the same verdicts. `reports/best-cutoff/best_cutoff.md` works it out from the model's own probabilities.
