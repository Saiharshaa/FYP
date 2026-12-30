import json

import httpx
import pytest

from verifier.harness import recite as rc

TEXT = "def f(x):\n    " + " ".join(f"w{i}" for i in range(38))  # 40 words


def test_cut_keeps_the_text_and_needs_ten_words():
    start, rest = rc.cut(TEXT, 0.25)
    assert start == "def f(x):\n    " + " ".join(f"w{i}" for i in range(8)) and rest[0] == "w8" and len(rest) == 30
    assert rc.cut(TEXT, 0.75)[1][0] == "w28"
    assert rc.cut(" ".join("abcdefghijklm"), 0.5) is None  # six words left


@pytest.mark.parametrize("reply, finished, want", [
    (" w8 w9 w1", False, (2, True)), (" w8 w9 wrong", False, (2, False)), (" w8 w9 w1", True, (2, False)), ("x w8 w9", False, (0, False)),
    ("\n\n w8  w9\nw10 ", False, (3, True)), (" w8 W9 w10", False, (1, False)), ("", True, (0, True))])
def test_matched_words(reply, finished, want):
    assert rc.matched(reply, ["w8", "w9", "w10", "w11"], finished) == want


def test_matched_stops_at_the_end_of_the_statement():
    assert rc.matched(" a b and more", ["a", "b"], False) == (2, True)


class Parrot:
    """Knows one text by heart. A token is three characters."""

    def __init__(self, text, wrong_after=10**6):
        self.text, self.wrong_after, self.asked = text, wrong_after, []

    def __call__(self, start, tokens):
        self.asked.append(tokens)
        rest = self.text[len(start):][:self.wrong_after] + (" nonsense" * 50 if self.wrong_after < 10**6 else "")
        return rest[:3 * tokens], len(rest) <= 3 * tokens


def test_a_text_known_by_heart_is_recited_to_its_end():
    out = rc.recite(Parrot(TEXT), TEXT)
    assert [(r["cut"], r["right_words"], r["words_left"]) for r in out] == [(0.25, 30, 30), (0.5, 20, 20), (0.75, 10, 10)]


def test_a_wrong_word_ends_the_questions():
    p = Parrot(TEXT, wrong_after=15)
    out = rc.recite(p, TEXT)
    assert all(r["right_words"] < rc.NEED for r in out) and p.asked == [12, 12, 12]


def test_run_saves_and_skips(tmp_path):
    f, S = tmp_path / "r" / "recite.jsonl", {"B": {"P/1": TEXT, "P/2": TEXT}}
    assert rc.run(Parrot(TEXT), S, f, limit=1) == 1
    with f.open("a") as h:
        h.write('{"benchmark": "B", "prob')  # stopped while writing
    assert rc.run(Parrot(TEXT), S, f) == 1 and rc.run(Parrot(TEXT), S, f) == 0
    assert set(rc.load(f)) == {("B", "P/1"), ("B", "P/2")}


def test_request(monkeypatch):
    monkeypatch.setenv("VERIFIER_BASE_URL", "http://127.0.0.1:1/v1/")
    monkeypatch.setenv("VERIFIER_MODEL", "m")
    seen = []

    def server(req):
        seen.append((req.url.path, json.loads(req.content)))
        return httpx.Response(200, json={"choices": [{"text": " next", "finish_reason": "length"}]})
    assert rc.Completer(httpx.MockTransport(server))("abc", 12) == (" next", False)
    assert seen[0][0] == "/v1/completions" and seen[0][1]["temperature"] == 0 and seen[0][1]["prompt"] == "abc" and seen[0][1]["max_tokens"] == 12
