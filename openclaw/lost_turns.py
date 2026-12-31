"""Turns that the Mac's sleep broke off. After a wake-up OpenClaw finds that the turn's deadline has passed and returns an error without a reply. That says
nothing about the set-up under test, so such a turn is asked again.

The rule never looks at a reply: a turn is lost if it ended in an OpenClaw error and the Mac slept between its start and its end, by the Mac's own power
log. Errors without a sleep stay in the log and count as unusable. What is taken out is kept in lost_turns.jsonl.

    .venv/bin/python openclaw/lost_turns.py RUN               take them out of results/RUN, so that the runner asks them again; prints how many
    .venv/bin/python openclaw/lost_turns.py RUN --into NEW    leave results/RUN as it is and copy all other turns to results/NEW
"""
import argparse
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path

TIME = "%Y-%m-%d %H:%M:%S %z"
LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d [+-]\d{4}) (\S+)\s+(.*)")


def wake_ups(power_log: str) -> tuple[datetime, list[datetime]]:
    """The first time in the log of `pmset -g log`, and every time the Mac woke up from sleep, the short dark wake-ups included."""
    rows = [m.groups() for m in map(LINE.match, power_log.splitlines()) if m]
    if not rows:
        raise ValueError("the power log is empty")
    return datetime.strptime(rows[0][0], TIME), [datetime.strptime(t, TIME) for t, what, text in rows if what in ("Wake", "DarkWake") and text.startswith(f"{what} from")]


def slept(end: str, seconds: float, log: tuple[datetime, list[datetime]]) -> bool:
    """Whether the Mac slept during a turn. `seconds` is counted by a clock that stands still during sleep, so a turn that is longer than the time since the
    last wake-up began before that sleep."""
    first, wakes = log
    t = datetime.fromisoformat(end.replace("Z", "+00:00"))
    if t < first:
        raise ValueError(f"the power log starts at {first}, after the turn that ended at {end}")
    before = [w for w in wakes if w <= t]
    return bool(before) and (t - max(before)).total_seconds() < seconds


def sort_out(rows: list[dict], log: tuple[datetime, list[datetime]]) -> tuple[list[dict], list[dict]]:
    """(rows that stay, turns lost to sleep). The sandbox's records of an earlier error keep its name, but they are not turns: their text is another."""
    lost = [r for r in rows if r["finish_reason"] == "openclaw-error" and r["response"].startswith("OPENCLAW ERROR") and slept(r["timestamp"], r["latency_s"], log)]
    out = {id(r) for r in lost}
    return [r for r in rows if id(r) not in out], lost


def read(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def write(path: Path, rows: list[dict]) -> None:
    new = path.with_suffix(".new")
    new.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    new.replace(path)


def take_out(run: Path, log: tuple[datetime, list[datetime]], into: Path | None = None) -> int:
    stay, lost = sort_out(read(run / "log.jsonl"), log)
    gone = {(r["problem_id"], r["candidate_id"], r["seed"]) for r in lost}
    turns = [t for t in read(run / "turns.jsonl") if t["finish"] != "openclaw-error" or (t["problem_id"], t["candidate_id"], t["seed"]) not in gone]
    if into:
        into.mkdir(parents=True)  # an error if it is there already
        stay = [{**r, "run_id": into.name} for r in stay]
        (into / "verify_meta.json").write_text(json.dumps({**json.loads((run / "verify_meta.json").read_text()), "run_id": into.name, "copied_from": run.name}, indent=2))
    if lost:
        write((into or run) / "lost_turns.jsonl", read((into or run) / "lost_turns.jsonl") + lost)
    if lost or into:
        write((into or run) / "turns.jsonl", turns)
        write((into or run) / "log.jsonl", stay)
    return len(lost)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--into")
    ap.add_argument("--results", type=Path, default=Path("results"))
    a = ap.parse_args()
    log = wake_ups(subprocess.run(["pmset", "-g", "log"], capture_output=True, text=True, check=True).stdout)
    print(take_out(a.results / a.run, log, a.results / a.into if a.into else None))


if __name__ == "__main__":
    main()
