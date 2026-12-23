# Sources of diffref-v2 errors: verify-mbpp100-claude (exploratory)

2990 judgements; 32/300 references disagree with the canonical solution on their own inputs, and 1 did not run.

| error | source | count |
|---|---|---|
| false accept | shared error (reference wrong too) | 49 (27%) |
| false accept | coverage gap (reference consistent) | 134 (73%) |
| false reject | wrong reference | 44 (54%) |
| false reject | other (candidate errors/timeouts on generated inputs) | 38 (46%) |
| correct code, no verdict | unusable reference (not in the shares above) | 0 |

P(wrong candidate accepted | reference wrong) = 0.215; | reference consistent = 0.129; difference +0.086 [95% CI -0.136, +0.330], problem bootstrap

Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong references and subtler wrong candidates, so the accept gap is an association, not a causal effect. Post-hoc, exploratory analysis.
