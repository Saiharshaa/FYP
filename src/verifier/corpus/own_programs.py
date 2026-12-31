"""The verifiers' own programs as candidates: every saved reference becomes an answer to its problem, so that the benchmark's tests can label it.

A reference is the verifier's own solution under the name `reference`. It is graded with the import lines of the problem statement in front, as in
the strategy, and called through the problem's function name. A reply that was cut off inside its list of inputs is unusable as a reference, but its
program may be complete, and then it counts here. Nothing is executed: labelling runs in CI (label.yml).

    python -m verifier.corpus.own_programs            # writes results/own-<name>/log.jsonl and verifier_config.txt
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from verifier.strategies.exec_based import problem_imports

REFERENCE = "diffref-v2"
HE, FIRST, REST = "configs/heldout_local.toml", "configs/mbpp_local.toml", "configs/mbpp_unseen.toml"  # mbpp_unseen holds all 276 unused problems
UNUSED = lambda v, *suffixes: [f"gen-{p}-{v}{s}" for p in ("mbpp150-unseen", "mbpp126-rest") for s in suffixes]
RUNS = {  # new run: (its configuration, the runs that hold the references)
    "own-heldout-x7b": (HE, ["gen-heldout-mac-x7b"]), "own-heldout-xds": (HE, ["gen-heldout-mac-xds"]), "own-heldout-x14b": (HE, ["gen-heldout-mac-x14b"]),
    "own-heldout-haiku": (HE, ["gen-heldout-claude-haiku"]), "own-heldout-sonnet": (HE, ["gen-heldout-claude-sonnet"]), "own-heldout-opus": (HE, ["gen-heldout-claude"]),
    **{f"own-heldout-{x}": (HE, [f"gen-heldout-mac-{x}"]) for x in ("xgemma", "xministral", "xphi")},
    "own-pilot-x14b": ("configs/pilot_local.toml", ["gen-pilot-mac-x14b"]),
    "own-mbpp100-x7b": (FIRST, ["gen-mbpp100-mac-x7b"]), "own-mbpp100-opus": (FIRST, ["gen-mbpp100-claude"]),
    "own-mbpp276-x7b": (REST, UNUSED("x7b", "", "-s12")), "own-mbpp276-x14b": (REST, UNUSED("x14b", "")), "own-mbpp276-xds": (REST, UNUSED("xds", "")),
}


def as_answer(response: str, prompt: str, entry_point: str) -> str:
    """The program in a reference reply as an answer that defines the problem's function."""
    from evalplus.sanitize import sanitize  # the same extraction as for every candidate; it only parses
    code, call = sanitize(response, "reference"), f"\n\n\ndef {entry_point}(*args):\n    return reference(*args)"
    if "def reference(" not in code:  # a few replies use the problem's own name
        code, call = sanitize(response, entry_point), ""
    return "```python\n" + "\n".join(x for x in (problem_imports(prompt), code.rstrip()) if x) + call + "\n```"


def convert(records: list[dict], problems: dict, run_id: str) -> list[dict]:
    out = []
    for r in records:
        if r["strategy"] == REFERENCE:
            p = problems[r["problem_id"]]
            out.append({**r, "run_id": run_id, "strategy": "generate", "candidate_id": f"own-s{r['seed']}", "response": as_answer(r["response"], p["prompt"], p["entry_point"])})
    if len({(r["problem_id"], r["candidate_id"]) for r in out}) != len(out):
        raise ValueError(f"{run_id}: two references for one problem and seed")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m verifier.corpus.own_programs")
    ap.add_argument("--results", default="results")
    ap.add_argument("--only", nargs="*", help="names of new runs; default: all whose references exist")
    a = ap.parse_args(argv)
    from verifier.config import load_config
    from verifier.corpus.labelling import load_problems
    root = Path(a.results)
    for name, (config, gens) in RUNS.items():
        if a.only and name not in a.only or not all((root / g / "log.jsonl").exists() for g in gens):
            continue
        os.environ["VERIFIER_CONFIG"] = config
        cfg = load_config()["corpus"]
        problems = load_problems(cfg.get("exclude", []), cfg.get("dataset", "humaneval"))
        rows = convert([json.loads(line) for g in gens for line in (root / g / "log.jsonl").open() if line.strip()], problems, name)
        out = root / name
        out.mkdir(parents=True, exist_ok=True)
        (out / "log.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        (out / "verifier_config.txt").write_text(config + "\n")
        print(f"{name}: {len(rows)} programs, {len({r['problem_id'] for r in rows})} problems")


if __name__ == "__main__":
    main()
