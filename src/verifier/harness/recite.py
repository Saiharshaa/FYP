"""Can a model recite the benchmark's problem statements? (plan of 2026-12-30 in the notebook, fixed before any number; exploratory)

The statement is cut after a quarter, a half and three quarters of its words. The model gets the first part as plain text, without a chat template, and goes on with
the likeliest token at every step. Counted are the words that come out exactly as in the statement, signs and capitals included. "Recited" means ten in a row
after at least one cut; a cut with fewer than ten words left is not used. LiveCodeBench (published after these models were trained) shows what chance gives.

    python -m verifier.harness.recite --run-id recite-x7b          needs the model server; saved answers are skipped

Model calls only, no code is executed. The log holds problem texts, those of LiveCodeBench included, so it stays in results/ and is never pushed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import httpx

SETS = {"HumanEval+ held-out": ("heldout-mac-q15b",), "MBPP+ unused": ("mbpp150-unseen-q15b", "mbpp126-rest-q15b"), "LiveCodeBench": ("lcb50-mac-q15b",)}
CUTS, NEED = (0.25, 0.5, 0.75), 10
STEPS = (12, 48, 160)  # tokens: ask for more only while everything so far is right


def cut(text: str, share: float) -> tuple[str, list[str]] | None:
    """The start of the text up to the end of a word, and the words that follow. None if fewer than ten follow."""
    words = list(re.finditer(r"\S+", text))
    k = max(1, round(len(words) * share))
    rest = [m.group() for m in words[k:]]
    return (text[:words[k - 1].end()], rest) if len(rest) >= NEED else None


def matched(reply: str, rest: list[str], finished: bool) -> tuple[int, bool]:
    """How many words of the reply are right before the first wrong one, and whether nothing was wrong so far.
    The last word of an unfinished reply may be cut off, so it is not counted; it is wrong only if the statement's word does not start with it."""
    if reply and not reply[0].isspace():
        return 0, False  # it goes on with the word before
    got = reply.split()
    open_end = got.pop() if got and not finished and not reply[-1].isspace() else ""
    n = next((i for i, (a, b) in enumerate(zip(got, rest)) if a != b), min(len(got), len(rest)))
    if n < len(got) and n < len(rest):
        return n, False
    return n, n >= len(rest) or rest[n].startswith(open_end)


def texts(results: str | Path) -> dict[str, dict[str, str]]:
    """benchmark -> problem -> statement as plain text"""
    from evalplus.data import get_human_eval_plus, get_mbpp_plus

    R = Path(results)
    P = {k: p["prompt"] for d in (get_human_eval_plus(), get_mbpp_plus()) for k, p in d.items()}
    P |= {r["task_id"]: r["prompt"] for r in map(json.loads, (R / "lcb" / "subset.jsonl").open())}
    return {b: {p: P[p] for p in sorted({json.loads(line)["problem_id"] for c in cs for line in (R / c / "corpus.jsonl").open()})} for b, cs in SETS.items()}


class Completer:
    """Plain continuation of a text (POST {base}/completions), temperature 0."""

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.model = os.environ["VERIFIER_MODEL"]
        self.http = httpx.Client(base_url=os.environ["VERIFIER_BASE_URL"].rstrip("/"), timeout=300.0, transport=transport)
        self.calls = 0

    def __call__(self, text: str, tokens: int) -> tuple[str, bool]:
        """The continuation, and whether the model ended it by itself."""
        for attempt in range(5):
            try:
                r = self.http.post("/completions", json={"model": self.model, "prompt": text, "temperature": 0.0, "seed": 0, "max_tokens": tokens, "cache_prompt": True})
                r.raise_for_status()
                self.calls += 1
                c = r.json()["choices"][0]
                return c["text"], c.get("finish_reason") != "length"
            except (httpx.TransportError, httpx.HTTPStatusError):
                if attempt == 4:
                    raise
                time.sleep(2 ** attempt)
        raise AssertionError("unreachable")


def recite(ask, text: str) -> list[dict]:
    """One record per usable cut."""
    out = []
    for share in CUTS:
        c = cut(text, share)
        if c is None:
            continue
        for tokens in STEPS:
            reply, finished = ask(c[0], tokens)
            n, right = matched(reply, c[1], finished)
            if not right or finished or n >= len(c[1]):
                break
        out.append({"cut": share, "words_left": len(c[1]), "right_words": n, "reply": reply})
    return out


def load(path: Path) -> dict[tuple[str, str], dict]:
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:  # a last line that was cut off
                continue
            out[r["benchmark"], r["problem_id"]] = r
    return out


def run(ask, statements: dict[str, dict[str, str]], path: Path, limit: int | None = None) -> int:
    done, made = load(path), 0
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size and not path.read_bytes().endswith(b"\n"):
        with path.open("a") as f:
            f.write("\n")
    with path.open("a", encoding="utf-8") as f:
        for b, problems in statements.items():
            for p, text in problems.items():
                if (b, p) in done:
                    continue
                if limit is not None and made >= limit:
                    return made
                f.write(json.dumps({"benchmark": b, "problem_id": p, "cuts": recite(ask, text)}) + "\n")
                f.flush()
                made += 1
    return made


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m verifier.harness.recite")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--results", default="results")
    ap.add_argument("--limit", type=int, help="stop after this many problems (for a trial)")
    a = ap.parse_args(argv)
    ask, statements = Completer(), texts(a.results)
    d = Path(a.results) / a.run_id
    d.mkdir(parents=True, exist_ok=True)
    meta = {"run_id": a.run_id, "model": ask.model, "cuts": CUTS, "need": NEED, "steps": STEPS}
    f = d / "recite_meta.json"
    if f.exists() and json.loads(f.read_text()) != json.loads(json.dumps(meta)):
        raise ValueError(f"{a.run_id} was made with other settings; use a new run id")
    f.write_text(json.dumps(meta, indent=2))
    made = run(ask, statements, d / "recite.jsonl", a.limit)
    saved = load(d / "recite.jsonl")
    print(f"{made} problems asked now ({ask.calls} calls), {len(saved)} of {sum(map(len, statements.values()))} saved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
