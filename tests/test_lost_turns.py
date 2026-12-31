import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "openclaw"))
import lost_turns as lt  # noqa: E402

POWER = """PM ASL data store: /var/log/powermanagement
2026-12-30 18:00:00 -0500 Assertions          	PID 410(powerd) Created InternalPreventSleep "..."
2026-12-30 19:43:44 -0500 Sleep               	Entering Sleep state due to 'Clamshell Sleep':TCPKeepAlive=active Using Batt (Charge:38%) 14 secs
2026-12-30 19:59:54 -0500 DarkWake            	DarkWake from Deep Idle [CDNP] : due to rtc/SleepService Using BATT (Charge:38%) 2 secs
2026-12-30 19:59:56 -0500 Sleep               	Entering Sleep state due to 'Sleep Service Back to Sleep':TCPKeepAlive=active Using Batt (Charge:37%)
2026-12-30 21:23:11 -0500 Wake                	Wake from Deep Idle [CDNVA] : due to lid Using BATT (Charge:36%)
2026-12-30 21:23:12 -0500 Wake                	DarkWake to FullWake from Deep Idle [CDNVA] : due to lid Using BATT (Charge:36%)
"""
LOG = lt.wake_ups(POWER)


def row(problem, end, seconds, finish="openclaw-error", text="OPENCLAW ERROR: timeout", **more):
    return {"run_id": "r", "problem_id": problem, "candidate_id": "*", "seed": 0, "response": text, "finish_reason": finish, "timestamp": end, "latency_s": seconds, **more}


def test_only_real_wake_ups_count():
    assert [w.strftime("%H:%M:%S") for w in LOG[1]] == ["19:59:54", "21:23:11"]


@pytest.mark.parametrize("end, seconds, lost", [
    ("2026-12-31T00:59:55.302Z", 78.2, True),    # ended one second after a wake-up and took 78 seconds
    ("2026-12-31T02:24:16.000Z", 60.0, False),   # began after the last wake-up
    ("2026-12-31T02:24:00.000Z", 60.0, True),    # began before it
    ("2026-12-31T00:30:00.000Z", 400.0, False),  # before the first sleep
])
def test_a_turn_is_lost_if_the_mac_slept_during_it(end, seconds, lost):
    assert lt.slept(end, seconds, LOG) is lost


def test_a_power_log_that_starts_too_late_is_an_error():
    with pytest.raises(ValueError, match="starts at"):
        lt.slept("2026-12-29T00:00:00.000Z", 5, LOG)


def test_only_errors_with_a_sleep_are_taken_out(tmp_path):
    spanning = "2026-12-31T00:59:55.302Z", 78.2
    rows = [row("lost", *spanning), row("slow", "2026-12-31T00:20:00.000Z", 420.0), row("fine", *spanning, finish="openclaw-ok", text="```python"),
            row("sandbox", *spanning, text="NO VERDICT {}", candidate_id="T0.2-1")]
    run = tmp_path / "r"
    run.mkdir()
    lt.write(run / "log.jsonl", rows)
    lt.write(run / "turns.jsonl", [{"problem_id": r["problem_id"], "candidate_id": "*", "seed": 0, "finish": r["finish_reason"]} for r in rows[:3]])
    (run / "verify_meta.json").write_text(json.dumps({"run_id": "r"}))
    before = (run / "log.jsonl").read_text()
    assert lt.take_out(run, LOG, tmp_path / "again") == 1 and (run / "log.jsonl").read_text() == before  # the first run is left as it is
    assert {r["run_id"] for r in lt.read(tmp_path / "again/log.jsonl")} == {"again"}
    assert lt.take_out(run, LOG) == 1
    for folder in (run, tmp_path / "again"):
        assert [r["problem_id"] for r in lt.read(folder / "log.jsonl")] == ["slow", "fine", "sandbox"]
        assert [r["problem_id"] for r in lt.read(folder / "turns.jsonl")] == ["slow", "fine"]
        assert [r["problem_id"] for r in lt.read(folder / "lost_turns.jsonl")] == ["lost"]
    assert lt.take_out(run, LOG) == 0 and len(lt.read(run / "lost_turns.jsonl")) == 1  # nothing more to take out
