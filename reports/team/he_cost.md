# What the second agent costs

Output tokens per start: the writer's answers up to the accepted one, and the checker's reference.

| who writes | what checks the answers | writer | checker | together |
|---|---|---|---|---|
| 7B | writer alone | 220 | 0 | 220 |
| 7B | examples | 265 | 0 | 265 |
| 7B | same model checks | 308 | 395 | 703 |
| 7B | other model checks | 303 | 741 | 1045 |
| DeepSeek | writer alone | 243 | 0 | 243 |
| DeepSeek | examples | 329 | 0 | 329 |
| DeepSeek | same model checks | 364 | 741 | 1105 |
| DeepSeek | other model checks | 371 | 395 | 767 |
| both writers | writer alone | 232 | 0 | 232 |
| both writers | examples | 297 | 0 | 297 |
| both writers | same model checks | 336 | 568 | 904 |
| both writers | other model checks | 337 | 568 | 906 |
