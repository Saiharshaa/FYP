# Sources of diffref-v2 errors: verify-lcb50-claude (exploratory)

0 judgements; 0/0 references disagree with the canonical solution on their own inputs, and 0 did not run.

| error | source | count |
|---|---|---|
| false accept | shared error (reference wrong too) | 0 |
| false accept | coverage gap (reference consistent) | 0 |
| false reject | wrong reference | 0 |
| false reject | other (candidate errors/timeouts on generated inputs) | 0 |
| correct code, no verdict | unusable reference (not in the shares above) | 0 |

P(wrong candidate accepted | reference wrong) = nan; | reference consistent = nan; difference +nan

Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong references and subtler wrong candidates, so the accept gap is an association, not a causal effect. Post-hoc, exploratory analysis.
