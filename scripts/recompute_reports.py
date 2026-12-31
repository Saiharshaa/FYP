"""Write every report again from the logged verdicts. No model is called and no model-written code is run.

    python scripts/recompute_reports.py --out /some/folder --compare   # write elsewhere, then list every difference from reports/
    python scripts/recompute_reports.py                                # overwrite reports/

Needs the result logs (not in the public repository). Files made by people or raters (labels, rater answers, case studies) are inputs, not outputs.
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

Q = {  # report folder: (verification run, reference runs, corpus)
    "pilot-mac-q15b": ("verify-pilot-mac-q15b", None, None),
    "pilot-mac-x7b": ("verify-pilot-mac-x7b", ["gen-pilot-mac-x7b"], "pilot-mac-q15b"),
    "pilot-mac-x14b": ("verify-pilot-mac-x14b", ["gen-pilot-mac-x14b"], "pilot-mac-q15b"),
    "heldout-mac-x7b": ("verify-heldout-mac-x7b", ["gen-heldout-mac-x7b", "gen-heldout-mac-x7b-perf"], "heldout-mac-q15b"),
    "heldout-mac-xds": ("verify-heldout-mac-xds", ["gen-heldout-mac-xds"], "heldout-mac-q15b"),
    "heldout-mac-x14b": ("verify-heldout-mac-x14b", ["gen-heldout-mac-x14b"], "heldout-mac-q15b"),
    "mbpp100-mac-x7b": ("verify-mbpp100-mac-x7b", ["gen-mbpp100-mac-x7b", "gen-mbpp100-mac-x7b-perf"], "mbpp100-mac-q15b"),
    "lcb50-mac-x7b": ("verify-lcb50-mac-x7b", ["gen-lcb50-mac-x7b"], "lcb50-mac-q15b"),
    "heldout-claude": ("verify-heldout-claude", ["gen-heldout-claude"], "heldout-mac-q15b"),
    "heldout-claude-sonnet": ("verify-heldout-claude-sonnet", ["gen-heldout-claude-sonnet"], "heldout-mac-q15b"),
    "heldout-claude-haiku": ("verify-heldout-claude-haiku", ["gen-heldout-claude-haiku"], "heldout-mac-q15b"),
    "mbpp100-claude": ("verify-mbpp100-claude", ["gen-mbpp100-claude"], "mbpp100-mac-q15b"),
    "lcb50-claude": ("verify-lcb50-claude", ["gen-lcb50-claude"], "lcb50-mac-q15b"),
}
ONLY_REPORT = {
    "mbpp150-unseen/x7b": "verify-mbpp150-unseen-x7b", "mbpp150-unseen/x14b": "verify-mbpp150-unseen-x14b",
    "mbpp126-rest/x7b": "verify-mbpp126-rest-x7b", "mbpp126-rest/x14b": "verify-mbpp126-rest-x14b",
    "mbpp150-unseen/xds": "verify-mbpp150-unseen-xds", "mbpp126-rest/xds": "verify-mbpp126-rest-xds",
    **{f"haiku-generator/verify-{c}-haiku-gen-{v}": f"verify-{c}-haiku-gen-{v}" for c in ("heldout", "lcb50") for v in ("x7b", "xopus")},
}
SEEDS3 = ["--seeds", "0", "1", "2"]
READ, REF = ["--b", "direct-swapped"], ["--a", "diffref-v2"]


def tasks(o):
    """[(analysis module, arguments)] in two waves: the second reads files that the first one writes."""
    T = []
    add = lambda mod, *args: T.append((mod, [str(a) for a in args]))
    for d, (v, gens, corpus) in Q.items():
        add("report", "--run-id", v, "--out", f"{o}/{d}")
        add("selection", "--run-id", v, "--out", f"{o}/{d}")
        if d in ("pilot-mac-q15b", "pilot-mac-x7b"):
            add("selection", "--run-id", v, "--parser", "v2", "--out", f"{o}/{d}")
        if d in ("pilot-mac-x7b", "pilot-mac-x14b", "heldout-mac-x7b", "mbpp100-mac-x7b"):
            add("hybrid", "--run-id", v, "--out", f"{o}/{d}")
        if gens and "xds" not in d and d != "lcb50-mac-x7b":
            checks = ["--checks", "artefact_checks.v2.jsonl"] if d == "pilot-mac-x7b" else []  # the pilot's first file holds version 1
            add("oracle_errors", "--verify", v, "--gen", gens[0], "--corpus", corpus, *checks, "--out", f"{o}/{d}/oracle_errors")
        if d in ("heldout-mac-x7b", "mbpp100-mac-x7b") or "claude" in d:
            add("cost", "--verify", v, "--gen", *gens, "--out", f"{o}/{d}/cost")
        if "claude" in d:
            base = {"heldout": "verify-heldout-mac-x7b", "mbpp100": "verify-mbpp100-mac-x7b", "lcb50": "verify-lcb50-mac-x7b"}[d.split("-")[0]]
            add("compare", "--run-id", v, *REF, *READ, "--seed", 0, "--out", f"{o}/{d}/compare_F1.json")
            add("compare", "--run-id", v, *REF, *READ, *SEEDS3, "--out", f"{o}/{d}/compare_F1_3seeds.json")
            add("compare", "--run-id", v, *REF, "--b", "diffref-v2", "--run-id-b", base, *SEEDS3, "--out", f"{o}/{d}/compare_F2.json")
            add("compare", "--run-id", v, "--a", "direct-swapped", *READ, "--run-id-b", base, *(["--seeds", 0] if d.startswith("lcb") else SEEDS3),
                "--out", f"{o}/{d}/compare_swapped_claude_vs_7b.json")
    for d, v in ONLY_REPORT.items():
        add("report", "--run-id", v, "--out", f"{o}/{d}")
    for d, name in (("heldout-mac-x7b", "H1H2"), ("mbpp100-mac-x7b", "diffref_vs_swapped"), ("pilot-mac-x14b", "diffref_vs_swapped"),
                    ("lcb50-mac-x7b", "diffref_vs_swapped"), ("heldout-mac-xds", "X1X2"), ("heldout-mac-x14b", "M3M4")):
        add("compare", "--run-id", Q[d][0], *REF, *READ, "--seed", 0, "--out", f"{o}/{d}/compare_{name}.json")
    for b, name in (("direct", "direct"), ("direct-swapped", "swapped")):
        add("compare", "--run-id", "verify-heldout-mac-xds", "--a", "diffref-v2-long", "--b", b, "--seed", 0, "--out", f"{o}/heldout-mac-xds/compare_long_vs_{name}.json")
    for a in ("nemoir", "openclaw"):
        add("compare", "--run-id", "verify-pilot-mac-x7b", "--a", f"diffref-{a}", "--b", "diffref-v2", *SEEDS3, "--out", f"{o}/pilot-mac-x7b/compare_{a}_vs_harness.json")
    add("compare", "--run-id", "verify-heldout-claude-haiku", "--a", "diffref-openclaw-skill", "--b", "diffref-v2", *SEEDS3, "--out", f"{o}/heldout-claude-haiku/compare_O2_openclaw_skill.json")
    for name, runs in (("G1", ["verify-heldout-haiku-gen-x7b", "verify-lcb50-haiku-gen-x7b"]), ("G2", ["verify-heldout-haiku-gen-xopus", "verify-lcb50-haiku-gen-xopus"]),
                       ("G3_x7b_on_q15b", ["verify-heldout-mac-x7b", "verify-lcb50-mac-x7b"]), ("opus_on_q15b", ["verify-heldout-claude", "verify-lcb50-claude"])):
        add("compare", "--run-id", *runs, *REF, *READ, "--seed", 0, "--out", f"{o}/haiku-generator/compare_{name}.json")
    q7 = ["verify-pilot-mac-x7b", "verify-heldout-mac-x7b", "verify-mbpp100-mac-x7b"]
    add("compare", "--run-id", *q7, "--a", "diffref-perf", "--b", "diffref-v2", *SEEDS3, "--category", "timeout", "--out", f"{o}/diffref-perf/P1_timeout_far.json")
    add("compare", "--run-id", *q7, "--a", "diffref-perf", "--b", "diffref-v2", *SEEDS3, "--out", f"{o}/diffref-perf/P2_all.json")
    add("compare", "--run-id", *q7, *REF, *READ, *SEEDS3, "--out", f"{o}/diffref-perf/diffref_vs_swapped_3seeds.json")
    add("by_category", "--runs", "verify-pilot-mac-x7b", "verify-heldout-mac-x7b", "--out", f"{o}/humaneval163-x7b")
    add("agreement", "--pairs", "gen-heldout-mac-x7b:verify-heldout-mac-x7b", "gen-mbpp100-mac-x7b:verify-mbpp100-mac-x7b", "--out", f"{o}/agreement")
    add("strength", "--runs", "verify-heldout-mac-x7b", "verify-heldout-mac-xds", "verify-heldout-claude-haiku", "verify-heldout-claude-sonnet", "verify-heldout-claude",
        "--out", f"{o}/verifier_strength")
    add("plan_checks", "--out", f"{o}/plan-checks")
    add("accept_breakdown", "--out", f"{o}/review-tables")
    add("label_sensitivity", "--out", f"{o}/subtle-review")
    add("subtle_review", "--out", f"{o}/subtle-review")
    add("reference_probe", "report", "--out", f"{o}/reference-probe")
    add("auto_labels", "report", "--out", f"{o}/reference-probe")
    add("second_rater", "agree", "--key", "reports/label-agreement/cases.json", "--rater", "opus56=reports/label-agreement/rater_a.json",
        "sonnet56=reports/label-agreement/rater_b.json", "--out", f"{o}/label-agreement")
    unseen = {n: [f"verify-mbpp150-unseen-{n}", f"verify-mbpp126-rest-{n}"] for n in ("x7b", "x14b", "xds")}
    labels = ["reports/mbpp150-unseen/labels.json", "reports/mbpp126-rest/labels.json"]
    add("subtle_confirm", "--run7", unseen["x7b"][0], "--run14", unseen["x14b"][0], "--out", f"{o}/mbpp150-unseen")
    add("screened_confirm", "--run7", *unseen["x7b"], "--run14", *unseen["x14b"], "--labels", *labels, "--out", f"{o}/mbpp276-unseen")
    add("mbpp_confirm", "--runs", *unseen["x7b"], "--labels", *labels, "--earlier", "verify-mbpp100-mac-x7b", "--out", f"{o}/mbpp276-unseen")
    add("mbpp_confirm", "--runs", *unseen["x14b"], "--labels", *labels, "--out", f"{o}/mbpp276-unseen-x14b")
    add("mbpp_confirm", "--runs", *unseen["xds"], "--labels", *labels, "--out", f"{o}/mbpp276-unseen-xds")
    add("unseen_robustness", "--out", f"{o}/mbpp276-unseen")
    add("mbpp_seeds", "--out", f"{o}/mbpp276-unseen")
    add("error_model", "--out", f"{o}/error-model")
    add("strict_compare", "--out", f"{o}/error-model")
    add("recall_scan", "--out", f"{o}/error-model")
    add("official_check", "--out", f"{o}/error-model")
    add("open_models", "--out", f"{o}/open-models")
    add("share_rule", "--out", f"{o}/error-model")
    add("solved_split", "--out", f"{o}/error-model")
    add("threshold_free", "--out", f"{o}/late-checks")
    add("best_cutoff", "--out", f"{o}/best-cutoff")
    add("error_costs", "--out", f"{o}/error-costs")
    add("recall_similarity", "--out", f"{o}/recall-similarity")
    add("statement_examples", "score", "--out", f"{o}/statement-examples")
    add("how_many_examples", "--out", f"{o}/statement-examples")
    add("checked_reference", "score", "--out", f"{o}/checked-reference")
    add("checked_reference", "older", "--out", f"{o}/checked-reference")
    add("checked_reference", "seeds", "--out", f"{o}/checked-reference")
    add("model_vote", "--out", f"{o}/model-vote")
    add("recite_split", "--out", f"{o}/recite")
    add("reasoning_order", "--out", f"{o}/reasoning-order")
    add("seed_draws", "--out", f"{o}/best-cutoff")
    add("silent_verdicts", "--out", f"{o}/silent-verdicts")
    add("own_program", "--out", f"{o}/own-program")
    add("fallback", "--out", f"{o}/fallback")
    add("openclaw_skill", "--out", f"{o}/openclaw-skill")
    add("reference_style", "--out", f"{o}/openclaw-skill")
    add("openclaw_strategies", "--out", f"{o}/openclaw-strategies")
    add("reader_checks", "--out", f"{o}/reader-checks")
    add("shared_mistakes", "score", "he", "--out", f"{o}/shared-mistakes")
    if Path("reports/more-makers/more_makers.json").exists():  # Gemma, Ministral and Phi-4 (V1 to V6), once they have been scored
        add("more_makers", "--out", f"{o}/more-makers")
    if (Path("results/gen-examples-refs-team-he") / "exec_records.jsonl").exists():
        add("openclaw_checked", "score", "--out", f"{o}/openclaw-skill")
    for key, last in (("pilot", "team-xds-pilot-r2"), ("he", "team-xds-he-r2")):  # the two agents, once their last round is there
        if (Path("results") / last / "corpus.jsonl").exists():
            add("team", key, "--out", f"{o}/team")
            if key == "he":
                add("team_as_it_stands", key, "--out", f"{o}/team")
                add("team_example", key, "--out", f"{o}/team")
                add("team_cost", key, "--out", f"{o}/team")
                add("team_robust", key, "--out", f"{o}/team")
                add("team_why", key, "--out", f"{o}/team")
    add("repair_pipeline", "--out", f"{o}/repair-pipeline")
    add("multiplicity", "--out", f"{o}/multiplicity")
    add("late_checks", "--out", f"{o}/late-checks")
    T.sort(key=lambda t: t[0] not in ("second_rater", "mbpp_seeds", "unseen_robustness"))  # the slowest first: 2-3 minutes each
    return T, [("review_tables", ["--reports", "reports", "--out", f"{o}/review-tables"])]


def run(task):
    mod, args = task
    t = time.time()
    p = subprocess.run([sys.executable, "-m", f"verifier.analysis.{mod}", *args], capture_output=True, text=True)
    return mod, args, p.returncode, time.time() - t, p.stderr.strip().splitlines()[-1:] or [""]


def and_or(o):
    """Opus: accept if both strategies accept, or if either does (three seeds; exploratory)."""
    from verifier.analysis.compare import load_items
    from verifier.analysis.metrics import confusion, rates
    a, b = (load_items("results", "verify-heldout-claude", s, [0, 1, 2]) for s in ("direct-swapped", "diffref-v2"))
    key = lambda i: (i.problem_id, i.candidate_id)
    y = {key(i): i for i in b}
    mix = lambda f: [type(i)(i.problem_id, i.candidate_id, i.correct, f(i.verdict is True, y[key(i)].verdict is True)) for i in a]
    out = {"note": "exploratory, post hoc; seeds 0-2 pooled, no CI"}
    for n, items in (("direct-swapped", a), ("diffref-v2", b), ("AND (both accept)", mix(lambda p, q: p and q)), ("OR (either accepts)", mix(lambda p, q: p or q))):
        r = rates(confusion(items)); out[n] = {m: round(r[m], 3) for m in ("mcc", "far", "frr")}
    Path(o, "heldout-claude").mkdir(parents=True, exist_ok=True)
    Path(o, "heldout-claude/hybrid_and_or.json").write_text(json.dumps(out))


def same(x, y):
    if isinstance(x, dict) and isinstance(y, dict):
        return x.keys() == y.keys() and all(same(x[k], y[k]) for k in x)
    if isinstance(x, list) and isinstance(y, list):
        return len(x) == len(y) and all(map(same, x, y))
    if isinstance(x, float) and isinstance(y, float):
        return math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-12) or (math.isnan(x) and math.isnan(y))
    return x == y


def compare(o):
    new = {p.relative_to(o) for p in Path(o).rglob("*") if p.is_file()}
    diff = [str(p) for p in sorted(new) if not (Path("reports") / p).exists() or not (
        same(json.loads((Path(o) / p).read_text()), json.loads((Path("reports") / p).read_text())) if p.suffix == ".json"
        else (Path(o) / p).read_text() == (Path("reports") / p).read_text())]
    rest = sorted(str(p.relative_to("reports")) for p in Path("reports").rglob("*") if p.is_file() and p.relative_to("reports") not in new)
    print(f"{len(new)} files written, {len(new) - len(diff)} identical to reports/")
    print("different or new:", diff or "none")
    print("in reports/ but not written by this script:", rest)
    return diff


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports"); ap.add_argument("--jobs", type=int, default=6); ap.add_argument("--compare", action="store_true")
    ap.add_argument("--only", help="only commands whose arguments contain this text, e.g. a run name or a report folder")
    a = ap.parse_args()
    bad = 0
    for d in [*Q, *ONLY_REPORT, "review-tables", "subtle-review", "mbpp276-unseen", "mbpp276-unseen-x14b", "mbpp276-unseen-xds", "mbpp150-unseen", "label-agreement", "reference-probe", "error-model"]:
        Path(a.out, d).mkdir(parents=True, exist_ok=True)
    if Path(a.out).resolve() != Path("reports").resolve():
        shutil.copy("reports/subtle-review/labels.json", Path(a.out, "subtle-review"))
    for wave in tasks(a.out):
        wave = [t for t in wave if not a.only or a.only in " ".join([t[0], *t[1]])]
        with ThreadPoolExecutor(a.jobs) as ex:
            for mod, args, code, s, err in ex.map(run, wave):
                if code:
                    bad += 1
                    print("FAILED", mod, " ".join(args), err[0])
                elif s > 30:
                    print(f"{s:.0f} s", mod, args[-1])
    and_or(a.out)
    if a.compare:
        compare(a.out)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
