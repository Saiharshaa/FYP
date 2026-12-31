import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("slots", Path(__file__).resolve().parent.parent / "scripts/slots.py")
slots = importlib.util.module_from_spec(spec)
spec.loader.exec_module(slots)


def test_a_larger_width_must_be_clearly_faster():
    assert slots.best({4: 40.0, 6: 46.0, 8: 51.0}) == 8  # 6 beats 4 by 15%, 8 beats 6 by 11%
    assert slots.best({4: 40.0, 6: 46.0, 8: 48.0}) == 6
    assert slots.best({8: 43.0, 4: 40.0}) == 4
    assert slots.best({1: 60.0, 2: 90.0}) == 2
