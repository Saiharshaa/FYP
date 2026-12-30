"""Why does the 7B write shorter references as a skill? The same request with one thing changed at a time (plan of 2026-12-30 in the notebook, exploratory).

Starts from one real request that OpenClaw sent after the 7B had loaded the skill (results/openclaw-packaging/request.json, not in the repository: it
holds OpenClaw's system prompt and local paths). For each pilot problem it puts that problem's message in, makes the change, and asks the model server
directly. By default the reply ends where `gen_inputs` begins, because only the length of `reference` is measured. Nothing the model writes is run here.
Saved replies are skipped. With --full the whole reply is kept, in the form that the sandbox takes.

    CTX=16384 scripts/serve_mac.sh start; .venv/bin/python openclaw/packaging_probe.py A B C D E F G H --seeds 0
    .venv/bin/python openclaw/packaging_probe.py A --seeds 0 1 2 --full gen-pilot-x7b-packA
"""
from __future__ import annotations

import argparse
import copy
import json
import time
import urllib.request
from pathlib import Path

from run_diffref_pilot import DIFFREF_V2, MODEL, skill_message
from run_local_skill import NAMED_SKILL, STRATEGY
from verifier.analysis.reference_style import share, statements
from verifier.corpus.labelling import load_problems
from verifier.harness.runlog import LogRecord, RunLog, _now
from verifier.harness.verify import load_corpus

FOLDER = Path("results/openclaw-packaging")
LAST_LINE = "Reply with the code block only. Do not run any code."
AFTER = "Do not repeat the docstring."
PLAIN_STEPS = " Write it in plain steps with loops and named variables, not as a single expression."
WHAT = {"A": "as OpenClaw sends it", "B": "A without the skill's last line", "C": "A with the request repeated after the skill", "D": "A without OpenClaw's system prompt",
        "E": "harness's prompt in the message, OpenClaw's system prompt and tools", "F": "harness's prompt alone", "G": "F with the skill's last line", "H": "A with a sentence that asks for plain steps"}


def text(m: dict) -> str:
    c = m.get("content")
    return c if isinstance(c, str) else "".join(x.get("text") or "" for x in c or [])


def once(old: str, new: str, s: str) -> str:
    if s.count(old) != 1:
        raise ValueError(f"{s.count(old)} times in the text: {old[:60]}")
    return s.replace(old, new)


def request(base: dict, condition: str, problem: dict, seed: int) -> dict:
    """The recorded request with this problem and one change."""
    q = copy.deepcopy(base)
    system, user, note, call, skill = q["messages"]  # what OpenClaw sends: its prompt, the user's message, a note with the date, the call and the skill
    u = text(user)
    stamp, tail = u[:u.index("]") + 2], u[u.index("\n\nRuntime: agent="):]  # OpenClaw's time stamp before the message and its line about the run after it
    user["content"], s = stamp + NAMED_SKILL + skill_message(problem) + tail, text(skill)
    q["seed"] = seed
    harness = DIFFREF_V2.build_prompt(problem)
    if condition == "A":
        pass
    elif condition == "B":
        skill["content"] = once(LAST_LINE, "", s).rstrip() + "\n"
    elif condition == "C":
        q["messages"].append({"role": "user", "content": skill_message(problem).removeprefix("/diffref-oracle ")})
    elif condition == "D":
        q["messages"] = [user, note, call, skill]
    elif condition == "E":
        user["content"] = stamp + harness + tail
        q["messages"] = [system, user, note]
    elif condition in ("F", "G"):
        q["messages"] = [{"role": "user", "content": harness if condition == "F" else harness.rstrip() + f"\n{LAST_LINE}\n"}]
        del q["tools"], q["tool_choice"]
    elif condition == "H":
        skill["content"] = once(AFTER, AFTER + PLAIN_STEPS, s)
    else:
        raise ValueError(condition)
    return q


def ask(q: dict, url: str = "http://127.0.0.1:8080/v1/chat/completions") -> dict:
    r = urllib.request.Request(url, data=json.dumps(q).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=600) as x:
        return json.load(x)


def summary(rows: list[dict], seeds: list[int] | None = None) -> str:
    L = ["| | what the 7B gets | seeds | references read | only one statement [95% CI] | median statements |", "|---|---|---|---|---|---|"]
    for c in WHAT:
        x = [r for r in rows if r["condition"] == c and (seeds is None or r["seed"] in seeds)]
        if not x:
            continue
        ok = [r for r in x if r["statements"]]
        s, n = share(ok, lambda r: r["statements"] == 1), sorted(r["statements"] for r in ok)
        L.append(f"| {c} | {WHAT[c]} | {', '.join(map(str, sorted({r['seed'] for r in x})))} | {len(ok)} of {len(x)} | {s['share']:.0%} [{100 * s['ci'][0]:.0f}, {100 * s['ci'][1]:.0f}] | {n[len(n) // 2]} |")
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("conditions", nargs="+", choices=sorted(WHAT))
    ap.add_argument("--corpus", default="pilot-mac-q15b")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0])
    ap.add_argument("--full", metavar="RUN", help="keep whole replies, as a run for the sandbox (one condition)")
    a = ap.parse_args(argv)
    base, problems = json.loads((FOLDER / "request.json").read_text()), load_problems()
    pids = list(dict.fromkeys(r["problem_id"] for r in load_corpus("results", a.corpus)[0]))
    if a.full:
        (condition,), log = a.conditions, RunLog(a.full, "results")
        done, strategy = log.completed(), STRATEGY["skill"]
        meta = Path("results") / a.full / "verify_meta.json"
        meta.parent.mkdir(parents=True, exist_ok=True)
        meta.write_text(json.dumps({"run_id": a.full, "corpus_run": a.corpus, "verifier_model": MODEL, "condition": f"packaging {condition}: {WHAT[condition]}", "strategies": {strategy: {"seeds": a.seeds}}}, indent=2))
        for s in a.seeds:
            for p in pids:
                if (p, "*", strategy, s) in done:
                    continue
                q, t0 = request(base, condition, problems[p], s), time.perf_counter()
                r = ask(q)
                log.append(LogRecord(run_id=a.full, problem_id=p, candidate_id="*", strategy=strategy, seed=s, prompt=f"packaging {condition}: {p}", response=r["choices"][0]["message"].get("content") or "", verdict=None,
                                     input_tokens=r["usage"]["prompt_tokens"], output_tokens=r["usage"]["completion_tokens"], latency_s=round(time.perf_counter() - t0, 3), timestamp=_now(), model=MODEL,
                                     temperature=q["temperature"], max_tokens=q["max_completion_tokens"], finish_reason=r["choices"][0]["finish_reason"]))
        print(a.full, "done")
        return
    path = FOLDER / "replies.jsonl"
    rows = [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    done = {(r["condition"], r["problem"], r["seed"]) for r in rows}
    with open(path, "a") as f:
        for s in a.seeds:
            for c in a.conditions:  # one condition after the other, because the server reuses the unchanged start of the request
                t0 = time.time()
                for p in pids:
                    if (c, p, s) in done:
                        continue
                    r = ask({**request(base, c, problems[p], s), "stop": ["def gen_inputs"]})["choices"][0]
                    reply = r["message"].get("content") or ""
                    rows.append({"condition": c, "problem": p, "seed": s, "statements": statements(reply.rstrip() + "\n```"), "finish": r["finish_reason"], "reply": reply})
                    f.write(json.dumps(rows[-1]) + "\n")
                    f.flush()
                print(f"{c}, seed {s}: {time.time() - t0:.0f} s", flush=True)
    print(summary(rows))


if __name__ == "__main__":
    main()
