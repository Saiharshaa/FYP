"""The diffref-oracle skill in OpenClaw with the model that gains from a reference: the local 7B on the 123 held-out problems (O3 and O4).

O3: at least 80% of the turns load the skill and return a reference that can be used.
O4: with the skill (seeds 0-2) the agent has a higher MCC than the same agent asked for a verdict without it (seed 0).
Beside them: the skill against the harness's own reference, and reading in OpenClaw against reading in the harness.

A turn has loaded the skill if one of its tool calls was made without a failure. The only tools are `read` and `skills_read`, and the workspace holds only
the skill and a short AGENTS.md. The first tool call is started for the model (openclaw/tool_adapter.py), so O3 is mainly a test of the references.
A reference can be used if it gives a verdict on the benchmark's official solution.

O5 and O6 are the same two questions for the second version, in which the call that loads the skill is not sampled (openclaw/likeliest_call.py), with the new
seeds 3-5. There a turn has loaded the skill only if `skills_read` is among its calls and one call was made without a failure.
O3 and O5 set a limit for a share. If the share reaches it but its 95% interval includes less, the outcome is called "met on the estimate" and does not count
as confirmed, like P2 (decided on 2026-12-31, when O5 came out at 81.0%; it can only make an outcome weaker).

O7 and O8 are about the third version, in which one more sentence of the skill asks for plain steps (openclaw/run_steps.py), with the new seeds 6-8.
O7: a turn gives a right reference more often than a turn of the second version (every turn counts, an unusable reply is not right).
O8: as O4 and O6, a higher MCC than the 7B asked for a verdict in OpenClaw (seed 0).

O11 and O12 are about another package, an agent of its own (openclaw/run_agent.py), with the new seeds 9-11. Its instructions stand in AGENTS.md, so nothing
has to be loaded. A reference that has the function name of the task instead of `reference` is accepted (openclaw/accept_name.py).
O11: a turn gives a right reference more often than a turn of the third version (every turn counts). O12: as O4, O6 and O8.

    python -m verifier.analysis.openclaw_skill --out reports/openclaw-skill
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from verifier.analysis.compare import load_items, paired
from verifier.analysis.late_checks import slim
from verifier.analysis.reference_style import difference, right_share, rows

GEN, RUN, HARNESS = "gen-heldout-mac-x7b-openclaw-skill", "verify-heldout-mac-x7b-openclaw", "verify-heldout-mac-x7b"
SKILL, ASKED, S3 = "diffref-openclaw-skill", "direct-openclaw", [0, 1, 2]
GEN2, RUN2, NEW3 = "gen-heldout-mac-x7b-openclaw-skill2", "verify-heldout-mac-x7b-openclaw2", [3, 4, 5]
GEN3, RUN3, LAST3 = "gen-heldout-mac-x7b-openclaw-steps", "verify-heldout-mac-x7b-openclaw3", [6, 7, 8]
AGENT, GEN4, RUN4, OWN3 = "diffref-openclaw-agent", "gen-heldout-mac-x7b-openclaw-agent-renamed", "verify-heldout-mac-x7b-openclaw4", [9, 10, 11]
AS_WRITTEN = "gen-heldout-mac-x7b-openclaw-agent"  # the same replies before accept_name.py
LIMIT, MET = 0.8, "met on the estimate"  # O3, O5


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def states(results: str, gen: str = GEN, strict: bool = False) -> dict[tuple[str, int], tuple[bool, bool | None]]:
    """(problem, seed) -> whether the turn loaded the skill, and whether its reference was right (None: it could not be used). The registered rule of O3
    takes any tool call that did not fail; `strict` also asks for a call of `skills_read`."""
    d = Path(results) / gen
    loaded = {(t["problem_id"], t["seed"]): bool(t["tools"]) and t["tools"]["calls"] > t["tools"]["failures"] and (not strict or "skills_read" in t["tools"]["tools"]) for t in lines(d / "turns.jsonl")}
    state = {(c["problem_id"], c["seed"]): c["canonical_accepted"] for c in lines(d / "artefact_checks.jsonl")}
    return {k: (loaded.get(k, False), state.get(k)) for k in ((r["problem_id"], r["seed"]) for r in lines(d / "log.jsonl"))}


def turn_states(results: str, gen: str = GEN, strict: bool = False) -> list[tuple[str, bool]]:
    """For O3 and O5: the problem of each turn, and whether the skill was loaded and the reference could be used."""
    return [(p, loaded and right is not None) for (p, _), (loaded, right) in states(results, gen, strict).items()]


def turns(results: str, gen: str = GEN, strict: bool = False, seed: int | None = None) -> dict:
    """How many turns loaded the skill, how many references could be used, and how many turns did both (all seeds, or one)."""
    x = [v for (_, k), v in states(results, gen, strict).items() if seed is None or k == seed]
    out = {"turns": len(x), "loaded": sum(a for a, _ in x), "usable": sum(b is not None for _, b in x), "right": sum(b is True for _, b in x), "loaded_and_usable": sum(a and b is not None for a, b in x)}
    out["share"] = out["loaded_and_usable"] / out["turns"]
    return out


def share_interval(x: list[tuple[str, bool]], n: int = 10_000, seed: int = 0) -> list[float]:
    """95% bootstrap interval, over problems, of the share of turns that loaded the skill and gave a usable reference."""
    v = np.array([v for _, v in sorted(right_share([{"problem": p, "right": ok} for p, ok in x]).items())])
    return [float(c) for c in np.percentile(v[np.random.default_rng(seed).integers(0, len(v), (n, len(v)))].mean(axis=1), [2.5, 97.5])]


def other_name(results: str, gen: str) -> dict[int, int]:
    """By seed, how many replies do not define a function called `reference` (most use the function name of the task instead)."""
    x = [(r["seed"], "def reference(" in r["response"]) for r in lines(Path(results) / gen / "log.jsonl")]
    return {s: sum(k == s and not ok for k, ok in x) for s in sorted({k for k, _ in x})}


def without_skill(results: str) -> list | None:
    """The verdicts of the agent without the skill, or None while its run is not finished. The share of O3 and O5 does not need them."""
    try:
        return load_items(results, RUN, ASKED, 0)
    except (FileNotFoundError, ValueError):
        return None


def one_version(results: str, gen: str, run: str, seeds: list[int], strict: bool) -> dict:
    get = lambda r, s, k: load_items(results, r, s, k)
    skill, asked = get(run, SKILL, seeds), without_skill(results)
    against = lambda items: {"skill_vs_asked": slim(paired(items, asked))} if asked else {}
    by_seed = {k: {"turns": turns(results, gen, True, k), **against(get(run, SKILL, k))} for k in seeds}  # descriptive: a seed is one draw for the choice of the tool
    return {"turns": {**turns(results, gen, strict), "share_ci": share_interval(turn_states(results, gen, strict))}, **against(skill), "skill_vs_harness_reading": slim(paired(skill, get(HARNESS, "direct-swapped", S3))),
            "skill_vs_harness_reference": slim(paired(skill, get(HARNESS, "diffref-v2", S3))), "by_seed": by_seed}


def own_agent(results: str) -> dict:
    """The agent of its own: right references per turn against the third version's (O11) and its verdicts against the 7B asked for one in OpenClaw (O12)."""
    get = lambda r, s, k: load_items(results, r, s, k)
    replies = lambda gen: {(r["problem_id"], r["seed"]): r["response"] for r in lines(Path(results) / gen / "log.jsonl")}
    now, before, x = replies(GEN4), replies(AS_WRITTEN), rows(results, GEN4, AGENT, every=True)
    renamed = {k for k in now if now[k] != before[k]}
    strict = [{**r, "right": None if (r["problem"], r["seed"]) in renamed else r["right"]} for r in x]  # the instructions forbid the task's name
    count = lambda y: {"turns": len(y), "usable": sum(r["right"] is not None for r in y), "right": sum(r["right"] is True for r in y)}
    mine, asked, third = get(RUN4, AGENT, OWN3), without_skill(results), rows(results, GEN3, SKILL, every=True)
    out = {"turns": {**count(x), "name of the task": len(renamed)}, "by_seed": {k: {"turns": count([r for r in x if r["seed"] == k])} for k in OWN3}, "turns, the task's name not accepted": count(strict),
           "right references per turn": difference(x, third), "right references per turn, the task's name not accepted": difference(strict, third),
           "skill_vs_harness_reading": slim(paired(mine, get(HARNESS, "direct-swapped", S3))), "skill_vs_harness_reference": slim(paired(mine, get(HARNESS, "diffref-v2", S3)))}
    if asked:
        out["skill_vs_asked"] = slim(paired(mine, asked))
    say = lambda ok: "confirmed" if ok else "not confirmed"
    out["O11"], out["O12"] = say(out["right references per turn"]["ci"][0] > 0), say(out["skill_vs_asked"]["mcc"]["ci"][0] > 0) if asked else "open"
    return out


