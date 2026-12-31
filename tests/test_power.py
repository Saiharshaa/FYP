import httpx
import pytest

from verifier.harness import power
from verifier.harness.client import OpenAICompatibleClient


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setitem(power._checked, "at", float("-inf"))
    monkeypatch.setenv("VERIFIER_PAUSE_BELOW", "25")


def run(states):
    """goes through the battery states one after the other; returns (waited, number of naps, what was said)"""
    left, naps, said = list(states), [], []
    waited = power.wait_for_power(read=lambda: left.pop(0), sleep=naps.append, say=lambda t, **_: said.append(t))
    assert not left  # it stopped exactly at the last state
    return waited, len(naps), said


def test_goes_on_at_once_with_enough_power():
    assert run([(False, 26)]) == (False, 0, [])
    power._checked["at"] = float("-inf")
    assert run([(True, 16)]) == (False, 0, [])  # charging from a low level is fine


def test_waits_for_a_charger_and_goes_on_when_it_is_in():
    waited, naps, said = run([(False, 25), (False, 24), (True, 24)])
    assert waited and naps == 2 and said == ["battery at 25%: waiting for a charger", "battery at 24%: going on"]


def test_a_charger_that_is_too_weak_has_to_fill_the_battery_first():
    waited, naps, said = run([(True, 15), (True, 20), (False, 41), (True, 39), (True, 40)])
    assert waited and naps == 4 and said[0].endswith("waiting for more charge")


def test_plugged_in_very_late_waits_until_the_battery_is_off_the_floor():
    assert run([(False, 5), (True, 5), (True, 15), (True, 16)])[1] == 3


def test_no_battery_or_not_asked_for(monkeypatch):
    assert run([None]) == (False, 0, [])
    monkeypatch.delenv("VERIFIER_PAUSE_BELOW")
    assert power.wait_for_power(read=lambda: pytest.fail("looked at the battery")) is False


def test_looks_only_once_in_a_while():
    run([(False, 90)])
    assert power.wait_for_power(read=lambda: pytest.fail("looked again")) is False


def test_the_client_waits_before_it_asks(monkeypatch):
    order = []
    monkeypatch.setenv("VERIFIER_BASE_URL", "http://x/v1")
    monkeypatch.setenv("VERIFIER_MODEL", "m")
    monkeypatch.setattr("verifier.harness.client.wait_for_power", lambda: order.append("power"))
    answer = {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
    c = OpenAICompatibleClient(transport=httpx.MockTransport(lambda r: order.append("request") or httpx.Response(200, json=answer)))
    assert c.generate("p", 0.7, 0, 5).text == "ok" and order == ["power", "request"]
