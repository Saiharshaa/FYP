"""Re-run of the verdicts that the emoji fault spoiled (lab notebook, 2026-12-23). No model is called.

    python scripts/chains/emoji_fix.py prepare   # new run folders results/<gen run>-ef with only the affected replies
    python scripts/chains/emoji_fix.py apply     # after CI: put the new verdicts in, keep every original file

`apply` changes nothing except verdicts from an affected reply. The files as first run stay beside the new ones as
*.before-emoji-fix.jsonl, so it can be repeated and undone.
"""
import json
import shutil
import sys
from pathlib import Path

R = Path("results")
RUNS = {  # reference run: (strategies to execute, config, verification run)
    "gen-heldout-claude": ("diffref-v2", "heldout_local", "verify-heldout-claude"),
    "gen-heldout-claude-sonnet": ("diffref-v2", "heldout_local", "verify-heldout-claude-sonnet"),
    "gen-heldout-claude-haiku": ("diffref-v2", "heldout_local", "verify-heldout-claude-haiku"),
    "gen-heldout-haiku-gen-xopus": ("diffref-v2", "heldout_local", "verify-heldout-haiku-gen-xopus"),
    "gen-heldout-haiku-openclaw-skill": ("diffref-openclaw-skill", "heldout_local", "verify-heldout-claude-haiku"),
    "gen-heldout-mac-xds": ("diffref-v2 diffref-v2-long", "heldout_local", "verify-heldout-mac-xds"),
    "gen-mbpp100-mac-x7b-perf": ("diffref-perf", "mbpp_local", "verify-mbpp100-mac-x7b"),
    "gen-mbpp150-unseen-x7b": ("diffref-v2", "mbpp_unseen", "verify-mbpp150-unseen-x7b"),
    "gen-pilot-mac-x14b": ("selftest-v2", "pilot_local", "verify-pilot-mac-x14b"),
}
MARK = ".before-emoji-fix"


def rows(p):
    return [json.loads(line) for line in Path(p).open() if line.strip()]


def write(p, rs):
    Path(p).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs))


def affected(reply):
    return any(ord(c) > 0xFFFF for c in reply or "")


def prepare():
    for g, (strategies, config, _) in RUNS.items():
        d = R / f"{g}-ef"
        d.mkdir(exist_ok=True)
        keep = [{**r, "run_id": d.name} for r in rows(R / g / "log.jsonl") if affected(r["response"])]
        write(d / "log.jsonl", keep)
        shutil.copy(R / g / "verify_meta.json", d / "verify_meta.json")
        (d / "exec_args.txt").write_text(f"--strategies {strategies}\n")
        (d / "verifier_config.txt").write_text(f"configs/{config}.toml\n")
        print(f"{d.name}: {len(keep)} replies", sorted({(r['strategy'], r['problem_id'], r['seed']) for r in keep}))


def swap(path, new, key):
    """Replace the rows of `path` that have the same key as a new row. The first version of the file is kept."""
    old = path.with_name(path.stem + MARK + path.suffix)
    if not old.exists():
        shutil.copy(path, old)
    fresh, out, n = {key(r): r for r in new}, [], 0
    for r in rows(old):
        k = key(r)
        if k in fresh:
            n += 1
            r = {**fresh[k], "run_id": r["run_id"]} if "run_id" in r else fresh[k]
        out.append(r)
    assert n == len(fresh), f"{path}: {len(fresh)} new rows, {n} matched"
    write(path, out)
    return n


def apply():
    v_key = lambda r: (r["problem_id"], r["candidate_id"], r["strategy"], r["seed"])
    c_key = lambda r: (r["problem_id"], r["strategy"], r["seed"])
    by_run = {}
    for g, (_, _, v) in RUNS.items():
        d = R / f"{g}-ef"
        new, checks = rows(d / "exec_records.jsonl"), rows(d / "artefact_checks.jsonl")
        by_run.setdefault(v, []).extend(new)
        for f in sorted((R / g).glob("artefact_checks*.jsonl")):
            if MARK in f.name or ".agree" in f.name:
                continue
            here = {c_key(r) for r in rows(f)}
            mine = [r for r in checks if c_key(r) in here]
            if mine:
                print(f, swap(f, mine, c_key), "checks")
    for v, new in by_run.items():
        print(R / v / "log.jsonl", swap(R / v / "log.jsonl", new, v_key), "verdicts")


if __name__ == "__main__":
    {"prepare": prepare, "apply": apply}[sys.argv[1]]()
