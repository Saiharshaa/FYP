"""The five strategies in OpenClaw against the same prompts in the harness (exploratory; the 7B on the 40 pilot problems).

Each strategy's text comes word for word from the harness. OpenClaw gives it to the 7B as a skill that the agent loads, or as the AGENTS.md of an agent of
its own (openclaw/run_strategies.py). Same candidates and seeds as in the harness, so the two are compared in pairs (95% bootstrap over problems). Voting is the
majority of three readings, in OpenClaw as in the harness. A turn without a verdict counts as a rejection, as everywhere. The references are those of the pilot
check of 31 December, whose sandbox run compared them with all candidates: the skill's third version, asked with a recorded request, and the agent of its own.
A reply that holds a whole line of its instructions repeats them and does not answer. Such replies are counted. The verdict rule reads them as any other reply.

    python -m verifier.analysis.openclaw_strategies --out reports/openclaw-strategies
"""
from __future__ import annotations

import argparse
import dataclasses
import json
from collections import defaultdict
from pathlib import Path

from verifier.analysis.compare import Item, load_items, paired
from verifier.analysis.late_checks import slim

HARNESS, RUN = "verify-pilot-mac-x7b", "verify-pilot-mac-x7b-openclaw-{}"
#             the harness's strategy, its name in OpenClaw, seeds
STRATEGIES = {"reading": ("direct-swapped", "direct-swapped-openclaw-{}", [0]), "voting": ("direct-swapped", "direct-swapped-openclaw-{}", [0, 1, 2]),
              "reasoning": ("reason", "reason-openclaw-{}", [0]), "self-written tests": ("selftest-v2", "selftest-openclaw-{}", [0, 1, 2])}
REFERENCE = {"skill": ("gen-pilot-mac-x7b-openclaw-steps", "diffref-openclaw-skill"), "agent": ("gen-pilot-mac-x7b-openclaw-agent-awake", "diffref-openclaw-agent")}
WAYS = {"skill": "a skill that the agent loads", "agent": "an agent of its own"}
LENIENT = "agent, the task's function name accepted"  # openclaw/accept_name.py: 24 of the agent's 120 references had that name and not `reference`
TEXTS = {("skill", "reading"): "workspace-strategies/skills/read-verdict/SKILL.md", ("skill", "reasoning"): "workspace-strategies/skills/reason-verdict/SKILL.md",
         ("skill", "self-written tests"): "workspace-strategies/skills/selftest-oracle/SKILL.md", ("agent", "reading"): "workspace-agent-reading/AGENTS.md",
         ("agent", "reasoning"): "workspace-agent-reasoning/AGENTS.md", ("agent", "self-written tests"): "workspace-agent-selftest/AGENTS.md"}
OPENCLAW = Path(__file__).parents[3] / "openclaw"
REFERENCE[LENIENT] = ("gen-pilot-mac-x7b-openclaw-agent-renamed", "diffref-openclaw-agent")


def references(results: str, run: str, strategy: str) -> list:
    """What each reference said about each candidate, from the sandbox's own file."""
    d = Path(results) / run
    corpus = json.loads((d / "verify_meta.json").read_text())["corpus_run"]
    right = {(r["problem_id"], r["candidate_id"]): r["correct"] for r in map(json.loads, open(Path(results) / corpus / "corpus.jsonl"))}
    rows = [r for r in map(json.loads, open(d / "exec_records.jsonl")) if r["strategy"] == strategy]
    if len(rows) % len(right) or not rows:
        raise ValueError(f"{run}: {len(rows)} verdicts for {len(right)} candidates")
    return [Item(f"{corpus}:{r['problem_id']}", f"{r['candidate_id']}#s{r['seed']}", bool(right[r["problem_id"], r["candidate_id"]]), r["verdict"]) for r in rows]


def repeats(results: str, run: str, strategy: str, way: str, name: str) -> int:
    """Replies that hold at least one whole line (40 characters or more) of the instructions."""
    text = (OPENCLAW / TEXTS[way, name]).read_text()
    lines = [x.strip() for x in (text.split("---", 2)[2] if text.startswith("---") else text).splitlines() if len(x.strip()) >= 40]
    log = {(r["problem_id"], r["candidate_id"], r["seed"]): r["response"] for r in map(json.loads, open(Path(results) / run / "log.jsonl")) if r["strategy"] == strategy}
    return sum(any(x in reply for x in lines) for reply in log.values())


def vote(items: list) -> list:
    """One item per candidate: accepted if most of its readings accepted it."""
    by = defaultdict(list)
    for x in items:
        by[x.problem_id, x.candidate_id.split("#")[0]].append(x)
    return [dataclasses.replace(v[0], candidate_id=f"{c}#vote", verdict=sum(x.verdict is True for x in v) > len(v) / 2) for (_, c), v in by.items()]


def build(results: str = "results") -> dict:
    out = {}
    for way in REFERENCE:
        run, out[way] = RUN.format(way), {}
        for name, (harness, ours, seeds) in STRATEGIES.items() if (Path(results) / run / "log.jsonl").exists() else ():
            try:
                a = load_items(results, run, ours.format(way), seeds)
            except ValueError:  # not finished
                continue
            b = load_items(results, HARNESS, harness, seeds)
            silent = sum(x.verdict is None for x in a) / len(a)
            if name == "voting":
                a, b = vote(a), vote(b)
            out[way][name] = {**slim(paired(a, b)), "no verdict": silent, "seeds": seeds}
            if name != "voting":  # it counts the readings again
                out[way][name]["repeats its instructions"] = repeats(results, run, ours.format(way), way, name)
        if (Path(results) / REFERENCE[way][0] / "exec_records.jsonl").exists():
            a, b = references(results, *REFERENCE[way]), load_items(results, HARNESS, "diffref-v2", [0, 1, 2])
            out[way]["reference"] = {**slim(paired(a, b)), "no verdict": sum(x.verdict is None for x in a) / len(a), "seeds": [0, 1, 2]}
    return {way: rows for way, rows in out.items() if rows}


def markdown(d: dict) -> str:
    L = ["# The harness's strategies in OpenClaw (exploratory)", "", "Qwen2.5-Coder 7B, 40 pilot problems, 400 candidates. OpenClaw / harness, same candidates and seeds. The reference as a skill is the third version, asked with a recorded request (`../openclaw-skill/reference_style.md`).", ""]
    for way, table in d.items():
        L += [f"## As {WAYS.get(way, 'an ' + way)}", "", "| strategy | seeds | no verdict | MCC | FAR | FRR | MCC difference [95% CI] |", "|---|---|---|---|---|---|---|"]
        L += [f"| {k} | {len(v['seeds'])} | {v['no verdict']:.1%} | " + " | ".join(f"{v[m]['reference']:.2f} / {v[m]['reading']:.2f}" for m in ("mcc", "far", "frr"))
              + f" | {v['mcc']['diff']:+.2f} [{v['mcc']['ci'][0]:.2f}, {v['mcc']['ci'][1]:.2f}] |" for k, v in table.items()] + [""]
        told = {k: v["repeats its instructions"] for k, v in table.items() if "repeats its instructions" in v}
        if told:
            L += ["Replies that repeat their instructions and do not answer: " + ", ".join(f"{k} {n}" for k, n in told.items()) + ".", ""]
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.openclaw_strategies")
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="reports/openclaw-strategies")
    a = ap.parse_args(argv)
    d, o = build(a.results), Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "openclaw_strategies.json").write_text(json.dumps(d, indent=1) + "\n")
    (o / "openclaw_strategies.md").write_text(markdown(d))
    print(markdown(d))


if __name__ == "__main__":
    main()
