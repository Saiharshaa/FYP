"""Why does the 7B write shorter references as a skill? The same request with one thing changed at a time (plan of 2026-12-30 in the notebook, exploratory).

Starts from one real request that OpenClaw sent after the 7B had loaded the skill (results/openclaw-packaging/request.json, not in the repository: it
holds OpenClaw's system prompt and local paths; K and L start from requests of an agent without tools). For each pilot problem it puts that problem's message in, makes the change, and asks the model server
directly. By default the reply ends where `gen_inputs` begins, because only the length of `reference` is measured. Nothing the model writes is run here.
Saved replies are skipped. With --full the whole reply is kept, in the form that the sandbox takes.

    CTX=16384 scripts/serve_mac.sh start; .venv/bin/python openclaw/packaging_probe.py A B C D E F G H --seeds 0
    .venv/bin/python openclaw/packaging_probe.py A --seeds 0 1 2 --full gen-pilot-x7b-packA
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from run_diffref_pilot import DIFFREF_V2, MODEL, skill_message
from run_local_skill import NAMED_SKILL, STRATEGY
from verifier.analysis.reference_style import share, statements
from verifier.corpus.labelling import load_problems
from verifier.harness.runlog import LogRecord, RunLog, _now
from verifier.harness.verify import load_corpus

FOLDER, REPORT = Path("results/openclaw-packaging"), Path("reports/openclaw-skill/packaging.json")
COMMAND = "/diffref-oracle "
LAST_LINE = "Reply with the code block only. Do not run any code."
AFTER = "Do not repeat the docstring."
PLAIN_STEPS = " Write it in plain steps with loops and named variables, not as a single expression."
WHAT = {"A": "as OpenClaw sends it", "B": "A without the skill's last line", "C": "A with the request repeated after the skill", "D": "A without OpenClaw's system prompt",
        "E": "harness's prompt in the message, OpenClaw's system prompt and tools", "F": "harness's prompt alone", "G": "F with the skill's last line", "H": "A with a sentence that asks for plain steps",
        "I": "A with the skill's text as a message of the user, not as a tool's answer", "J": "the problem and the skill's text in one message, nothing else",
        "K": "an agent without tools that has the skill's text in AGENTS.md", "L": "an agent without tools that gets the skill's text in the message, as OpenClaw writes a command",  # I to L were added after A to D had been seen
        "M": "the skill loaded first, then the problem in the next message"}  # added after A to I and K
BASE = {"K": "request_agents.json", "L": "request_message.json"}  # recorded from openclaw.json5 with workspace-agent and with workspace-local; all others change request.json
SKILL_TEXT = (Path(__file__).parent / "workspace-local/skills/diffref-oracle/SKILL.md").read_text().split("---\n", 2)[2].strip()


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
    q["seed"] = seed
    user, plain = q["messages"][1], skill_message(problem).removeprefix(COMMAND)
    u = text(user)
    stamp, tail = u[:u.index("]") + 2], u[u.index("\n\nRuntime: agent="):]  # OpenClaw's time stamp before the message and its line about the run after it
    if condition in BASE:
        user["content"] = stamp + (plain if condition == "K" else f"{SKILL_TEXT}\n\nUser input:\n{plain}") + tail
        return q
    system, user, note, call, skill = q["messages"]  # what OpenClaw sends: its prompt, the user's message, a note with the date, the call and the skill
    user["content"], s = stamp + NAMED_SKILL + skill_message(problem) + tail, text(skill)
    harness = DIFFREF_V2.build_prompt(problem)
    if condition == "A":
        pass
    elif condition == "B":
        skill["content"] = once(LAST_LINE, "", s).rstrip() + "\n"
    elif condition == "C":
        q["messages"].append({"role": "user", "content": plain})
    elif condition == "M":
        user["content"] = stamp + NAMED_SKILL + COMMAND.strip() + tail
        q["messages"].append({"role": "user", "content": plain})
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
    elif condition == "I":
        q["messages"] = [system, user, note, {"role": "user", "content": s}]
    elif condition == "J":
        q["messages"] = [{"role": "user", "content": plain + "\n\n" + s}]
        del q["tools"], q["tool_choice"]
    else:
        raise ValueError(condition)
    return q


def ask(q: dict, url: str = "http://127.0.0.1:8080/v1/chat/completions") -> dict:
    r = urllib.request.Request(url, data=json.dumps(q).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=600) as x:
        return json.load(x)


def against_a(rows: list[dict], c: str, n_boot: int = 2000) -> dict | None:
    """The share of one-statement references in version c minus that in A, for the problems and seeds that both have (95% CI over problems)."""
    one = {k: {(r["problem"], r["seed"]): r["statements"] == 1 for r in rows if r["condition"] == k and r["statements"]} for k in ("A", c)}
    d = {}
    for k in one["A"].keys() & one[c].keys():
        d.setdefault(k[0], []).append(one[c][k] - one["A"][k])
    if not d:
        return None
    keys, rng, mean = sorted(d), random.Random(0), lambda pick: sum(sum(d[p]) for p in pick) / sum(len(d[p]) for p in pick)
    boot = sorted(mean([rng.choice(keys) for _ in keys]) for _ in range(n_boot))
    return {"diff": mean(keys), "ci": [boot[int(0.025 * n_boot)], boot[int(0.975 * n_boot) - 1]], "pairs": sum(map(len, d.values()))}


def table(rows: list[dict]) -> dict:
    """For each version: which seeds, how many replies had a readable reference, and how many of those are a single statement (95% CI over problems)."""
    out = {}
    for c in WHAT:
        if x := [r for r in rows if r["condition"] == c]:
            ok = [r for r in x if r["statements"]]
            out[c] = {"what": WHAT[c], "seeds": sorted({r["seed"] for r in x}), "replies": len(x), "read": len(ok), "one statement": share(ok, lambda r: r["statements"] == 1),
                      "median statements": sorted(r["statements"] for r in ok)[len(ok) // 2], "minus A": against_a(rows, c) if c != "A" else None}
    return out


def summary(rows: list[dict]) -> str:
    L = ["| | what the 7B gets | seeds | references read | only one statement [95% CI] | minus A, points | median statements |", "|---|---|---|---|---|---|---|"]
    for c, t in table(rows).items():
        s, d = t["one statement"], t["minus A"]
        L.append(f"| {c} | {t['what']} | {', '.join(map(str, t['seeds']))} | {t['read']} of {t['replies']} | {s['share']:.0%} [{100 * s['ci'][0]:.0f}, {100 * s['ci'][1]:.0f}] | {f"{100 * d['diff']:+.0f} [{100 * d['ci'][0]:.0f}, {100 * d['ci'][1]:.0f}]" if d else ""} | {t['median statements']} |")
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("conditions", nargs="+", choices=sorted(WHAT))
    ap.add_argument("--corpus", default="pilot-mac-q15b")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0])
    ap.add_argument("--full", metavar="RUN", help="keep whole replies, as a run for the sandbox (one condition)")
    ap.add_argument("--jobs", type=int, default=1, help="with --full: requests sent at once (the server needs as many SLOTS)")
    a = ap.parse_args(argv)
    base, problems = {c: json.loads((FOLDER / BASE.get(c, "request.json")).read_text()) for c in a.conditions}, load_problems()
    pids = list(dict.fromkeys(r["problem_id"] for r in load_corpus("results", a.corpus)[0]))
    if a.full:
        (condition,), log = a.conditions, RunLog(a.full, "results")
        done, strategy = log.completed(), STRATEGY["skill"]
        meta = Path("results") / a.full / "verify_meta.json"
        meta.parent.mkdir(parents=True, exist_ok=True)
        meta.write_text(json.dumps({"run_id": a.full, "corpus_run": a.corpus, "verifier_model": MODEL, "condition": f"packaging {condition}: {WHAT[condition]}", "strategies": {strategy: {"seeds": a.seeds}}}, indent=2))

        def turn(p: str, s: int) -> LogRecord:
            q, t0 = request(base[condition], condition, problems[p], s), time.perf_counter()
            r = ask(q)
            return LogRecord(run_id=a.full, problem_id=p, candidate_id="*", strategy=strategy, seed=s, prompt=f"packaging {condition}: {p}", response=r["choices"][0]["message"].get("content") or "", verdict=None,
                             input_tokens=r["usage"]["prompt_tokens"], output_tokens=r["usage"]["completion_tokens"], latency_s=round(time.perf_counter() - t0, 3), timestamp=_now(), model=MODEL,
                             temperature=q["temperature"], max_tokens=q["max_completion_tokens"], finish_reason=r["choices"][0]["finish_reason"])

        with ThreadPoolExecutor(a.jobs) as pool:
            for f in as_completed([pool.submit(turn, p, s) for s in a.seeds for p in pids if (p, "*", strategy, s) not in done]):
                log.append(f.result())  # only this thread writes the log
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
                    r = ask({**request(base[c], c, problems[p], s), "stop": ["def gen_inputs"]})["choices"][0]
                    reply = r["message"].get("content") or ""
                    rows.append({"condition": c, "problem": p, "seed": s, "statements": statements(reply.rstrip() + "\n```"), "finish": r["finish_reason"], "reply": reply})
                    f.write(json.dumps(rows[-1]) + "\n")
                    f.flush()
                print(f"{c}, seed {s}: {time.time() - t0:.0f} s", flush=True)
    print(summary(rows))
    REPORT.with_suffix(".json").write_text(json.dumps(table(rows), indent=2))
    REPORT.with_suffix(".md").write_text(f"# Which part of the packaging makes the 7B write one-line references? (exploratory)\n\n40 pilot problems, one change to OpenClaw's request at a time (`openclaw/packaging_probe.py`).\n\n{summary(rows)}\n")


if __name__ == "__main__":
    main()
