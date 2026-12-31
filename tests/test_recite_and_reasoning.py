import json

import pytest

from verifier.analysis import reasoning_order as ro
from verifier.analysis import recite_split as rs


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_recited_after_one_cut_is_enough(tmp_path):
    cut = lambda *right: [{"cut": c, "words_left": 20, "right_words": n, "reply": ""} for c, n in zip((0.25, 0.5, 0.75), right)]
    write(tmp_path / "recite.jsonl", [{"benchmark": "A", "problem_id": "P/0", "cuts": cut(0, 10, 3)}, {"benchmark": "A", "problem_id": "P/1", "cuts": cut(9, 9, 9)},
                                      {"benchmark": "A", "problem_id": "P/2", "cuts": []}, {"benchmark": "B", "problem_id": "P/3", "cuts": cut(12)}])
    assert rs.groups(tmp_path / "recite.jsonl") == {"A": {"P/0": True, "P/1": False}, "B": {"P/3": True}}


def test_share_difference():
    d = rs.share_difference([True] * 30 + [False] * 10, [True] * 10 + [False] * 30)
    assert d["diff"] == pytest.approx(0.5) and 0.25 < d["ci"][0] < 0.5 < d["ci"][1] < 0.75
    assert rs.share_difference([], [True])["recited"] is None


CODE = "def f(x):\n    return x"


def fake(tmp_path, thinks):
    """Six problems with one good (g) and one bad (b) candidate. thinks: candidate -> what reasoning answers."""
    R = tmp_path
    P = [f"HumanEval/{i}" for i in range(6)]
    write(R / ro.CORPUS / "corpus.jsonl", [{"problem_id": p, "candidate_id": c, "correct": c == "g", "solution": CODE, "failure_category": None} for p in P for c in "gb"])
    (R / ro.CORPUS / "corpus_meta.json").write_text("{}")
    said = {"diffref-v2": {"g": "VERDICT: CORRECT", "b": "VERDICT: INCORRECT"}, "direct-swapped": {"g": "VERDICT: CORRECT", "b": "VERDICT: CORRECT"}, "direct": {"g": "VERDICT: CORRECT", "b": "VERDICT: CORRECT"}}
    row = lambda run, s, p, c, text: {"run_id": run, "problem_id": p, "candidate_id": c, "strategy": s, "seed": 0, "prompt": "", "response": text, "verdict": None, "input_tokens": 1, "output_tokens": 100,
                                      "latency_s": 2.0, "timestamp": "", "model": "m", "temperature": 0.7, "max_tokens": 768, "finish_reason": "stop"}
    write(R / "verify-heldout-mac-x7b" / "log.jsonl", [row("verify-heldout-mac-x7b", s, p, c, t[c]) for s, t in said.items() for p in P for c in "gb"])
    write(R / ro.RUN / "log.jsonl", [row(ro.RUN, ro.STRATEGY, p, c, thinks[c]) for p in P for c in "gb"])
    for run in ("verify-heldout-mac-x7b", ro.RUN):
        (R / run / "verify_meta.json").write_text(json.dumps({"corpus_run": ro.CORPUS}))
    g = R / f"gen-examples-{ro.CORPUS}"
    write(g / "artefact_checks.jsonl", [{"problem_id": p, "result": {"outcomes": ["pass"]}} for p in P[:3]])  # three problems show an example
    write(g / "exec_records.jsonl", [{"problem_id": p, "candidate_id": c, "verdict": c == "g", "response": ""} for p in P[:3] for c in "gb"])
    return R


def test_reasoning_against_the_others(tmp_path):
    r = ro.analyse(str(fake(tmp_path, {"g": "It works. VERDICT: CORRECT", "b": "no idea"})))
    assert r["answers"] == 12 and r["without a verdict"] == 6 and r["output tokens"] == 100
    assert r["rates"]["reasoning, INCORRECT first"] == {"far": 0, "frr": 0, "mcc": 1}  # no verdict counts as a reject
    assert r["reference minus reasoning"]["diff"] == 0 and r["reasoning minus reading, INCORRECT first"]["diff"] == 1
    assert r["rates"]["examples"]["far"] == 0.5 and r["rates"]["examples, then reading, INCORRECT first"]["far"] == 0.5
    assert "**reference minus reasoning**" in ro.to_markdown(r)


@pytest.mark.parametrize("block, changed", [
    ('def f(x):\n    """now with a text"""\n    return x  # same program', False),  # only the docstring and a comment differ
    ("def f(x):\n    return x + 1", True),
    ("def g(x):\n    return x + 1", False),  # another function, not a version of this one
    ("f(3)  # returns 3", False),
    ("def f(x:\n    return", False),  # cannot be parsed
])
def test_changed_version(block, changed):
    assert ro.changed_version(f"Let me look.\n```python\n{block}\n```\nVERDICT: CORRECT", CODE) is changed
    assert ro.changed_version(block, CODE) is False  # only code blocks count


def test_answers_with_a_changed_version_by_what_reasoning_changed(tmp_path):
    fixed = "Here it is repaired:\n```python\ndef f(x):\n    return x + 1\n```\n"
    r = ro.analyse(str(fake(tmp_path, {"g": fixed + "VERDICT: INCORRECT", "b": "VERDICT: INCORRECT"})))["changed versions"]
    assert r["correct code, rejected only by reasoning"] == {"answers": 6, "problems": 6, "with a changed version": 6}
    assert r["incorrect code, rejected by reasoning"] == {"answers": 6, "problems": 6, "with a changed version": 0}
    assert r["incorrect code, accepted only by reasoning"]["answers"] == 0  # reading accepted it too
