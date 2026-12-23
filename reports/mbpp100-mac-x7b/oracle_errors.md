# Sources of diffref-v2 errors: verify-mbpp100-mac-x7b (exploratory)

2690 judgements; 71/300 references disagree with the canonical solution on their own inputs, and 31 did not run.

| error | source | count |
|---|---|---|
| false accept | shared error (reference wrong too) | 151 (61%) |
| false accept | coverage gap (reference consistent) | 98 (39%) |
| false reject | wrong reference | 125 (82%) |
| false reject | other (candidate errors/timeouts on generated inputs) | 27 (18%) |
| correct code, no verdict | unusable reference (not in the shares above) | 159 |

P(wrong candidate accepted | reference wrong) = 0.283; | reference consistent = 0.166; difference +0.117 [95% CI -0.049, +0.283], problem bootstrap

Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong references and subtler wrong candidates, so the accept gap is an association, not a causal effect. Post-hoc, exploratory analysis.
