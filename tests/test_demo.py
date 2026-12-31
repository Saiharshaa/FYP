"""The demo must show the numbers of the committed reports, and its page must be built from its template and data."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_results_tab_matches_the_reports():
    html = (ROOT / "web/template.html").read_text(encoding="utf-8")
    shown = {name: (float(a), float(b)) for name, a, b in re.findall(r"\['([^']+)', ([\d.]+), ([\d.]+)\]", html)}
    mcc = lambda path: json.loads((ROOT / "reports" / path).read_text(encoding="utf-8"))["mcc"]
    want = {"Qwen 7B, HumanEval+": mcc("heldout-mac-x7b/compare_H1H2.json"), "DeepSeek, HumanEval+": mcc("heldout-mac-xds/compare_X1X2.json"),
            "Claude Haiku, HumanEval+": mcc("heldout-claude-haiku/compare_F1.json"), "Claude Sonnet, HumanEval+": mcc("heldout-claude-sonnet/compare_F1.json"),
            "Claude Opus, HumanEval+": mcc("heldout-claude/compare_F1.json"), "Qwen 14B, HumanEval+": mcc("heldout-mac-x14b/compare_M3M4.json")}
    want = {k: (round(v["b"], 2), round(v["a"], 2)) for k, v in want.items()}
    seed0 = json.loads((ROOT / "reports/mbpp276-unseen/three_seeds.json").read_text(encoding="utf-8"))["each_seed"]["0"]["mcc"]
    want["Qwen 7B, MBPP+"] = (round(seed0["reading"], 2), round(seed0["reference"], 2))
    m = json.loads((ROOT / "reports/mbpp276-unseen-x14b/mbpp_confirm.json").read_text(encoding="utf-8"))["registered"]["difference"]["mcc"]
    want["Qwen 14B, MBPP+"] = (round(m["reading"], 2), round(m["reference"], 2))
    pairs = json.loads((ROOT / "reports/open-models/open_models.json").read_text(encoding="utf-8"))["pairs"]
    for name, pair in (("DeepSeek, MBPP+", "DeepSeek, MBPP+ unused, INCORRECT first"), ("DeepSeek, MBPP+, CORRECT first", "DeepSeek, MBPP+ unused, CORRECT first"),
                       ("Qwen 7B, MBPP+, CORRECT first", "7B, MBPP+ unused, CORRECT first"), ("Qwen 14B, MBPP+, CORRECT first", "14B, MBPP+ unused, CORRECT first"),
                       ("Qwen 14B, HumanEval+, CORRECT first", "14B, HumanEval+ held-out, CORRECT first")):
        m = pairs[pair]["mcc"]
        want[name] = (round(m["reading"], 2), round(m["reference"], 2))
    alone = json.loads((ROOT / "reports/statement-examples/statement_examples.json").read_text(encoding="utf-8"))["examples alone"]
    checked = json.loads((ROOT / "reports/checked-reference/checked_reference.json").read_text(encoding="utf-8"))["as stated"]
    for name, b in (("HumanEval+", "HumanEval+ held-out"), ("MBPP+", "MBPP+ unused")):
        want[f"No model, {name}"] = (round(alone[b]["mcc"], 2), round(checked[f"7B, {b}"]["checked"]["mcc"], 2))
    assert shown == want
    far = json.loads((ROOT / "reports/heldout-mac-x7b/compare_H1H2.json").read_text(encoding="utf-8"))["far"]
    assert f"{100 * far['b']:.0f}% → {100 * far['a']:.0f}%" in html


def builder():
    spec = importlib.util.spec_from_file_location("build_data", ROOT / "web/build_data.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_page_is_built_from_the_template_and_the_data():
    build = builder()
    load = lambda path: json.loads((ROOT / path).read_text(encoding="utf-8"))
    cases = load("web/data.json")
    assert (ROOT / "web/index.html").read_text(encoding="utf-8") == build.page((ROOT / "web/template.html").read_text(encoding="utf-8"), cases, load("web/team.json"), load("reports/team/he_as_it_stands.json"))
    assert [f"{c['problem_id'].split('/')[1]} {c['candidate_id']}" for c in cases] == build.ORDER


def test_only_the_wrong_label_has_a_note():
    cases = json.loads((ROOT / "web/data.json").read_text(encoding="utf-8"))
    assert [i for i, c in enumerate(cases, 1) if "label_note" in c] == [5]
    c = cases[4]; assert c["correct"] and "8:" in c["prompt"] and "isinstance" not in c["candidate"]  # labelled correct, a number as key in the example, no check of the type


def test_every_case_shows_what_the_printed_examples_say():
    cases = json.loads((ROOT / "web/data.json").read_text(encoding="utf-8"))
    assert all(list(c["verdicts"]) == ["examples", "direct", "direct-swapped", "selftest-v2", "diffref-v2"] and isinstance(c["verdicts"]["examples"], bool) for c in cases)
    assert [i for i, c in enumerate(cases, 1) if not c["verdicts"]["examples"]] == [1, 5]  # case 5 is the wrong label: the program crashes on an example


def test_the_text_on_the_examples_matches_the_reports():
    html = (ROOT / "web/template.html").read_text(encoding="utf-8")
    p = lambda x: f"{100 * x:.0f}%"
    r = json.loads((ROOT / "reports/checked-reference/older_problems.json").read_text(encoding="utf-8"))["as stated"]["7B, all 539 problems"]["rates"]
    assert f"from {p(r['examples']['far'])} to {p(r['checked']['far'])}. The price: {p(r['checked']['frr'])} instead of {p(r['examples']['frr'])}" in html
    c = json.loads((ROOT / "reports/checked-reference/checked_reference.json").read_text(encoding="utf-8"))["as stated"]
    h = json.loads((ROOT / "reports/reader-checks/reader_checks.json").read_text(encoding="utf-8"))["errors of Claude Haiku's code"]
    x, o = h["the examples"], h["Claude Opus, reading"]
    assert f"of Claude Haiku's {x['wrong']} on HumanEval+ the examples caught {p(1 - x['share'])}, and Claude Opus caught {p(1 - o['share'])} by reading. They come from {x['problems']} problems" in html
    assert x["share"] == pytest.approx(c["7B, Haiku's code, held-out"]["examples"]["far"])
    b = c["7B, HumanEval+ held-out"]
    assert f'id="kpi-examples">{b["examples"]["mcc"]:.2f}<' in html and f"as good as the 7B's reference ({b['reference']['mcc']:.2f})" in html


def test_who_checks_whose_code_matches_the_report():
    html = (ROOT / "web/template.html").read_text(encoding="utf-8")
    d = json.loads((ROOT / "reports/shared-mistakes/he.json").read_text(encoding="utf-8"))
    pct = lambda x: round(100 * x)
    assert json.loads(re.search(r"const STOPPED = (\[\[.*?\]\]);", html)[1]) == [[pct(v) for v in row] for row in d["shares"]["stopped"]]
    assert re.findall(r"\['By [a-z ]*model', (\d+),", html) == [str(pct(d["contrasts"]["stopped"][k]["value"])) for k in ("same model", "other model")]
    a, b = (100 * d["contrasts"]["right but rejected"][k]["value"] for k in ("other model", "same model"))
    assert f"rejects more right solutions, {a:.1f}% instead of {b:.1f}%" in html
    assert [m.split()[-1] for m in re.findall(r"'([^']*)'", re.search(r"const MODELS = \[(.*?)\];", html)[1])] == d["models"]



def test_the_example_of_a_repeated_mistake_is_true():
    f = lambda a, b: (a % 10) * (b % 10)
    assert [f(148, 412), f(19, 28), f(2020, 1851), f(14, -15)] == [16, 72, 0, 20]  # the printed examples pass
    assert -15 % 10 == 5 and -14 % 10 == 6 and f(3, -14) != 3 * 4
    assert "return (a % 10) * (b % 10)" in (ROOT / "web/index.html").read_text(encoding="utf-8")


def test_the_two_agents_tab_shows_the_reports_numbers():
    """The bars are the shares of runs that end with a wrong program, and each run on the page follows the rule: examples and the other model's check."""
    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    ways = json.loads((ROOT / "reports/team/he_as_it_stands.json").read_text(encoding="utf-8"))["both writers"]["ways"]
    bars = [round(100 * ways[w]["wrong but accepted"]["value"]) for w in ("writer alone", "examples", "same model checks", "other model checks")]
    shown = re.search(r"const TEAM = (\[\[.*?\]\]);", html)
    assert shown and [b[1] for b in json.loads(shown[1])] == bars
    note = builder().team_note(json.loads((ROOT / "reports/team/he_as_it_stands.json").read_text(encoding="utf-8")))
    right = [round(100 * ways[w]["right and accepted"]["value"]) for w in ("other model checks", "examples")]
    assert note in html and "__TEAM" not in html
    assert f"other model {right[0]}% of the runs end with a right program, with the examples only {right[1]}%" in note  # the price is on the page too
    runs = json.loads((ROOT / "web/team.json").read_text(encoding="utf-8"))
    assert {r["writer"] for r in runs} == {"x7b", "xds"} and all(r["checker"] != r["writer"] and 1 <= len(r["steps"]) <= 3 for r in runs)
    for r in runs:
        passed = [s["examples"] and s["checker"] is not False for s in r["steps"]]
        assert not any(passed[:-1]) and passed[-1] == (r["end"] != "none") and (r["end"] == "none" or r["steps"][-1]["right"] == (r["end"] == "right"))
        assert len(r["steps"]) == 3 or passed[-1]
