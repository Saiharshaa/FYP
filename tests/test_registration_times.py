"""The table that shows when each prediction was public (scripts/registration_times.py)."""
import importlib.util
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("registration_times", ROOT / "scripts/registration_times.py")
rt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rt)


def test_every_registered_prediction_is_listed_once():
    ids = [i.strip() for r in rt.REGISTER for i in r[0].split(",")]
    assert len(ids) == len(set(ids)) == 74


def test_times_between():
    t = datetime(2026, 12, 30, 12)
    assert [rt.gap(t, t + timedelta(seconds=s)) for s in (22, 180, 7100, 7200, 180_000)] == ["22 s", "3 min", "118 min", "2 h", "2 days"]


def test_each_deciding_run_started_after_the_push():
    if rt.git("cat-file", "-e", "b45a55b^{commit}").returncode:
        pytest.skip("this copy of the repository has no history")
    rows = rt.table()
    assert all(r["pushed"] < r["started"] for r in rows if r["started"]) and sum(bool(r["started"]) for r in rows) >= 27
    assert all(0 <= (r["pushed"] - r["committed"]).total_seconds() < 60 for r in rows)
    assert (ROOT / "docs/REGISTRATION_TIMES.md").read_text() == rt.markdown(rows)
