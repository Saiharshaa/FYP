from types import SimpleNamespace

import pytest

anthropic = pytest.importorskip("anthropic")

from verifier.harness.client import AnthropicClient  # noqa: E402


class _FakeMessages:
    def __init__(self, stop_reason="end_turn"):
        self.kwargs = None
        self.stop_reason = stop_reason

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(
            content=[SimpleNamespace(type="thinking", thinking=""),
                     SimpleNamespace(type="text", text="VERDICT: CORRECT")],
            usage=SimpleNamespace(input_tokens=120, output_tokens=345),
            model="claude-opus-5-5", stop_reason=self.stop_reason)


def _client(monkeypatch, stop_reason="end_turn"):
    fake = _FakeMessages(stop_reason)
    monkeypatch.setattr(anthropic, "Anthropic",
                        lambda **kw: SimpleNamespace(messages=fake, close=lambda: None))
    monkeypatch.setenv("VERIFIER_MODEL", "claude-opus-5-5")
    monkeypatch.setenv("VERIFIER_EFFORT", "low")
    return AnthropicClient(), fake


def test_request_has_no_sampling_params_and_adds_thinking_headroom(monkeypatch):
    c, fake = _client(monkeypatch)
    g = c.generate("judge this", temperature=0.7, seed=2, max_tokens=16)
    assert "temperature" not in fake.kwargs and "seed" not in fake.kwargs
    assert fake.kwargs["max_tokens"] == 16 + AnthropicClient.THINKING_HEADROOM
    assert fake.kwargs["output_config"] == {"effort": "low"}
    assert g.text == "VERDICT: CORRECT" and g.finish_reason == "stop"
    assert (g.input_tokens, g.output_tokens) == (120, 345)


def test_refusal_gives_no_text(monkeypatch):
    c, _ = _client(monkeypatch, stop_reason="refusal")
    g = c.generate("x", 0.7, 0, 16)
    assert g.text == "" and g.finish_reason == "refusal"


def test_truncation_maps_to_length(monkeypatch):
    c, _ = _client(monkeypatch, stop_reason="max_tokens")
    assert c.generate("x", 0.7, 0, 16).finish_reason == "length"
