# OpenClaw: the verification strategies as agents

[OpenClaw](https://github.com/openclaw/openclaw) runs agents that receive messages, call tools and load *skills*, which are folders with instructions for
one task. This folder puts the project's five verification strategies into it, and lets two agents write and check code together. The version is fixed:
`openclaw@2026.12.11`.

**Nothing a model writes is run here.** The agents only write text. References, tests and programs go to a sandbox on GitHub without a network connection
(`.github/workflows/exec-verify.yml`). No agent has a shell, can write files or can reach the web. An agent that loads a skill can read its own workspace
and nothing else.

## The five strategies, one command

| Strategy | Skill | What the agent returns |
|---|---|---|
| reading | `read-verdict` | CORRECT or INCORRECT |
| reasoning | `reason-verdict` | an analysis that ends in a verdict |
| voting | `read-verdict`, three seeds | the majority of three verdicts |
| self-written tests | `selftest-oracle` | `assert` statements for the sandbox |
| reference | `diffref-oracle` | a simple solution and 20 to 50 inputs for the sandbox |

```bash
CTX=16384 scripts/serve_mac.sh start                       # the model server (llama.cpp), port 8080
.venv/bin/python openclaw/given_call.py &                  # the adapter between OpenClaw and the model, port 8081
.venv/bin/python openclaw/run_strategies.py reading --as skill --corpus pilot-mac-q15b --run-id my-run --seeds 0
```

`--as skill` lets the agent load the text with a tool call. `--as agent` uses an agent without tools that has the same text in its `AGENTS.md`. The
instructions are those of the harness. Only the words that say where the problem stands had to change, and the reasoning agent has one more sentence (see
below). A test compares all texts.

## Two agents that write and check

`run_team.py` runs the turns of a writer and of a checker. The writer gets the problem and writes a program. The checker gets the same problem, never sees
the program, and writes a reference. The sandbox compares the two and also runs the examples printed in the problem. If the program fails, the writer is
asked again, at most twice. Both models, the 7B and DeepSeek-Coder-V2-Lite, take both roles. DeepSeek often writes such a long list of inputs that the
token limit cuts it off. Such a list is closed after its last whole input, for both checkers. The rules are in `src/verifier/harness/team.py`, the whole run
in `scripts/chains/team_chain.sh`, the analysis in `src/verifier/analysis/team.py`.

The usual check of the examples gives every program the problem's import lines. A program that forgot one then passes the examples and fails everything
else. This was found in the rehearsal. Before a writer had answered in the long run, the rule was changed: a program has to pass the examples as it stands
(`src/verifier/analysis/team_as_it_stands.py`, `scripts/chains/team_as_it_stands_chain.sh`). The result by the first rule is reported next to it.

## Why there are adapters

Small models do not call tools the way OpenClaw expects. Each adapter is a small server between the two and changes only what is listed.

| File | For | What it does |
|---|---|---|
| `tool_adapter.py` | Qwen2.5-Coder 7B | The model writes its tool calls as text. They become real calls, and the first call is started for it. |
| `likeliest_call.py` | the same | As above, but the call itself is not sampled. With one of three seeds nearly every turn had asked for a file that does not exist. |
| `given_call.py` | the same, for the other strategies | The call is written by the adapter. The 7B had taken the skill's name `read-verdict` for a tool in 16 of 16 turns and never loaded the skill. |
| `no_tools_adapter.py` | DeepSeek-Coder-V2-Lite | Its chat format has no place for tools, and the skill's text was dropped without a warning. The adapter loads the skill and passes the text on. |

## What was found so far

- **Claude Haiku** used the skill in all 369 turns, and it did not lose accuracy against the plain harness (O1 and O2, both confirmed).
- **The 7B, first version**, failed its registered test (O3): 63% of 369 turns loaded the skill and gave a usable reference, 80% were needed. Where it was
  loaded, 55% of the readable references were right, against 82% in the plain harness.
- **Why:** a skill's text reaches the model after the problem, in a message of its own. There the 7B follows it less well and often writes a single
  expression, which is right less often (`packaging_probe.py`).
- **The repair that passed a check on other problems** is one more sentence in the skill that asks for plain steps: 73% right references instead of 62%
  (`run_steps.py`). An agent of its own without tools (`run_agent.py`) did not pass.
- **On the held-out problems this third version** loaded the skill in all 369 turns, and 96% gave a usable reference. But only 65% of the readable ones were
  right. Its registered comparisons (O7, O8) wait for two other runs, the second version and the same agent without the skill.
- **After the printed examples the skill adds nothing with the 7B** (exploratory, planned before the numbers). If the examples run first and also check the
  reference, versions 1 and 3 stay level with the examples alone (MCC 0.75 and 0.74 against 0.75), while the same rule reaches 0.83 in the plain harness.
  So with this model run the examples, and call the strategy directly if you want more (`reports/openclaw-skill/checked.md`).
- **What held the agent of its own back was a name** (exploratory): in 24 of 120 replies the 7B names the function after the task and not `reference`.
  With that name accepted, 82% of its turns give a right reference, as many as in the plain harness. Its test on the held-out problems is O11 and O12.
- **The other strategies, first try:** with an agent of its own the 7B skipped the reasoning in 8 of 9 turns, until one more sentence told it to write the
  reasoning out. Self-written tests and reading worked at once.
- **Two agents, one writes and one checks:** of the wrong first answers that pass the printed examples, a checker of the same model stopped 27%, one of the
  other model 41% (O9, confirmed, but only by a rule amended before the run). With the other model as a checker 6.8% of the runs ended with a wrong accepted program, with the examples alone 10.0% (O10, confirmed).
  Runs with a right accepted program fell too, from 80.8% to 74.3%.

All predictions and results are dated in `notebook/LAB_NOTEBOOK.md`. The numbers are in `reports/openclaw-skill/` and `reports/team/`.

## Files

| File | Purpose |
|---|---|
| `run_diffref_pilot.py`, `openclaw.json5`, `workspace/` | first pilot: the plain prompt sent to an agent without tools |
| `openclaw-claude.json5` | the skill with Claude Haiku |
| `run_local_skill.py`, `openclaw-local-skill.json5`, `workspace-local/` | the skill with the 7B, first and second version |
| `run_steps.py`, `workspace-steps/` | third version |
| `run_agent.py`, `workspace-agent/` | the reference strategy as an agent of its own |
| `run_strategies.py`, `workspace-strategies/`, `workspace-agent-*/` | all strategies behind one command |
| `run_team.py`, `openclaw-team.json5`, `openclaw-team-checker.json5`, `workspace-coder/` | the two agents |
| `packaging_probe.py` | the same request with one thing changed at a time |
| `accept_name.py` | the agent's saved replies with the function's name corrected (exploratory) |
| `lost_turns.py` | asks turns again that were broken off because the Mac slept |

The skill text, settings and adapters of a registered run stay as they were when it was registered. A change becomes a new version.
