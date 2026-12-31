# Which part of the packaging makes the 7B write one-line references? (exploratory)

40 pilot problems, one change to OpenClaw's request at a time (`openclaw/packaging_probe.py`).

| | what the 7B gets | seeds | references read | only one statement [95% CI] | minus A, points | median statements |
|---|---|---|---|---|---|---|
| A | as OpenClaw sends it | 0 | 40 of 40 | 48% [32, 62] |  | 4 |
| B | A without the skill's last line | 0 | 40 of 40 | 42% [28, 57] | -5 [-12, 0] | 4 |
| C | A with the request repeated after the skill | 0 | 40 of 40 | 32% [18, 48] | -15 [-30, -2] | 5 |
| D | A without OpenClaw's system prompt | 0 | 40 of 40 | 45% [30, 60] | -2 [-12, 5] | 4 |
| E | harness's prompt in the message, OpenClaw's system prompt and tools | 0 | 39 of 40 | 26% [13, 41] | -23 [-36, -10] | 6 |
| F | harness's prompt alone | 0 | 40 of 40 | 18% [8, 30] | -30 [-45, -15] | 6 |
| G | F with the skill's last line | 0 | 40 of 40 | 20% [8, 32] | -28 [-42, -15] | 6 |
| H | A with a sentence that asks for plain steps | 0 | 40 of 40 | 8% [0, 18] | -40 [-55, -25] | 6 |
| I | A with the skill's text as a message of the user, not as a tool's answer | 0 | 40 of 40 | 45% [30, 60] | -2 [-8, 0] | 4 |
| J | the problem and the skill's text in one message, nothing else | 0 | 40 of 40 | 20% [8, 32] | -28 [-42, -15] | 6 |
| K | an agent without tools that has the skill's text in AGENTS.md | 0 | 40 of 40 | 18% [8, 30] | -30 [-45, -15] | 6 |
| L | an agent without tools that gets the skill's text in the message, as OpenClaw writes a command | 0 | 40 of 40 | 20% [8, 32] | -28 [-42, -15] | 6 |
| M | the skill loaded first, then the problem in the next message | 0 | 40 of 40 | 25% [12, 38] | -22 [-38, -10] | 5 |
