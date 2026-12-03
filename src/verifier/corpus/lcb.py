"""LiveCodeBench (code_generation_lite) as a post-cutoff contamination check.

Decision (user, 2026-11-30): problems released after the verifier/generator
models' training cut-off (Qwen2.5-Coder, Sept 2024) test whether results on
HumanEval+/MBPP+ are inflated by contamination.

Source: Hugging Face dataset livecodebench/code_generation_lite, pinned to one
revision; only test5.jsonl and test6.jsonl (about 690 MB) are downloaded, each
checked against its sha256. The problem text is NOT committed (LeetCode
statements; dataset card says only "cc"): every host rebuilds the identical
subset from the pinned revision and the seed.

Subset: LeetCode (function-style) easy/medium problems with contest_date on or
after [lcb] date_from; problems whose starter uses ListNode/TreeNode/Optional,
whose expected outputs contain floats (LiveCodeBench compares with exact ==), or
whose tests exceed max_test_chars are dropped; then n_problems are sampled with
the seed.

Each `class Solution` starter is unwrapped into a top-level function (prompt =
signature + the question as its docstring), because the harness and evalplus's
sanitizer call/keep top-level functions. The grader still accepts a Solution
class, as LiveCodeBench's does.

Private tests are stored as base64(zlib(pickle(json string))). Pickle can
execute code, so they are decoded with an unpickler that refuses every global:
only plain data (a str) can come out.

Grading mirrors LiveCodeBench's testing_util for functional problems: star-
import preamble, `Solution().<func>(*args)` or the top-level function, tuple
result -> list, exact == against the JSON output, 6 s per test, stop at the
first failure. Codes map to failure_category: wrong answer -> wrong_output,
timeout -> timeout, runtime/compile error -> error. Public tests are reported as
the "base" suite and private tests as "plus".
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import pickle
import random
import re
import secrets
import textwrap
import zlib
from pathlib import Path

REPO = "livecodebench/code_generation_lite"
REVISION = "0fe84c3912ea0c4d4a78037083943e8f0c4dd505"  # 2025-06-05
FILES = {"test5.jsonl": "7f77571c2a6df0c2a72a3277650309f67e01e0008e18117e624633df53f81214",
         "test6.jsonl": "bb4c364f71921c4495a6ad15abe1a927350b720009f4933e2e71f8af0f6fd1f5"}
DEFAULTS = {"date_from": "2024-10-01", "difficulties": ["easy", "medium"], "n_problems": 50,
            "seed": 2026, "max_test_chars": 2_000_000, "per_test_timeout_s": 6.0,
            "cache_dir": "results/lcb_raw", "subset_path": "results/lcb/subset.jsonl"}
EXCLUDE_STARTER = ("ListNode", "TreeNode", "Optional[")


# ------------------------------------------------------------- download/decode

def download(cache_dir: str | Path, revision: str = REVISION) -> list[Path]:
    """Fetch the pinned files into their own directory; verify sha256."""
    import httpx

    d = Path(cache_dir) / revision
    d.mkdir(parents=True, exist_ok=True)
    out = []
    for name, sha in FILES.items():
        path = d / name
        if not path.exists() or _sha256(path) != sha:
            url = f"https://huggingface.co/datasets/{REPO}/resolve/{revision}/{name}"
            tmp = path.with_suffix(".part")
            with httpx.stream("GET", url, follow_redirects=True, timeout=120) as r, open(tmp, "wb") as f:
                r.raise_for_status()
                for chunk in r.iter_bytes(1 << 20):
                    f.write(chunk)
            got = _sha256(tmp)
            if got != sha:
                tmp.unlink()
                raise ValueError(f"{name}: sha256 {got} != pinned {sha}")
            tmp.rename(path)
        out.append(path)
    return out


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class _DataOnlyUnpickler(pickle.Unpickler):
    def find_class(self, module, name):  # no globals => no code can run
        raise pickle.UnpicklingError(f"refused global {module}.{name}")


def decode_tests(s: str) -> list[dict]:
    """Public tests are JSON; private tests may be base64(zlib(pickle(json str)))."""
    try:
        return json.loads(s)
    except ValueError:
        raw = zlib.decompress(base64.b64decode(s.encode("utf-8")))
        obj = _DataOnlyUnpickler(io.BytesIO(raw)).load()
        if not isinstance(obj, str):
            raise ValueError(f"private tests decoded to {type(obj).__name__}, expected str")
        return json.loads(obj)


# ------------------------------------------------------------- select/convert

def _has_float(x) -> bool:
    if isinstance(x, float):
        return True
    if isinstance(x, (list, tuple)):
        return any(_has_float(i) for i in x)
    if isinstance(x, dict):
        return any(_has_float(v) for v in x.values())
    return False


def unwrap_starter(starter: str, func_name: str) -> str | None:
    """`class Solution:\\n    def f(self, a: int) -> int:` -> `def f(a: int) -> int:`."""
    m = re.search(rf"^([ \t]*)def\s+{re.escape(func_name)}\s*\((.*?)\)\s*(->\s*[^:]+)?:",
                  starter, re.M | re.S)
    if not m:
        return None
    params = re.sub(r"^\s*self\s*,?\s*", "", m.group(2).strip())
    ret = f" {m.group(3).strip()}" if m.group(3) else ""
    return f"def {func_name}({params}){ret}:"


def to_problem(rec: dict, public: list[dict], private: list[dict]) -> dict | None:
    meta = json.loads(rec.get("metadata") or "{}")
    func = meta.get("func_name")
    if not func:
        return None
    sig = unwrap_starter(rec["starter_code"], func)
    if sig is None:
        return None
    body = rec["question_content"].strip().replace("\\", "\\\\").replace('"""', "'''")
    doc = textwrap.indent(body, "    ")
    prompt = f'from typing import List\n\n{sig}\n    """\n{doc}\n    """\n'
    tests = [{"input": t["input"], "output": t["output"]} for t in public + private]
    return {"task_id": f"LCB/{rec['question_id']}", "prompt": prompt, "entry_point": func,
            "starter_code": rec["starter_code"], "question_title": rec["question_title"],
            "contest_date": rec["contest_date"], "difficulty": rec["difficulty"],
            "tests": tests, "n_public": len(public), "atol": 0, "canonical_solution": None}


