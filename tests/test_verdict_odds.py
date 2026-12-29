"""Reading the verdict's probabilities from a reply, and saving them."""
import json
import math

import pytest

from verifier.harness.client import Generation
from verifier.harness.verdict_odds import ORDERS, OddsClient, chances, load, log_odds, measure, verdict_at
from verifier.strategies import STRATEGIES


def test_where_the_verdict_starts():
    assert verdict_at(["VER", "D", "ICT", ":", " IN", "CORRECT"]) == 4  # "ICT" is part of VERDICT, not of INCORRECT
    assert verdict_at([" V", "ERD", "ICT", ":", " CORRECT", "\n"]) == 4
    assert verdict_at(["CORRECT"]) == 0
    assert verdict_at(["The", " code", " is", " CORRECT"]) is None and verdict_at([]) is None


def test_probabilities_of_the_two_words():
    top = [[" CORRECT", math.log(0.6)], [" IN", math.log(0.25)], [" Incorrect", math.log(0.05)], ["\n", math.log(0.02)]]
    assert chances(top) == pytest.approx((0.6, 0.30))
    assert log_odds(top) == pytest.approx(math.log(2))
    # a word that is not listed gets the probability of the last one listed
    assert chances([[" CORRECT", math.log(0.9)], ["\n", math.log(0.01)]]) == pytest.approx((0.9, 0.01))


class FakeClient:
    model = "fake"

    def __init__(self):
        self.prompts = []

    def generate(self, prompt, temperature, seed, max_tokens):
        assert temperature == 0.0
        self.prompts.append(prompt)
        top = [{"token": " CORRECT", "logprob": -0.1}, {"token": " IN", "logprob": -2.4}]
        return Generation("VERDICT: CORRECT", 10, 5, 0.01, "fake"), [{"token": t, "top_logprobs": top} for t in ("VERDICT", ":", " CORRECT")]


def test_every_candidate_in_both_orders_and_saved_ones_are_skipped(tmp_path):
    rows = [{"problem_id": p, "candidate_id": c, "solution": f"def f(): return {c!r}", "correct": True} for c in ("a", "b") for p in ("P/2", "P/1")]
    problems = {p: {"prompt": f"task {p}"} for p in ("P/1", "P/2")}
    c = FakeClient()
    assert measure(c, rows, problems, tmp_path, "odds-x", limit=3) == 3
    path = tmp_path / "odds-x" / "odds.jsonl"
    path.write_text(path.read_text() + '{"problem_id": "P/1", "cand')  # the Mac went to sleep in the middle of a line
    assert measure(c, rows, problems, tmp_path, "odds-x") == 5 and measure(c, rows, problems, tmp_path, "odds-x") == 0
    saved = load(tmp_path, "odds-x")
    assert set(saved) == {(r["problem_id"], r["candidate_id"], s) for r in rows for s in ORDERS}
    assert all(r["at"] == 2 and r["top"][1] == [" IN", -2.4] for r in saved.values())
    want = [STRATEGIES[s].build_prompt(problems[r["problem_id"]], r["solution"]) for r in sorted(rows, key=lambda r: r["problem_id"]) for s in ORDERS]
    assert c.prompts == want  # the prompts of the reading strategies, one problem after the other


def test_the_request_asks_for_probabilities(monkeypatch):
    import httpx
    monkeypatch.setenv("VERIFIER_BASE_URL", "http://x/v1"); monkeypatch.setenv("VERIFIER_MODEL", "m")
    sent = {}

    def answer(request):
        sent.update(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "VERDICT: CORRECT"}, "finish_reason": "stop", "logprobs": {"content": [{"token": "V", "top_logprobs": []}]}}],
                                         "usage": {"prompt_tokens": 3, "completion_tokens": 1}})
    g, content = OddsClient(transport=httpx.MockTransport(answer)).generate("hello", 0.0, 0, 8)
    assert g.text == "VERDICT: CORRECT" and content == [{"token": "V", "top_logprobs": []}]
    assert sent["logprobs"] is True and sent["top_logprobs"] == 20 and sent["cache_prompt"] is True and sent["temperature"] == 0.0
    assert sent["messages"] == [{"role": "user", "content": "hello"}]
