"""The diffref-oracle skill in OpenClaw with the model that gains from a reference: the local 7B on the 123 held-out problems (O3 and O4).

O3: at least 80% of the turns load the skill and return a reference that can be used.
O4: with the skill (seeds 0-2) the agent has a higher MCC than the same agent asked for a verdict without it (seed 0).
Beside them: the skill against the harness's own reference, and reading in OpenClaw against reading in the harness.

A turn has loaded the skill if one of its tool calls was made without a failure. The only tools are `read` and `skills_read`, and the workspace holds only
the skill and a short AGENTS.md. The first tool call is started for the model (openclaw/tool_adapter.py), so O3 is mainly a test of the references.
A reference can be used if it gives a verdict on the benchmark's official solution.

    python -m verifier.analysis.openclaw_skill --out reports/openclaw-skill
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from verifier.analysis.compare import load_items, paired
from verifier.analysis.late_checks import slim

GEN, RUN, HARNESS = "gen-heldout-mac-x7b-openclaw-skill", "verify-heldout-mac-x7b-openclaw", "verify-heldout-mac-x7b"
SKILL, ASKED, S3 = "diffref-openclaw-skill", "direct-openclaw", [0, 1, 2]


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def states(results: str) -> dict[tuple[str, int], tuple[bool, bool | None]]:
    """(problem, seed) -> whether the turn loaded the skill, and whether its reference was right (None: it could not be used)."""
    d = Path(results) / GEN
    loaded = {(t["problem_id"], t["seed"]): bool(t["tools"]) and t["tools"]["calls"] > t["tools"]["failures"] for t in lines(d / "turns.jsonl")}
    state = {(c["problem_id"], c["seed"]): c["canonical_accepted"] for c in lines(d / "artefact_checks.jsonl")}
    return {k: (loaded.get(k, False), state.get(k)) for k in ((r["problem_id"], r["seed"]) for r in lines(d / "log.jsonl"))}


def turn_states(results: str) -> list[tuple[str, bool]]:
    """For O3: the problem of each turn, and whether the skill was loaded and the reference could be used."""
    return [(p, loaded and right is not None) for (p, _), (loaded, right) in states(results).items()]


def turns(results: str) -> dict:
    """How many turns loaded the skill, how many references could be used, and how many turns did both."""
    x = list(states(results).values())
    out = {"turns": len(x), "loaded": sum(a for a, _ in x), "usable": sum(b is not None for _, b in x), "right": sum(b is True for _, b in x), "loaded_and_usable": sum(a and b is not None for a, b in x)}
    out["share"] = out["loaded_and_usable"] / out["turns"]
    return out


def build(results: str = "results") -> dict:
    get = lambda run, s, seeds: load_items(results, run, s, seeds)
    skill = get(RUN, SKILL, S3)
    out = {"turns": turns(results), "skill_vs_asked": slim(paired(skill, get(RUN, ASKED, 0))), "skill_vs_harness_reading": slim(paired(skill, get(HARNESS, "direct-swapped", S3))),
           "skill_vs_harness_reference": slim(paired(skill, get(HARNESS, "diffref-v2", S3))), "asked_vs_harness_reading": slim(paired(get(RUN, ASKED, 0), get(HARNESS, "direct-swapped", 0)))}
    out["O3"] = "confirmed" if out["turns"]["share"] >= 0.8 else "not confirmed"
    out["O4"] = "confirmed" if out["skill_vs_asked"]["mcc"]["ci"][0] > 0 else "not confirmed"
    return out


def markdown(d: dict) -> str:
    t, L = d["turns"], ["# The OpenClaw skill with the 7B, 123 held-out problems", ""]
    L += [f"- O3 ({d['O3']}): {t['loaded_and_usable']} of {t['turns']} turns ({t['share']:.1%}) loaded the skill and returned a usable reference; {t['loaded']} loaded it, {t['usable']} were usable, {t['right']} were right.",
          f"- O4 ({d['O4']}): MCC with the skill minus MCC without it, inside OpenClaw: {d['skill_vs_asked']['mcc']['diff']:+.3f} [{d['skill_vs_asked']['mcc']['ci'][0]:.3f}, {d['skill_vs_asked']['mcc']['ci'][1]:.3f}].", "",
          "| comparison (first minus second) | MCC | FAR | FRR | MCC difference [95% CI] |", "|---|---|---|---|---|"]
    for key, name in (("skill_vs_asked", "skill, against the same agent asked for a verdict"), ("skill_vs_harness_reading", "skill, against reading in the harness"), ("skill_vs_harness_reference", "skill, against the harness's reference"),
                      ("asked_vs_harness_reading", "asked in OpenClaw, against reading in the harness")):
        c = d[key]
        L.append(f"| {name} | " + " | ".join(f"{c[m]['reference']:.3f} / {c[m]['reading']:.3f}" for m in ("mcc", "far", "frr")) + f" | {c['mcc']['diff']:+.3f} [{c['mcc']['ci'][0]:.3f}, {c['mcc']['ci'][1]:.3f}] |")
    return "\n".join(L) + "\n"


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