def build(results: str = "results") -> dict:
    out = one_version(results, GEN, RUN, S3, strict=False)
    if asked := without_skill(results):
        out["asked_vs_harness_reading"] = slim(paired(asked, load_items(results, HARNESS, "direct-swapped", 0)))
    out["O3"], out["O4"] = verdicts(out)
    # exploratory, after O3 had failed: seed 1 hardly ever loaded the skill, so how good are the references of the other two seeds?
    out["seeds 0 and 2, skill_vs_harness_reference"] = slim(paired(load_items(results, RUN, SKILL, [0, 2]), load_items(results, HARNESS, "diffref-v2", [0, 2])))
    done = lambda run: (Path(results) / run / "log.jsonl").exists()
    if done(RUN2):
        out["second version"] = two = one_version(results, GEN2, RUN2, NEW3, strict=True)
        two["O5"], two["O6"] = verdicts(two)
        two["another function name, by seed"] = other_name(results, GEN2)
    if done(RUN3):
        out["third version"] = three = one_version(results, GEN3, RUN3, LAST3, strict=True)
        three["O8"] = verdicts(three)[1]
        if (Path(results) / GEN2 / "artefact_checks.jsonl").exists():
            three["right references per turn"] = x = difference(rows(results, GEN3, SKILL, every=True), rows(results, GEN2, SKILL, every=True))
            three["O7"] = "confirmed" if x["ci"][0] > 0 else "not confirmed"
            # exploratory: one seed of the second version often used another function name, so its references could not be used. Is that the whole difference?
            names = out["second version"]["another function name, by seed"] if "second version" in out else other_name(results, GEN2)
            worst = max(names, key=names.get)
            three["another function name, by seed"] = other_name(results, GEN3)
            three["right references per turn, without the second version's worst seed"] = {"seed": worst, **difference(
                rows(results, GEN3, SKILL, every=True), [r for r in rows(results, GEN2, SKILL, every=True) if r["seed"] != worst])}
        else:
            three["O7"] = "open"
    if done(RUN4):
        out["agent of its own"] = own_agent(results)
    return out


