"""How strongly a verifier leans towards CORRECT, read from the model's probabilities instead of drawn from its answer.

A verdict by reading is one draw at temperature 0.7. This asks for the same reply with the most likely token at every step and saves the probabilities
of the verdict's first token. From them follow the verdict without chance (temperature 0) and, with another cut-off, every other strictness
(`verifier.analysis.best_cutoff`). The prompts are those of the two reading strategies, unchanged.

    python -m verifier.harness.verdict_odds --corpus heldout-mac-q15b --run-id odds-heldout-mac-x7b

The candidates of a problem share the start of their prompt, and the two orders of the answers almost all of it, so the server may reuse what it has
already read (cache_prompt). Model calls only, no code is executed. Saved answers are skipped, so it can be started again at any time.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from verifier.harness.client import OpenAICompatibleClient
from verifier.harness.verify import load_corpus
from verifier.strategies import STRATEGIES

ORDERS = ("direct-swapped", "direct")  # INCORRECT listed first, CORRECT listed first
WORDS = ("CORRECT", "INCORRECT")
BEFORE = re.compile(r"\W*(VERDICT\W*)?", re.I)  # what may stand before the verdict
MAX_TOKENS, TOP = 8, 20


class OddsClient(OpenAICompatibleClient):
    """generate() returns the reply and, for each of its tokens, the most likely tokens at that place."""

    def __init__(self, **kwargs):
        super().__init__(extra_body={"cache_prompt": True, "logprobs": True, "top_logprobs": TOP}, **kwargs)

    def _parse(self, data: dict, latency: float):
        return super()._parse(data, latency), data["choices"][0]["logprobs"]["content"]


def begins(token: str, word: str) -> bool:
    """Whether this token starts the word, or is all of it."""
    t = token.strip().upper()
    return bool(t) and (word.startswith(t) or t.startswith(word))


def verdict_at(tokens: list[str]) -> int | None:
    """The place of the verdict's first token: at the start of the reply, or after VERDICT and signs only."""
    before = ""
    for i, t in enumerate(tokens):
        if BEFORE.fullmatch(before) and any(begins(t, w) for w in WORDS):
            return i
        before += t
    return None


def chances(top: list) -> tuple[float, float]:
    """The probabilities that the verdict begins as CORRECT and as INCORRECT. top: [token, log-probability] of the most likely tokens.
    A word that is not among them gets the probability of the last one listed, which is the most it can have."""
    p = [sum(math.exp(lp) for t, lp in top if begins(t, w)) for w in WORDS]
    floor = math.exp(min(lp for _, lp in top))
    return max(p[0], floor), max(p[1], floor)


def log_odds(top: list) -> float:
    c, i = chances(top)
    return math.log(c) - math.log(i)


def load(results: str | Path, run_id: str) -> dict[tuple[str, str, str], dict]:
    """(problem, candidate, order) -> saved record. A last line that was cut off is ignored."""
    path, out = Path(results) / run_id / "odds.jsonl", {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            out[r["problem_id"], r["candidate_id"], r["strategy"]] = r
    return out


def measure(client, rows: list[dict], problems: dict[str, dict], results: str | Path, run_id: str, limit: int | None = None) -> int:
    """Ask for every candidate in both orders; returns the number of calls made."""
    done, made = load(results, run_id), 0
    path = Path(results) / run_id / "odds.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n"):
        with path.open("a") as f:
            f.write("\n")
    with path.open("a", encoding="utf-8") as f:
        for r in sorted(rows, key=lambda r: r["problem_id"]):  # one problem after the other, so that its start can be reused
            for s in ORDERS:
                if (r["problem_id"], r["candidate_id"], s) in done:
                    continue
                if limit is not None and made >= limit:
                    return made
                g, content = client.generate(STRATEGIES[s].build_prompt(problems[r["problem_id"]], r["solution"]), temperature=0.0, seed=0, max_tokens=MAX_TOKENS)
                at = verdict_at([t["token"] for t in content])
                top = [] if at is None else [[t["token"], t["logprob"]] for t in content[at]["top_logprobs"]]
                f.write(json.dumps({"problem_id": r["problem_id"], "candidate_id": r["candidate_id"], "strategy": s, "reply": g.text, "at": at, "top": top,
                                    "input_tokens": g.input_tokens, "latency_s": round(g.latency_s, 4)}) + "\n")
                f.flush()
                made += 1
    return made


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.harness.verdict_odds")
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--results", default="results")
    ap.add_argument("--limit", type=int, help="stop after this many calls (for a trial)")
    a = ap.parse_args(argv)
    from verifier.corpus.labelling import load_problems  # dataset only

    rows, _ = load_corpus(a.results, a.corpus)
    client = OddsClient()
    path = Path(a.results) / a.run_id / "odds_meta.json"
    meta = {"run_id": a.run_id, "corpus_run": a.corpus, "verifier_model": client.model, "max_tokens": MAX_TOKENS, "top_logprobs": TOP,
            "template_sha256": {s: STRATEGIES[s].template_sha256 for s in ORDERS}}
    if path.exists():
        old = json.loads(path.read_text())
        if {k: old.get(k) for k in meta} != meta:
            raise ValueError(f"{a.run_id} was made with other settings; use a new run id")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({**meta, "started": datetime.now(timezone.utc).isoformat(timespec="seconds")}, indent=2))
    made = measure(client, rows, load_problems(), a.results, a.run_id, a.limit)
    saved = load(a.results, a.run_id)
    print(f"{made} model calls; {len(saved)} of {len(rows) * len(ORDERS)} saved, {sum(r['at'] is None for r in saved.values())} without a verdict")
    return 0


if __name__ == "__main__":
    sys.exit(main())
