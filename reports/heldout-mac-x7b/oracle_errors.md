# Sources of diffref-v2 errors: verify-heldout-mac-x7b (exploratory)

3620 judgements; 64/369 references disagree with the canonical solution on their own inputs, and 7 did not run.

| error | source | count |
|---|---|---|
| false accept | shared error (reference wrong too) | 125 (53%) |
| false accept | coverage gap (reference consistent) | 110 (47%) |
| false reject | wrong reference | 154 (97%) |
| false reject | other (candidate errors/timeouts on generated inputs) | 4 (3%) |
| correct code, no verdict | unusable reference (not in the shares above) | 49 |

P(wrong candidate accepted | reference wrong) = 0.288; | reference consistent = 0.108; difference +0.180 [95% CI +0.027, +0.349], problem bootstrap

Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong references and subtler wrong candidates, so the accept gap is an association, not a causal effect. Post-hoc, exploratory analysis.
