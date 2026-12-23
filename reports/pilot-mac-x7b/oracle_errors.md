# Sources of diffref-v2 errors: verify-pilot-mac-x7b (exploratory)

1180 judgements; 22/120 references disagree with the canonical solution on their own inputs, and 2 did not run.

| error | source | count |
|---|---|---|
| false accept | shared error (reference wrong too) | 58 (55%) |
| false accept | coverage gap (reference consistent) | 48 (45%) |
| false reject | wrong reference | 67 (89%) |
| false reject | other (candidate errors/timeouts on generated inputs) | 8 (11%) |
| correct code, no verdict | unusable reference (not in the shares above) | 4 |

P(wrong candidate accepted | reference wrong) = 0.468; | reference consistent = 0.192; difference +0.276 [95% CI -0.171, +0.614], problem bootstrap

Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong references and subtler wrong candidates, so the accept gap is an association, not a causal effect. Post-hoc, exploratory analysis.
