"""Keeps a long run on a laptop from emptying its battery.

Off unless VERIFIER_PAUSE_BELOW is set (a percentage). Then every request first looks at the battery:
  * without a charger, the run waits at or below that percentage and goes on as soon as a charger is in;
  * with a charger that is too weak to keep up, it waits 10 points lower, until the battery is 15 points above the limit.
Nothing about a request changes: the wait comes before it, and its time is not part of the saved latency.
"""

from __future__ import annotations

import os
import re
import subprocess
import time


def battery() -> tuple[bool, int] | None:
    """(charger in, percent), or None if this machine has no battery or no `pmset` (macOS only)"""
    try:
        text = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"(\d+)%", text)
    return ("AC Power" in text, int(m.group(1))) if m else None


_checked = {"at": float("-inf")}


def wait_for_power(read=battery, nap: float = 30.0, every: float = 30.0, sleep=time.sleep, say=print) -> bool:
    """Returns when there is enough power; True if it had to wait. Looks at the battery at most once in `every` seconds."""
    limit = os.environ.get("VERIFIER_PAUSE_BELOW")
    if not limit or time.monotonic() - _checked["at"] < every:
        return False
    low, waits_for = int(limit), None
    while True:
        now = read()
        if now is None:
            break
        charger, percent = now
        if waits_for is None:
            if percent > (low - 10 if charger else low):
                break
            waits_for = "more charge" if charger else "a charger"
            say(f"battery at {percent}%: waiting for {waits_for}", flush=True)
        elif charger and percent >= (low + 15 if waits_for == "more charge" else low - 9):
            say(f"battery at {percent}%: going on", flush=True)
            break
        sleep(nap)
    _checked["at"] = time.monotonic()
    return waits_for is not None
