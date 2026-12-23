# Sources of diffref-v2 errors: verify-heldout-claude-sonnet (exploratory)

3680 judgements; 22/369 references disagree with the canonical solution on their own inputs, and 1 did not run.

| error | source | count |
|---|---|---|
| false accept | shared error (reference wrong too) | 33 (33%) |
| false accept | coverage gap (reference consistent) | 67 (67%) |
| false reject | wrong reference | 55 (100%) |
| false reject | other (candidate errors/timeouts on generated inputs) | 0 (0%) |
| correct code, no verdict | unusable reference (not in the shares above) | 0 |

P(wrong candidate accepted | reference wrong) = 0.234; | reference consistent = 0.051; difference +0.183 [95% CI -0.077, +0.590], problem bootstrap

Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong references and subtler wrong candidates, so the accept gap is an association, not a causal effect. Post-hoc, exploratory analysis.
