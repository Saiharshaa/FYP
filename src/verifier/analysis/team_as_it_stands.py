"""O9 and O10 with the amended first step: a program has to pass the printed examples as it stands (notebook, 2026-12-31, 04:07, before a writer had answered).

The check of the examples (harness 2) runs the problem's import lines before the program. The hidden tests and the comparison with a reference do not. So a
program that forgot an import passed the examples and failed everything else, whoever checked it. Here the same examples are run on the same answers once more
with the first version of the check, which adds nothing. The amended step decides O9 and O10. The result as first registered (verifier.analysis.team) stays
beside it.

    scripts/chains/team_as_it_stands_chain.sh he                  # runs the examples again on GitHub, no model calls
    python -m verifier.analysis.team_as_it_stands he --out reports/team
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis import team
from verifier.harness.team import MODELS, ROUNDS, SETS, jsonl, run_name, write_run
from verifier.harness.team import judged as with_imports

AGAIN = "gen-examples-asis-{}"


def prepare(root: Path, key: str) -> list[str]:
    """One folder for the sandbox per round of a writer that has been labelled: the same examples, with the first version of the check."""
    made = []
    for w in MODELS:
        for r in range(ROUNDS):
            run = run_name(w, key, r)
            source = root / f"gen-examples-{run}"
            if (source / "log.jsonl").exists():  # not there if nobody was asked in this round, or not yet
                write_run(root, AGAIN.format(run), jsonl(source / "log.jsonl"), json.loads((source / "verify_meta.json").read_text()), "--strategies selftest", (source / "verifier_config.txt").read_text())
                made.append(run)
    return made


def judged(root: Path, writer: str, key: str, r: int) -> dict[tuple[str, int], dict]:
    """As harness.team.judged, but a program passes the examples only if it also does so without the problem's import lines."""
    answers, run = with_imports(root, writer, key, r), run_name(writer, key, r)
    if not answers:
        return answers
    shown = {x["problem_id"] for x in jsonl(root / f"gen-examples-{SETS[key]['corpus']}" / "log.jsonl")}
    stands = {(x["problem_id"], x["candidate_id"]): x["verdict"] is True for x in jsonl(root / AGAIN.format(run) / "exec_records.jsonl")}
    if stands.keys() != {(p, f"s{s}") for p, s in answers if p in shown}:
        raise ValueError(f"{run}: the examples were not run again on these answers")
    return {(p, s): {**c, "examples": c["examples"] and (p not in shown or stands[p, f"s{s}"])} for (p, s), c in answers.items()}


def history(root: Path, writer: str, key: str, rounds: int = ROUNDS) -> dict[tuple[str, int], list[dict]]:
    """(problem, start) -> the outcomes of its answers, each with the references that belong to the start."""
    seeds, out = SETS[key]["seeds"], {}
    for r in range(rounds):
        for (p, s), c in judged(root, writer, key, r).items():
            if len(out.setdefault((p, s), [])) != r:
                raise ValueError(f"{run_name(writer, key, r)}: {p} has an answer in this round but not in the one before")
            out[p, s].append({**c, "same": c["same"][seeds[s]], "other": c["other"][seeds[s]]})
    return out


def missing_imports(root: Path, key: str) -> dict:
    """Answers that pass the examples only with the problem's import lines. Such an answer cannot be right: it fails the hidden tests too."""
    out = {}
    for w in MODELS:
        rounds = []
        for r in range(ROUNDS):
            if (root / run_name(w, key, r) / "corpus.jsonl").exists():
                a, b = with_imports(root, w, key, r), judged(root, w, key, r)
                gap = [k for k in a if a[k]["examples"] and not b[k]["examples"]]
                if right := [k for k in gap if a[k]["ok"]]:
                    raise ValueError(f"right, but it does not run as it stands: {right[0]}")
                rounds.append({"answers": len(gap), "problems": len({p for p, _ in gap})})
        out[team.NAMES[w]] = rounds
    return out


def build(key: str, results: str = "results") -> dict:
    root = Path(results)
    d, before = team.build(key, results, judged=judged, history=history), team.build(key, results)
    return {**d, "answers that need the problem's imports, by round": missing_imports(root, key), "as first registered": before}


def markdown(d: dict, key: str) -> str:
    pts = lambda s: f"{100 * s['value']:+.1f} [{100 * s['ci'][0]:.1f}, {100 * s['ci'][1]:.1f}]"
    o9, o10 = (lambda x: x["first answers"]["contrasts"]["stopped"]["same minus other"]), (lambda x: x["both writers"]["differences"]["other model checks minus examples"]["wrong but accepted"])
    old, gap = d["as first registered"], d["answers that need the problem's imports, by round"]
    L = ["", "## As first registered", "", "Step 1 gave every program the problem's import lines. Answers that pass the examples only with them, by round: " + "; ".join(f"{m} {', '.join(str(x['answers']) for x in v)}" for m, v in gap.items()) + ".", "",
         "| points | amended before the run | as first registered |", "|---|---|---|"]
    L += [f"| {name} | {pts(f(d))}{', ' + d[k] if k in d else ''} | {pts(f(old))}{', ' + old[k] if k in old else ''} |" for name, k, f in (("stopped, same minus other model (O9)", "O9", o9), ("wrong but accepted, other model as well minus examples alone (O10)", "O10", o10))]
    return team.markdown(d, key).replace("wrong programs that pass the printed examples", "wrong programs that pass the printed examples as they stand", 1) + "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m verifier.analysis.team_as_it_stands")
    ap.add_argument("what", help="prepare, or a problem set to score (pilot, he)"); ap.add_argument("key", nargs="?")
    ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/team")
    a = ap.parse_args(argv)
    if a.what == "prepare":
        print("\n".join(prepare(Path(a.results), a.key)))
        return
    d, out = build(a.what, a.results), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.what}_as_it_stands.json").write_text(json.dumps(d, indent=1))
    (out / f"{a.what}_as_it_stands.md").write_text(text := markdown(d, a.what))
    print(text)


if __name__ == "__main__":
    main()
