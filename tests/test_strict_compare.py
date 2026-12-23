import json

from verifier.analysis import strict_compare as sc


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_strict_rule_counts_caught_bugs_and_new_false_rejects(tmp_path):
    say = {True: "VERDICT: CORRECT", False: "VERDICT: INCORRECT"}
    # c0 correct, c1 a bug only the strict rule sees, c2 a bug both see, c3 correct but the strict rule rejects it
    label = {"c0": True, "c1": False, "c2": False, "c3": True}
    usual, strict = {"c0": True, "c1": True, "c2": False, "c3": True}, {"c0": True, "c1": False, "c2": False, "c3": False}
    row = lambda c, s, v: {"problem_id": "p", "candidate_id": c, "seed": 0, "strategy": s, "response": say[v]}
    _write(tmp_path / "corp/corpus.jsonl", [{"problem_id": "p", "candidate_id": c, "correct": v} for c, v in label.items()])
    _write(tmp_path / "ver/log.jsonl", [row(c, sc.READING, True) for c in label] + [row(c, sc.REFERENCE, v) for c, v in usual.items()])
    _write(tmp_path / "gen/exec_records.strict.jsonl", [row(c, sc.STRICT, v) for c, v in strict.items()])
    d = sc.analyse(tmp_path, {"x": ("ver", "gen", "corp")})["x"]
    assert d["bugs_caught"] == {"p": 1} and d["correct_now_rejected"] == {"p": 1}
    assert d["other_changes"] == {"bugs_now_accepted": {}, "correct_now_accepted": {}}
    assert d["rates"][sc.REFERENCE]["far"] == 0.5 and d["rates"][sc.STRICT]["far"] == 0 and d["rates"][sc.STRICT]["frr"] == 0.5
    assert d["strict_minus_reference"]["far"][0] == -0.5
