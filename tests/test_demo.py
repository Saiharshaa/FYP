"""The demo must show the numbers of the committed reports, and its page must be built from its template and data."""
import importlib.util
import json
import re
from pathlib import Path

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
    assert shown == want
    far = json.loads((ROOT / "reports/heldout-mac-x7b/compare_H1H2.json").read_text(encoding="utf-8"))["far"]
    assert f"{100 * far['b']:.0f}% → {100 * far['a']:.0f}%" in html


def test_page_is_built_from_the_template_and_the_data():
    spec = importlib.util.spec_from_file_location("build_data", ROOT / "web/build_data.py")
    build = importlib.util.module_from_spec(spec); spec.loader.exec_module(build)
    cases = json.loads((ROOT / "web/data.json").read_text(encoding="utf-8"))
    assert (ROOT / "web/index.html").read_text(encoding="utf-8") == build.page((ROOT / "web/template.html").read_text(encoding="utf-8"), cases)
    assert [f"{c['problem_id'].split('/')[1]} {c['candidate_id']}" for c in cases] == build.ORDER


def test_only_the_wrong_label_has_a_note():
    cases = json.loads((ROOT / "web/data.json").read_text(encoding="utf-8"))
    assert [i for i, c in enumerate(cases, 1) if "label_note" in c] == [5]
    c = cases[4]; assert c["correct"] and "8:" in c["prompt"] and "isinstance" not in c["candidate"]  # labelled correct, a number as key in the example, no check of the type