def verdicts(d: dict) -> tuple[str, str]:
    say = lambda ok: "confirmed" if ok else "not confirmed"
    t = d["turns"]
    return MET if t["share"] >= LIMIT > t["share_ci"][0] else say(t["share"] >= LIMIT), say(d["skill_vs_asked"]["mcc"]["ci"][0] > 0) if "skill_vs_asked" in d else "open"


def markdown(d: dict) -> str:
    L = ["# The OpenClaw skill with the 7B, 123 held-out problems", "", "## First version: the first tool call is sampled at temperature 0.7", ""] + section(d, "O3", "O4")
    c = d["seeds 0 and 2, skill_vs_harness_reference"]
    L += ["", "Only seeds 0 and 2, which loaded the skill, against the harness's reference with the same seeds (exploratory): " + ", ".join(
        f"{m.upper()} {c[m]['reference']:.3f} / {c[m]['reading']:.3f}, {c[m]['diff']:+.3f} [{c[m]['ci'][0]:.3f}, {c[m]['ci'][1]:.3f}]" for m in ("mcc", "far", "frr")) + ". Why: `reference_style.md`."]
    if "second version" in d:
        L += ["", "## Second version: the call that loads the skill is the model's likeliest one (new seeds)", ""] + section(d["second version"], "O5", "O6")
        L += ["", "Replies in which the function has another name than `reference`, by seed: " + ", ".join(f"{k}: {v}" for k, v in d["second version"]["another function name, by seed"].items()) + ". They cannot be used."]
    if three := d.get("third version"):
        x = three.get("right references per turn")
        L += ["", "## Third version: one more sentence in the skill asks for plain steps (new seeds)", "", f"- O7 ({three['O7']}): right references per turn, minus those of the second version: "
              + (f"{x['a']:.1%} against {x['b']:.1%}, {100 * x['diff']:+.1f} points [{100 * x['ci'][0]:.1f}, {100 * x['ci'][1]:.1f}]." if x else "the second version is not finished.")] + section(three, "usable references", "O8")
        if y := three.get("right references per turn, without the second version's worst seed"):
            L += ["", f"O7 without seed {y['seed']} of the second version, in which many functions had another name (exploratory): {y['a']:.1%} against {y['b']:.1%}, {100 * y['diff']:+.1f} points [{100 * y['ci'][0]:.1f}, {100 * y['ci'][1]:.1f}]. "
                  + "In the third version by seed: " + ", ".join(f"{k}: {v}" for k, v in three["another function name, by seed"].items()) + "."]
    if own := d.get("agent of its own"):
        t, s, x, y = own["turns"], own["turns, the task's name not accepted"], own["right references per turn"], own["right references per turn, the task's name not accepted"]
        pts = lambda v: f"{v['a']:.1%} against {v['b']:.1%}, {100 * v['diff']:+.1f} points [{100 * v['ci'][0]:.1f}, {100 * v['ci'][1]:.1f}]"
        L += ["", "## An agent of its own: the instructions stand in AGENTS.md, and the function name of the task is accepted (new seeds)", "",
              f"- O11 ({own['O11']}): right references per turn, minus those of the skill's third version: {pts(x)}.",
              f"- {t['usable']} of {t['turns']} references were usable, {t['right']} were right. {t['name of the task']} had the function name of the task. If that name is not accepted: {s['usable']} usable, {s['right']} right, {pts(y)}.",
              f"- O12 ({own['O12']}): MCC minus that of the 7B asked for a verdict, inside OpenClaw: " + (
                  f"{own['skill_vs_asked']['mcc']['diff']:+.3f} [{own['skill_vs_asked']['mcc']['ci'][0]:.3f}, {own['skill_vs_asked']['mcc']['ci'][1]:.3f}]." if "skill_vs_asked" in own else "that run is not finished."), "",
              "| comparison (first minus second) | MCC | FAR | FRR | MCC difference [95% CI] |", "|---|---|---|---|---|", *comparisons(own, "agent"),
              "", "| seed | usable | right |", "|---|---|---|", *(f"| {k} | {v['turns']['usable']} of {v['turns']['turns']} | {v['turns']['right']} |" for k, v in own["by_seed"].items())]
    return "\n".join(L) + "\n"


