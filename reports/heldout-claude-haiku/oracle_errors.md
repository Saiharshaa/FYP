# Sources of diffref-v2 errors: verify-heldout-claude-haiku (exploratory)

3690 judgements; 34/369 references disagree with the canonical solution on their own inputs, and 0 did not run.

| error | source | count |
|---|---|---|
| false accept | shared error (reference wrong too) | 0 (0%) |
| false accept | coverage gap (reference consistent) | 90 (100%) |
| false reject | wrong reference | 124 (85%) |
| false reject | other (candidate errors/timeouts on generated inputs) | 22 (15%) |
| correct code, no verdict | unusable reference (not in the shares above) | 0 |

P(wrong candidate accepted | reference wrong) = 0.000; | reference consistent = 0.069; difference -0.069 [95% CI -0.143, -0.011], problem bootstrap

Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong references and subtler wrong candidates, so the accept gap is an association, not a causal effect. Post-hoc, exploratory analysis.