def select(paths: list[Path], cfg: dict) -> tuple[list[dict], dict]:
    c = {**DEFAULTS, **cfg}
    pool, dropped = [], {"starter": 0, "float": 0, "size": 0, "unwrap": 0}
    for path in paths:
        with open(path, encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                if rec.get("platform") != "leetcode" or rec.get("difficulty") not in c["difficulties"]:
                    continue
                if rec["contest_date"][:10] < c["date_from"]:
                    continue
                if any(k in rec["starter_code"] for k in EXCLUDE_STARTER):
                    dropped["starter"] += 1
                    continue
                if len(rec["public_test_cases"]) + len(rec["private_test_cases"]) > c["max_test_chars"]:
                    dropped["size"] += 1
                    continue
                public, private = decode_tests(rec["public_test_cases"]), decode_tests(rec["private_test_cases"])
                if any(_has_float(json.loads(t["output"])) for t in public + private):
                    dropped["float"] += 1
                    continue
                prob = to_problem(rec, public, private)
                if prob is None:
                    dropped["unwrap"] += 1
                    continue
                pool.append(prob)
    pool.sort(key=lambda p: p["task_id"])
    chosen = random.Random(c["seed"]).sample(pool, min(c["n_problems"], len(pool)))
    chosen.sort(key=lambda p: (p["contest_date"], p["task_id"]))
    meta = {"repo": REPO, "revision": REVISION, "files": FILES, "filters": {k: c[k] for k in (
        "date_from", "difficulties", "n_problems", "seed", "max_test_chars")},
            "eligible": len(pool), "dropped": dropped, "selected": len(chosen),
            "by_difficulty": {d: sum(p["difficulty"] == d for p in chosen) for d in c["difficulties"]},
            "date_range": [chosen[0]["contest_date"], chosen[-1]["contest_date"]] if chosen else None}
    return chosen, meta


def load_subset(cfg: dict | None = None) -> dict[str, dict]:
    """Problems keyed by task_id; builds (download + select) on first use."""
    c = {**DEFAULTS, **(cfg or {})}
    path = Path(c["subset_path"])
    if not path.exists():
        probs, meta = select(download(c["cache_dir"]), c)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(p) + "\n" for p in probs))
        path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2))
    return {p["task_id"]: p for p in map(json.loads, path.read_text().splitlines())}


def subset_info(cfg: dict | None = None) -> dict:
    c = {**DEFAULTS, **(cfg or {})}
    path = Path(c["subset_path"])
    md5 = hashlib.md5(path.read_bytes()).hexdigest() if path.exists() else None
    return {"dataset": "LiveCodeBench-lite", "version": REVISION[:12], "md5": md5}


# ------------------------------------------------------------- grading