def comparisons(d: dict, name: str = "skill") -> list[str]:
    L = []
    for key, text in (("skill_vs_asked", f"{name}, against the same agent asked for a verdict" if name == "skill" else f"{name}, against the 7B asked for a verdict in OpenClaw"), ("skill_vs_harness_reading", f"{name}, against reading in the harness"),
                      ("skill_vs_harness_reference", f"{name}, against the harness's reference"), ("asked_vs_harness_reading", "asked in OpenClaw, against reading in the harness")):
        if key in d:
            c = d[key]
            L.append(f"| {text} | " + " | ".join(f"{c[m]['reference']:.3f} / {c[m]['reading']:.3f}" for m in ("mcc", "far", "frr")) + f" | {c['mcc']['diff']:+.3f} [{c['mcc']['ci'][0]:.3f}, {c['mcc']['ci'][1]:.3f}] |")
    return L


def section(d: dict, share: str, gain: str) -> list[str]:
    t, L = d["turns"], []
    L += [f"- {share}{f' ({d[share]})' if share in d else ''}: {t['loaded_and_usable']} of {t['turns']} turns ({t['share']:.1%}) loaded the skill and returned a usable reference, 95% interval {t['share_ci'][0]:.1%} to {t['share_ci'][1]:.1%}; {t['loaded']} loaded it, {t['usable']} were usable, {t['right']} were right.",
          f"- {gain} ({d[gain]}): MCC with the skill minus MCC without it, inside OpenClaw: " + (
              f"{d['skill_vs_asked']['mcc']['diff']:+.3f} [{d['skill_vs_asked']['mcc']['ci'][0]:.3f}, {d['skill_vs_asked']['mcc']['ci'][1]:.3f}]." if "skill_vs_asked" in d else "the run without the skill is not finished."), "",
          "| comparison (first minus second) | MCC | FAR | FRR | MCC difference [95% CI] |", "|---|---|---|---|---|", *comparisons(d)]
    extra = t["loaded"] - sum(v["turns"]["loaded"] for v in d["by_seed"].values())  # the registered rule takes any tool call, the table only `skills_read`
    L += ["", "| seed | skill loaded | usable | right | MCC, skill / asked | difference [95% CI] |", "|---|---|---|---|---|---|"]
    for k, v in d["by_seed"].items():
        c = v.get("skill_vs_asked", {}).get("mcc")
        L.append(f"| {k} | {v['turns']['loaded']} of {v['turns']['turns']} | {v['turns']['usable']} | {v['turns']['right']} | "
                 + (f"{c['reference']:.3f} / {c['reading']:.3f} | {c['diff']:+.3f} [{c['ci'][0]:.3f}, {c['ci'][1]:.3f}] |" if c else "open | open |"))
    if extra:
        L += ["", f"The table counts the turns that read the skill itself (`skills_read`). By the registered rule, which takes any tool call that did not fail, {extra} more turns count as loaded."]
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results"); ap.add_argument("--out", default="reports/openclaw-skill")
    a = ap.parse_args(argv)
    d, o = build(a.results), Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "openclaw_skill.json").write_text(json.dumps(d, indent=1))
    (o / "openclaw_skill.md").write_text(markdown(d))
    print(markdown(d))


if __name__ == "__main__":
    main()
