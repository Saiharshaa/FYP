# Sources of diffref-v2 errors: verify-pilot-mac-x14b (exploratory)

1190 judgements; 15/120 references disagree with the canonical solution on their own inputs, and 1 did not run.

| error | source | count |
|---|---|---|
| false accept | shared error (reference wrong too) | 11 (15%) |
| false accept | coverage gap (reference consistent) | 60 (85%) |
| false reject | wrong reference | 72 (100%) |
| false reject | other (candidate errors/timeouts on generated inputs) | 0 (0%) |
| correct code, no verdict | unusable reference (not in the shares above) | 0 |

P(wrong candidate accepted | reference wrong) = 0.216; | reference consistent = 0.182; difference +0.033 [95% CI -0.287, +0.735], problem bootstrap

Caveats: 'reference wrong' means the canonical solution behaved differently on at least one generated input; that input may lie outside the specification (the canonical then raises). Harder problems produce both wrong references and subtler wrong candidates, so the accept gap is an association, not a causal effect. Post-hoc, exploratory analysis.
