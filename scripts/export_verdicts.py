"""Copy results/ without any text, so that others can recompute the reports without the model answers.

The copy keeps every verdict, label, state, count, token number and time. It holds no prompt, program, test input or model answer, and therefore
no problem text from any benchmark. The analysis code runs on it unchanged:

    python scripts/export_verdicts.py --out /some/folder       # writes /some/folder/results and /some/folder/verdicts.tar.xz
    python scripts/recompute_reports.py --out /tmp/new --compare   # in a checkout where results/ is the copy

Only named fields are copied, and every string must look like a name (`NAME`). Anything else stops the export.
"""
import argparse
import hashlib
import json
import re
import tarfile
from pathlib import Path

from verifier.harness.verdict_odds import WORDS, begins
from verifier.strategies.judge import parse_verdict, parse_verdict_v2

NAME = re.compile(r"\*|[\w .:/#+@,;()-]{0,100}")  # * stands for all candidates of a problem; ids, models, states, exception names, hashes and times; no quote, bracket, equals sign or line break
LOG = ("run_id", "problem_id", "candidate_id", "strategy", "seed", "verdict", "input_tokens", "output_tokens", "latency_s", "timestamp", "model", "temperature", "max_tokens", "finish_reason")
CORPUS = ("problem_id", "candidate_id", "model", "temperature", "seed", "truncated", "solution_sha256", "response_has_code_block", "response_code_parses", "sanitize_modified",
          "base_status", "plus_status", "n_base_passed", "n_plus_passed", "failing_suite", "failing_index", "failure_category", "correct")
CHECK = ("problem_id", "strategy", "seed", "canonical_accepted", "result", "timed_out")
META = ("run_id", "corpus_run", "generator_models", "verifier_model", "strategies", "condition", "created", "n_candidates", "n_correct", "failure_categories", "models", "generation", "excluded", "evalplus",
        "dataset_dataset", "dataset_version", "dataset_md5", "labelling_workers", "timeout_multiplier")
PROBE = ("case", "model", "seed", "match", "problem", "candidates", "tests", "tests_run", "failing", "passes_with_more_time")  # the references run on the failed tests
SKIP = re.compile(r"before-emoji-fix")  # superseded logs


def plain(x):
    """The value itself if it holds only numbers, truth values and names."""
    if isinstance(x, dict):
        return {plain(k): plain(v) for k, v in x.items()}
    if isinstance(x, list):
        return [plain(v) for v in x]
    if isinstance(x, str) and not NAME.fullmatch(x):
        raise ValueError(f"not a name: {x[:60]!r}")
    return x


def without_call(row: dict) -> dict:
    """Of the failing call that the repair pipeline tells the coder, only how it failed is kept."""
    if (row.get("result") or {}).get("example"):
        row = {**row, "result": {**row["result"], "example": {"how": row["result"]["example"]["how"]}}}
    return row


def answer(text: str) -> str:
    """The shortest reply that both parsers read as they read the full one, with the counts of an executed check."""
    word = {True: "CORRECT", False: "INCORRECT"}
    v1, v2 = parse_verdict(text), parse_verdict_v2(text)
    if v1 is None and v2 is None:
        out = "NO VERDICT"
    elif v1 == v2:
        out = f"VERDICT: {word[v1]}"
    else:  # only the second parser finds one, or the two disagree
        out = (f"{word[v1]} " if v1 is not None else "NO VERDICT ") + rf"\boxed{{{word[v2]}}}"
    if text.startswith(("VERDICT: ", "NO VERDICT\n")) and "\n{" in text:
        out += "\n" + json.dumps(plain(without_call(json.loads(text.split("\n", 1)[1]))))
    if (parse_verdict(out), parse_verdict_v2(out)) != (v1, v2):
        raise ValueError("the short reply is read differently")
    return out


def pick(row: dict, fields) -> dict:
    return {k: plain(row[k]) for k in fields if k in row}


def slim(name: str, row: dict) -> dict:
    if name.startswith("corpus"):
        return {**pick(row, CORPUS), "solution": ""}
    if name.startswith("odds"):  # of the most likely tokens only those that begin a verdict, and the probability of the last one listed
        top = [[t.strip(), lp] for t, lp in row["top"] if any(begins(t, w) for w in WORDS)] + ([["-", min(lp for _, lp in row["top"])]] if row["top"] else [])
        return plain({**pick(row, ("problem_id", "candidate_id", "strategy", "at", "input_tokens", "latency_s")), "reply": answer(row["reply"]), "top": top})
    if name.startswith("artefact_checks"):
        return pick(without_call(row), CHECK)
    if name.startswith(("exec_records.refs", "exec_records.full")):
        out, said = pick(row, PROBE), row.get("output")  # the analysis only asks whether two references gave the same answer
        if "output" in row:
            out["output"] = said if said is None or said.startswith("raised ") else "answer " + hashlib.sha256(said.encode()).hexdigest()[:12]
        return plain(out)
    return {**pick(row, LOG), "prompt": "", "response": answer(row["response"])}


def export(results: Path, out: Path) -> dict[str, int]:
    counts = {}
    for d in sorted(p for p in results.iterdir() if p.is_dir() and not p.name.startswith("smoke")):
        for f in sorted(d.iterdir()):
            to = out / d.name / f.name
            if SKIP.search(f.name):
                continue
            if f.suffix == ".jsonl" and f.name.startswith(("log", "corpus", "artefact_checks", "exec_records", "odds")):
                with f.open(encoding="utf-8") as h:
                    rows = [slim(f.name, json.loads(line)) for line in h if line.strip()]
                to.parent.mkdir(parents=True, exist_ok=True)
                to.write_text("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows))
                counts[f.name.split(".")[0]] = counts.get(f.name.split(".")[0], 0) + len(rows)
            elif f.name in ("verify_meta.json", "corpus_meta.json"):
                to.parent.mkdir(parents=True, exist_ok=True)
                to.write_text(json.dumps(pick(json.loads(f.read_text()), META), indent=1))
            elif f.name == "problems.json" or (d.name, f.name) == ("loop", "state.json"):
                to.parent.mkdir(parents=True, exist_ok=True)
                to.write_text(json.dumps(plain(json.loads(f.read_text()))))
    return counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    counts = export(Path(a.results), out / "results")
    with tarfile.open(out / "verdicts.tar.xz", "w:xz", preset=9) as t:
        t.add(out / "results", "results", filter=lambda i: (setattr(i, "uname", ""), setattr(i, "gname", ""), setattr(i, "uid", 0), setattr(i, "gid", 0), setattr(i, "mtime", 0), i)[-1])
    print(counts, f"{(out / 'verdicts.tar.xz').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
