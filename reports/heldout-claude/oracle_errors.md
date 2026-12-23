# Sources of diffref-v2 errors: verify-heldout-claude (exploratory)

3680 judgements; 9/369 references disagree with the canonical solution on their own inputs, and 1 did not run.

| error | source | count |
|---|---|---|
| false accept | shared error (reference wrong too) | 10 (10%) |
| false accept | coverage gap (reference consistent) | 88 (90%) |
| false reject | wrong reference | 9 (43%) |
| false reject | other (candidate errors/timeouts on generated inputs) | 12 (57%) |
| correct code, no verdict | unusable reference (not in the shares above) | 0 |

P(wrong candidate accepted | reference wrong) = 0.141; | reference consistent = 0.063; difference +0.078 [95% CI -0.095, +0.898], problem bootstrap

Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong references and subtler wrong candidates, so the accept gap is an association, not a causal effect. Post-hoc, exploratory analysis.
