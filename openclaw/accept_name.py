"""The same replies with one correction: where the model gave its reference the name from the task, the name becomes `reference` (exploratory, 2026-12-31).

In the pilot check the agent of its own lost 24 of 120 turns this way. The instructions forbid the name, so in the check these replies stay unusable. This copy
shows what the agent's references are worth if the harness is less strict. No model is asked. The copy goes through the sandbox like every other run.

    PYTHONPATH=src VERIFIER_CONFIG=configs/pilot_local.toml .venv/bin/python openclaw/accept_name.py gen-pilot-mac-x7b-openclaw-agent-awake gen-pilot-mac-x7b-openclaw-agent-renamed
"""
import json
import re
import sys
from pathlib import Path


def accept(reply: str, name: str) -> str:
    """The reply with every NAME as a word replaced, if it defines NAME at the start of a line and never defines `reference`."""
    if "def reference" in reply or not re.search(rf"^def {re.escape(name)}\(", reply, re.M):
        return reply
    return re.sub(rf"\b{re.escape(name)}\b", "reference", reply)


def main(old: str, new: str, results: str = "results") -> None:
    from verifier.corpus.labelling import load_problems
    problems, a, b, n = load_problems(), Path(results) / old, Path(results) / new, 0
    b.mkdir(parents=True, exist_ok=True)
    with open(b / "log.jsonl", "w") as f:
        for r in map(json.loads, open(a / "log.jsonl")):
            reply = accept(r["response"], problems[r["problem_id"]]["entry_point"])
            n += reply != r["response"]
            f.write(json.dumps({**r, "run_id": new, "response": reply}, ensure_ascii=False) + "\n")
    meta = json.loads((a / "verify_meta.json").read_text())
    (b / "verify_meta.json").write_text(json.dumps({**meta, "run_id": new, "changed": f"the function's name in {n} replies"}, indent=1))
    for name in ("exec_args.txt", "verifier_config.txt"):
        (b / name).write_text((a / name).read_text())
    print(n, "replies changed")


if __name__ == "__main__":
    main(*sys.argv[1:])
