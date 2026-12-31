"""When was each registered prediction public, by GitHub's clock, and when did the run start that decides it?

Commit dates come from the author's computer and could be set by hand. GitHub keeps its own time for every push and every run. This script saves both lists
in docs/registration/ (GitHub may delete old records) and writes docs/REGISTRATION_TIMES.md.

    python scripts/registration_times.py --fetch     # ask GitHub again (needs `gh`), then write the table
    python scripts/registration_times.py             # write the table from the saved lists

Anyone can repeat it: `gh api repos/Saiharshaa/FYP/activity` and `gh run list -R Saiharshaa/FYP`.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from datetime import datetime
from pathlib import Path

REPO = "Saiharshaa/FYP"
ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "docs/registration"
# predictions, the commits that fixed them, the GitHub run that produced the deciding data, a remark
REGISTER = [
    ("H1, H2, H3", ["b45a55b"], "exec/gen-heldout-mac-x7b", ""),
    ("P1, P2", ["2dcd5da"], "exec/gen-pilot-mac-x7b-perf", ""),
    ("X1, X2", ["efd56cc"], "exec/gen-heldout-mac-xds", ""),
    ("F1, F2, F3", ["459a1da"], "exec-claude/gen-heldout-claude", "Claude was asked from 04:36:48 UTC on, 5 seconds after the push."),
    ("S1, S2, S3", ["4809cb6"], "exec-claude/gen-heldout-claude-haiku", "Claude was asked from 07:26:32 UTC on, 27 seconds after the push."),
    ("R1", ["4809cb6"], "exec-claude/gen-mbpp100-claude", ""),
    ("R2", ["4809cb6"], "exec-claude/gen-lcb50-claude", ""),
    ("O1, O2", ["4dc5744"], "exec-ocskill/gen-heldout-haiku-openclaw-skill", ""),
    ("G1, G2, G3", ["4dc5744"], "data-haiku/heldout-haiku-gen", "The run that labels Claude Haiku's code."),
    ("L1, L2, L3, L4", ["be48b38"], "data-loop/loop-r1-heldout", "The run that labels the first repairs."),
    ("A1", ["a684ba4"], "exec-agree/gen-heldout-mac-x7b", ""),
    ("B1, B2, B3, B4", ["a684ba4"], "data/mbpp150-unseen-q15b", "The run that labels the candidates. No verdict can be scored before it."),
    ("B1g, B2g, B4g", ["ec84916", "f3f3c43"], "exec/gen-mbpp126-rest-x7b", "Planned on 150 problems, extended by 126 before any verdict was read. For the 150 the 7B's references ran at 22:47 UTC on 22 December, after both commits."),
    ("C1, C2", ["1d94a32"], "exec/gen-mbpp126-rest-x7b", "The references for the first 150 of the 276 problems had already run (22:47 UTC on 22 December, 25 minutes before the push). Their verdicts had not been read, as the register says."),
    ("M1, M2", ["e46dc18"], "exec/gen-mbpp150-unseen-x14b", ""),
    ("X3, X4", ["85a253c"], "exec/gen-mbpp150-unseen-xds", ""),
    ("M3, M4", ["85a253c"], "exec/gen-heldout-mac-x14b", ""),
    ("E1", ["ad1db58"], "exec/gen-mbpp150-unseen-xds", ""),
    ("E2", ["ad1db58"], "exec/gen-heldout-mac-x14b", ""),
    ("K1", ["3d1e878"], "exec/gen-mbpp150-unseen-xds", ""),
    ("K2", ["3d1e878"], "exec/gen-heldout-mac-x14b", ""),
    ("N1", ["ee41d0f"], "exec/gen-mbpp150-unseen-xds", ""),
    ("O3, O4", ["5572821"], "exec-ocskill/gen-heldout-mac-x7b-openclaw-skill", "O4 also needs the 7B's verdicts without the skill, which take no sandbox. They were asked from 22:31 UTC on 30 December on."),
    ("L5, L6, L7", ["10d2818"], "data-pipe/pipe-again1-he", "The run that labels the first repairs."),
    ("X5, X6", ["3495c2e"], None, "Decided by verdicts by reading, which need no sandbox. Only the laptop's log has their times."),
    ("X7", ["3495c2e"], "exec/gen-heldout-mac-x14b", ""),
    ("W1", ["2b81ac8"], "exec-writers/gen-writers-he-7B", ""),
    ("O9, O10", ["514d834", "b740be0"], "data-team/team-xds-he-r0", "The run that labels the first answers of the first writer. The second commit amends the first step, before a writer had answered."),
    ("O8", ["ca43313"], "exec-ocskill/gen-heldout-mac-x7b-openclaw-steps", "The other side, the 7B's verdicts without the skill, is the one of O4. Four of its 1,230 turns were made before the push, as the registration says."),
    ("N2, N3", ["ee41d0f"], None, "Open."),
    ("O5, O6", ["aea7750"], "exec-ocskill/gen-heldout-mac-x7b-openclaw-skill2", "The other side of O6, the 7B's verdicts without the skill, is the one of O4."),
    ("O7", ["ca43313"], "exec-ocskill/gen-heldout-mac-x7b-openclaw-skill2", "The run of the second version. The other side, the third version, is the run of O8."),
    ("O11, O12", ["5535472"], "exec-ocskill/gen-heldout-mac-x7b-openclaw-agent-renamed", "The other side of O12, the 7B's verdicts without the skill, is the one of O4, and that of O11 is the skill's third version (O7, O8)."),
    ("W2", ["2b81ac8"], None, "Open."),
    ("V1, V2, V3, V4, V5, V6, E3, E4, E5", ["c365497"], None, "Open."),
]


def fetch() -> None:
    call = lambda *a: subprocess.run(["gh", *a], check=True, capture_output=True, text=True).stdout
    text, at, rows = call("api", "-X", "GET", f"repos/{REPO}/activity", "--paginate", "-f", "per_page=100"), 0, []
    while at < len(text.rstrip()):
        part, at = json.JSONDecoder().raw_decode(text, at)
        rows += part
        while at < len(text) and text[at].isspace():
            at += 1
    FOLDER.mkdir(parents=True, exist_ok=True)
    save("pushes", ["time", "kind", "branch", "commit"], sorted([r["timestamp"], r["activity_type"], r["ref"].removeprefix("refs/heads/"), r["after"]] for r in rows))
    runs = json.loads(call("run", "list", "-R", REPO, "-L", "2000", "--json", "databaseId,createdAt,headBranch,workflowName,conclusion,headSha"))
    save("runs", ["time", "workflow", "branch", "result", "run", "commit"], sorted([r["createdAt"], r["workflowName"], r["headBranch"], r["conclusion"], str(r["databaseId"]), r["headSha"]] for r in runs))


def save(name: str, head: list[str], rows: list[list[str]]) -> None:
    with (FOLDER / f"{name}.csv").open("w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([head, *rows])


def load(name: str) -> list[dict]:
    return list(csv.DictReader((FOLDER / f"{name}.csv").open()))


def git(*a: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)


def when(text: str) -> datetime:
    return datetime.fromisoformat(text.strip().replace("Z", "+00:00"))


def first_push(commit: str, pushes: list[dict]) -> dict:
    """The first push after which GitHub had this commit."""
    later = {git("rev-parse", commit).stdout.strip(), *git("rev-list", "--all", "--ancestry-path", f"^{commit}").stdout.split()}
    found = next((p for p in pushes if p["commit"] in later), None)
    if not found:
        raise ValueError(f"{commit} was never pushed")
    return found


def table() -> list[dict]:
    pushes, runs, seen, out = load("pushes"), load("runs"), {}, []
    for ids, commits, branch, remark in REGISTER:
        for c in commits:
            seen.setdefault(c, first_push(c, pushes))
        last = commits[-1]
        run = next((r for r in runs if r["branch"] == branch and r["result"] == "success"), None) if branch else None
        if branch and not run:
            raise ValueError(f"no run on {branch}")
        out.append({"predictions": ids, "commits": commits, "committed": when(git("show", "-s", "--format=%cI", last).stdout), "pushed": when(seen[last]["time"]), "run": run and run["run"], "started": run and when(run["time"]), "remark": remark})
    return out


def gap(a: datetime, b: datetime) -> str:
    s = int((b - a).total_seconds())
    return f"{s} s" if s < 120 else f"{s // 60} min" if s < 7200 else f"{s // 3600} h" if s < 172800 else f"{s // 86400} days"


def markdown(rows: list[dict]) -> str:
    show = lambda t: t.astimezone(when("2026-01-01T00:00:00Z").tzinfo).strftime("%d %b %H:%M:%S")
    late = max((r["pushed"] - r["committed"]).total_seconds() for r in rows)
    L = ["# When each prediction was public, and when its deciding run started", "",
         "All times are UTC, in 2026, and come from GitHub's own clock: the push that first brought the commit to the public repository, and the start of the sandbox run whose output decides the prediction. "
         f"The commit dates of the author's computer agree with the push times to within {late:.0f} seconds. Made by `scripts/registration_times.py` from the lists in `docs/registration/`.", "",
         "| predictions | commit | public since | deciding run started | time between | remark |", "|---|---|---|---|---|---|"]
    for r in rows:
        run = f"[{show(r['started'])}](https://github.com/{REPO}/actions/runs/{r['run']})" if r["run"] else "-"
        L.append(f"| {r['predictions']} | {', '.join(r['commits'])} | {show(r['pushed'])} | {run} | {gap(r['pushed'], r['started']) if r['run'] else '-'} | {r['remark']} |")
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fetch", action="store_true")
    if ap.parse_args(argv).fetch:
        fetch()
    rows = table()
    early = [r["predictions"] for r in rows if r["started"] and r["started"] <= r["pushed"]]
    if early:
        raise SystemExit(f"run before registration: {early}")
    (ROOT / "docs/REGISTRATION_TIMES.md").write_text(markdown(rows))
    print(markdown(rows))


if __name__ == "__main__":
    main()