_GRADER = r'''
import copy, json, os, signal, sys
_NONCE = __NONCE__
_OUT = os.dup(1)
_null = os.open(os.devnull, os.O_WRONLY)
os.dup2(_null, 1); os.dup2(_null, 2)
def _emit(d):
    os.write(_OUT, ("\n" + _NONCE + json.dumps(d) + "\n").encode()); os._exit(0)
class _Limit(BaseException):
    pass
def _alarm(signum, frame):
    raise _Limit()
signal.signal(signal.SIGALRM, _alarm)
_SOL = __SOL__
_TESTS = __TESTS__
_ENTRY = __ENTRY__
_LIMIT = __LIMIT__
_PRE = "from typing import *\nfrom collections import *\nfrom itertools import *\nfrom functools import *\nfrom heapq import *\nfrom bisect import *\nfrom math import *\nfrom string import *\nfrom operator import *\nimport math, string, re, random, heapq, bisect, itertools, functools, collections, operator, copy, sys\n"
_ns = {"__name__": "candidate"}
try:
    signal.setitimer(signal.ITIMER_REAL, _LIMIT)
    exec(compile(_PRE + _SOL, "candidate", "exec"), _ns)
    signal.setitimer(signal.ITIMER_REAL, 0)
    if isinstance(_ns.get("Solution"), type) and hasattr(_ns["Solution"], _ENTRY):
        _fn = getattr(_ns["Solution"](), _ENTRY)
    else:
        _fn = _ns[_ENTRY]
except BaseException as e:
    _emit({"status": "error", "index": 0, "phase": "load", "error": type(e).__name__, "n": len(_TESTS)})
for _i, _t in enumerate(_TESTS):
    try:
        _args = [json.loads(l) for l in _t["input"].split("\n")]
        _exp = json.loads(_t["output"])
    except BaseException as e:
        _emit({"status": "test_invalid", "index": _i, "error": type(e).__name__, "n": len(_TESTS)})
    try:
        signal.setitimer(signal.ITIMER_REAL, _LIMIT)
        _got = _fn(*copy.deepcopy(_args))
        signal.setitimer(signal.ITIMER_REAL, 0)
    except _Limit:
        _emit({"status": "timeout", "index": _i, "n": len(_TESTS)})
    except BaseException as e:
        signal.setitimer(signal.ITIMER_REAL, 0)
        _emit({"status": "error", "index": _i, "phase": "call", "error": type(e).__name__, "n": len(_TESTS)})
    if isinstance(_got, tuple):
        _got = list(_got)
    try:
        _ok = _got == _exp
    except BaseException:
        _ok = False
    if not _ok:
        _emit({"status": "wrong", "index": _i, "n": len(_TESTS)})
_emit({"status": "pass", "index": len(_TESTS), "n": len(_TESTS)})
'''


def grader_script(problem: dict, solution: str, nonce: str, per_test_s: float = 6.0) -> str:
    values = {"NONCE": nonce, "SOL": solution, "TESTS": problem["tests"],
              "ENTRY": problem["entry_point"], "LIMIT": per_test_s}
    return re.sub(r"__(NONCE|SOL|TESTS|ENTRY|LIMIT)__", lambda m: json.dumps(values[m.group(1)]),
                  _GRADER)


def parse_grade(stdout: str, nonce: str) -> dict | None:
    for line in reversed((stdout or "").splitlines()):
        if line.startswith(nonce):
            return json.loads(line[len(nonce):])
    return None


CATEGORY = {"wrong": "wrong_output", "timeout": "timeout", "error": "error",
            "test_invalid": "unknown"}


def to_label(problem: dict, res: dict | None, timed_out: bool):
    from verifier.corpus.labelling import Label

    tid, n_pub = problem["task_id"], problem["n_public"]
    if res is None:  # killed (memory, hard timeout) before reporting
        return Label(tid, "fail", "not_run", 0, 0, "base", 0,
                     failure_category="timeout" if timed_out else "error",
                     rerun={"status": "no_result", "timed_out": timed_out})
    if res["status"] == "pass":
        n_priv = res["n"] - n_pub
        return Label(tid, "pass", "pass", n_pub, n_priv)
    i = res["index"]
    in_public = i < n_pub
    return Label(tid, "fail" if in_public else "pass", "not_run" if in_public else "fail",
                 min(i, n_pub), 0 if in_public else i - n_pub,
                 "base" if in_public else "plus", i if in_public else i - n_pub,
                 failure_category=CATEGORY[res["status"]], rerun=res)


def label_one(problem: dict, solution: str, sandbox, memory_mb: int, per_test_s: float = 6.0):
    nonce = "@@" + secrets.token_hex(16) + "@@"
    r = sandbox.run(grader_script(problem, solution, nonce, per_test_s),
                    timeout_s=per_test_s * (len(problem["tests"]) + 1) + 15, memory_mb=memory_mb)
    return to_label(problem, parse_grade(r["stdout"], nonce), r["timed_out"])
