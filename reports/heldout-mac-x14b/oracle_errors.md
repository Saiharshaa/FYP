# Sources of diffref-v2 errors: verify-heldout-mac-x14b (exploratory)

1210 judgements; 22/123 references disagree with the canonical solution on their own inputs, and 2 did not run.

| error | source | count |
|---|---|---|
| false accept | shared error (reference wrong too) | 42 (56%) |
| false accept | coverage gap (reference consistent) | 33 (44%) |
| false reject | wrong reference | 60 (92%) |
| false reject | other (candidate errors/timeouts on generated inputs) | 5 (8%) |
| correct code, no verdict | unusable reference (not in the shares above) | 11 |

P(wrong candidate accepted | reference wrong) = 0.288; | reference consistent = 0.098; difference +0.189 [95% CI +0.007, +0.407], problem bootstrap

Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong references and subtler wrong candidates, so the accept gap is an association, not a causal effect. Post-hoc, exploratory analysis.
