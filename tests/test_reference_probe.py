import json

from verifier.analysis import reference_probe as rp


def test_report_groups_by_label_and_ignores_unusable_references(tmp_path, monkeypatch):
    lab = tmp_path / "reports" / "subtle-review"; lab.mkdir(parents=True)
    (lab / "labels.json").write_text(json.dumps({"labels": {"Mbpp/1#0": {"label": "contested"}}, "haiku_labels": {}}))
    rows = [("Mbpp/1 plus#0", "claude-a", False, "3"), ("Mbpp/1 plus#0", "claude-b", False, "3"), ("Mbpp/1 plus#0", "claude-c", True, None),
            ("Mbpp/1 plus#0", "claude-d", False, None), ("Mbpp/2 base#1", "claude-a", True, None), ("Mbpp/2 base#1", "claude-b", False, "raised KeyError")]
    d = tmp_path / "d"; d.mkdir()
    (d / rp.REFS).write_text("\n".join(json.dumps({"case": c, "model": m, "seed": 0, "match": ok, **({} if ok else {"output": o})}) for c, m, ok, o in rows))
    monkeypatch.chdir(tmp_path)
    r = rp.report(str(d), "out")["by_label"]["frontier"]
    assert r["contested"]["mean_share_matching"] == 1 / 3 and r["contested"]["cases_majority_agree_on_another_answer"] == 1
    assert r["original test (not reviewed)"]["mean_share_matching"] == 1


def test_full_report_separates_slow_and_contested(tmp_path):
    rows = [
        {"problem": "P/1", "candidates": [["c", "0", "plus", 3], ["c", "1", "plus", 3]], "tests": 9, "tests_run": 9,
         "failing": ["plus#3", "plus#4"], "passes_with_more_time": {"plus#3": True, "plus#4": True}},
        {"problem": "P/2", "candidates": [["c", "0", "plus", 0]], "tests": 9, "tests_run": 7,
         "failing": ["plus#0", "plus#1", "plus#2"], "passes_with_more_time": {"plus#0": False}},
        {"problem": "P/3", "candidates": [["c", "0", "plus", 0]], "tests": 9, "tests_run": 9, "failing": ["plus#0"], "passes_with_more_time": {}},
    ]
    (tmp_path / rp.FULL).write_text("".join(json.dumps(r) + "\n" for r in rows))
    label = {"P/1 plus#3": "slow", "P/2 plus#0": "contested", "P/2 plus#1": "contested", "P/3 plus#0": "genuine"}
    r = rp.full_report(tmp_path, label)
    assert r["solutions_not_run_on_all_tests"] == 1
    assert r["slow"] == [{"problem": "P/1", "candidates": 2, "failing": 2, "rerun": 2, "pass_with_more_time": 2}]
    (c,) = r["contested"]
    assert c["not_contested"] == ["plus#2"] and c["known_genuine"] == [] and c["failing"] == 3
