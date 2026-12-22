import json

from verifier.analysis import reference_probe as rp


def test_report_groups_by_label_and_ignores_unusable_references(tmp_path, monkeypatch):
    lab = tmp_path / "reports" / "subtle-review"; lab.mkdir(parents=True)
    (lab / "labels.json").write_text(json.dumps({"labels": {"Mbpp/1#0": {"label": "contested"}}, "haiku_labels": {}}))
    rows = [("Mbpp/1 plus#0", "claude-a", False, "3"), ("Mbpp/1 plus#0", "claude-b", False, "3"), ("Mbpp/1 plus#0", "claude-c", True, None),
            ("Mbpp/1 plus#0", "claude-d", False, None), ("Mbpp/2 base#1", "claude-a", True, None), ("Mbpp/2 base#1", "claude-b", False, "raised KeyError")]
    d = tmp_path / "d"; d.mkdir()
    (d / "probe.jsonl").write_text("\n".join(json.dumps({"case": c, "model": m, "seed": 0, "match": ok, **({} if ok else {"output": o})}) for c, m, ok, o in rows))
    monkeypatch.chdir(tmp_path)
    r = rp.report(str(d), "out")["by_label"]["frontier"]
    assert r["contested"]["mean_share_matching"] == 1 / 3 and r["contested"]["cases_majority_agree_on_another_answer"] == 1
    assert r["original test (not reviewed)"]["mean_share_matching"] == 1
