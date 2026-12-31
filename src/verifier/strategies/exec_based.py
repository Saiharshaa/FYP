"""Execution-based strategies (c) self-generated tests and (d) brute-force
reference + differential testing. Decision (user, 2026-11-29): the verifier
writes its tests / reference from the PROBLEM ONLY (signature + docstring),
never seeing a candidate; one artefact per (problem, seed) is shared by all
candidates of that problem.

Two stages, mirroring corpus generate/label:
  1. model stage (safe anywhere): prompt -> artefact code, logged per problem
     with candidate_id "*" (harness.exec_verify generate)
  2. execution stage (sandbox; Linux only): every candidate is run against the
     artefact inside one sandboxed process per (artefact, candidate)
     (harness.exec_verify execute)

Verdict rules (fixed before any execution result was seen):
  selftest  all asserts pass -> CORRECT; any assert fails / errors / times out
            -> INCORRECT; no usable asserts -> no verdict
  diffref   candidate output equals the reference on every input where the
            reference itself returns -> CORRECT; any mismatch, candidate error or
            timeout -> INCORRECT; reference / gen_inputs unusable, or no input
            the reference can evaluate -> no verdict
  candidate code that crashes at definition time -> INCORRECT
  sandbox kill / timeout of the whole process -> INCORRECT
No verdict counts as reject in the reports, as for (a)/(b).
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

SELFTEST_TEMPLATE = """\
You are writing tests for a Python function before it is used. Below is its \
specification (signature and docstring). You have not seen any implementation.

Specification:
```python
{problem}
```

Write between 5 and 15 test cases as plain `assert` statements that call \
`{entry_point}` directly and compare the result with the exact expected value. \
Cover the docstring examples, edge cases (empty or minimal inputs, boundaries, \
duplicates, negative numbers where valid) and at least one less obvious case. \
Use only valid inputs as described by the specification, and make sure every \
expected value is correct.

Reply with one ```python code block containing only the assert statements \
(and any imports they need). Do not define `{entry_point}`.
"""

DIFFREF_TEMPLATE = """\
You are building a test oracle for a Python function. Below is its \
specification (signature and docstring). You have not seen any implementation.

Specification:
```python
{problem}
```

Write, in one ```python code block:
1. `def reference(...)`: a simple, obviously correct implementation of the \
specification with the same parameters. Prefer brute force and clarity over speed.
2. `def gen_inputs():` returning a list of 20 to 50 argument tuples, one tuple \
per call (for example `[([1, 2, 3], 2), ([], 0)]`), covering the docstring \
examples, edge cases and small varied cases. Use only valid inputs, and keep \
them small so the brute-force reference finishes quickly.

Do not define or call `{entry_point}`.
"""

_FENCED = re.compile(r"```(?:python|py)?[ \t]*\n(.*?)```", re.S)


def extract_code(response: str) -> str:
    """First fenced code block (python or bare); else the whole response."""
    m = _FENCED.search(response or "")
    return m.group(1) if m else (response or "")


@dataclass(frozen=True)
class ExecStrategy:
    name: str
    template: str
    max_tokens: int
    kind: str  # "selftest" | "diffref"
    harness: int = 1          # sandbox script version (see build_script)
    source: str | None = None  # execute another strategy's artefacts (no generation)

    @property
    def artefact_strategy(self) -> str:
        return self.source or self.name

    @property
    def template_sha256(self) -> str:
        return hashlib.sha256(self.template.encode()).hexdigest()

    def build_prompt(self, problem: dict) -> str:
        """Problem statement only: never a candidate, tests, labels or categories."""
        return self.template.format(problem=problem["prompt"].strip(),
                                    entry_point=problem["entry_point"])

    def parse_verdict(self, text: str) -> None:
        return None  # model stage has no verdict; execution decides


# v2 (decision 2026-11-29, AFTER inspecting the first run; reported alongside
# v1, never replacing it). First-run problems, mostly setup: the DIFFREF example
# `[([1, 2, 3], 2), ([], 0)]` reads like (input, expected) pairs and 77/120 7B
# artefacts returned such pairs; 27/120 selftest artefacts put their asserts in
# pytest-style test_* functions, which harness 1 ignores; 10 references used
# typing names without the problem's imports; 5 were cut off at max_tokens.
DIFFREF_V2_TEMPLATE = """\
You are building a test oracle for a Python function. Below is its \
specification (signature and docstring). You have not seen any implementation.

Specification:
```python
{problem}
```

Write, in one ```python code block:
1. `def reference(...)`: a simple, obviously correct implementation of the \
specification with the same parameters. Prefer brute force and clarity over speed. \
Do not repeat the docstring.
2. `def gen_inputs():` returning a list of 20 to 50 test inputs. Each element is a \
tuple containing ONLY the arguments for one call, in parameter order, never the \
expected result. For a function `f(xs, k)` an element looks like `([3, 1, 2], 2)`; \
for a one-parameter function `g(s)` it looks like `("abc",)`. Cover the docstring \
examples, edge cases and small varied cases. Use only valid inputs, and keep them \
small so the brute-force reference finishes quickly.

Do not define or call `{entry_point}`.
"""

SELFTEST = ExecStrategy("selftest", SELFTEST_TEMPLATE, max_tokens=768, kind="selftest")
DIFFREF = ExecStrategy("diffref", DIFFREF_TEMPLATE, max_tokens=1024, kind="diffref")
# harness 2: also runs pytest-style test_* functions; provides the problem's imports
SELFTEST_V2 = ExecStrategy("selftest-v2", SELFTEST_TEMPLATE, max_tokens=768, kind="selftest",
                           harness=2, source="selftest")
DIFFREF_V2 = ExecStrategy("diffref-v2", DIFFREF_V2_TEMPLATE, max_tokens=1536, kind="diffref",
                          harness=2)
# diffref-perf (2026-12-05): diffref-v2 plus a stress check for the timeout blind
# spot found in RQ3 (diffref-v2 accepted 46% of timeout bugs). Identical prompt
# with one added item; the verdict is diffref's, except that a candidate exceeding
# STRESS_LIMIT_S on any verifier-written stress input is rejected. A crash on a
# stress input is ignored (the input itself may be invalid); a missing or broken
# gen_stress_inputs degrades to plain diffref-v2.
STRESS_LIMIT_S = 2.0
DIFFREF_PERF_TEMPLATE = DIFFREF_V2_TEMPLATE.replace(
    "\nDo not define or call `{entry_point}`.\n",
    "3. `def gen_stress_inputs():` returning 1 to 3 argument tuples, in the same "
    "format, that are as large as the specification allows, to check that an "
    "implementation is fast enough. If no limit is stated, use sizes around 10,000 "
    "elements (or values around 10**6). Build them quickly, without calling `reference`.\n"
    "\nDo not define or call `{entry_point}`.\n")
assert DIFFREF_PERF_TEMPLATE != DIFFREF_V2_TEMPLATE
DIFFREF_PERF = ExecStrategy("diffref-perf", DIFFREF_PERF_TEMPLATE, max_tokens=1536,
                            kind="diffperf", harness=2)
# diffref-v2-long (2026-12-08, exploratory, post-hoc): identical prompt and harness to
# diffref-v2 with a larger output budget, after 75/369 DeepSeek diffref-v2 artefacts
# were truncated at 1536 tokens by over-long gen_inputs lists.
DIFFREF_V2_LONG = ExecStrategy("diffref-v2-long", DIFFREF_V2_TEMPLATE, max_tokens=3072,
                               kind="diffref", harness=2)
# diffref-nemoir (2026-12-08): the diffref-v2 instructions run as a NemoIR workflow
# (nemoir/workflows/diffref_verdict.nemo, compiler v0.1.10, nemoir-runtime 0.11.1).
# Artefacts are produced by nemoir/run_diffref_pilot.py, not by exec_verify generate;
# execution uses the same harness 2 as diffref-v2.
DIFFREF_NEMOIR = ExecStrategy("diffref-nemoir", "NemoIR workflow nemoir/workflows/diffref_verdict.nemo",
                              max_tokens=1536, kind="diffref", harness=2)
# diffref-openclaw (2026-12-14): the frozen diffref-v2 prompt sent as the user message of one headless OpenClaw
# agent turn (openclaw@2026.12.11, text-only agent, config openclaw/openclaw.json5). Artefacts are produced by
# openclaw/run_diffref_pilot.py; execution uses the same harness 2 as diffref-v2.
DIFFREF_OPENCLAW = ExecStrategy("diffref-openclaw", "OpenClaw agent turn with the diffref-v2 prompt (openclaw/run_diffref_pilot.py)",
                                max_tokens=1536, kind="diffref", harness=2)
# diffref-openclaw-skill (pre-registered 2026-12-15, O1-O2): Claude Haiku 5.5 in OpenClaw loads the diffref-oracle skill
# itself (message = /diffref-oracle + spec only; config openclaw/openclaw-claude.json5). Same harness 2 as diffref-v2.
DIFFREF_OPENCLAW_SKILL = ExecStrategy("diffref-openclaw-skill", "OpenClaw skill diffref-oracle (openclaw/run_diffref_pilot.py --mode skill)",
                                      max_tokens=1536, kind="diffref", harness=2)
# diffref-openclaw-agent (2026-12-30): the same instructions as the AGENTS.md of an OpenClaw agent without tools (openclaw/run_agent.py). Same harness 2.
DIFFREF_OPENCLAW_AGENT = ExecStrategy("diffref-openclaw-agent", "OpenClaw agent with the skill's text in AGENTS.md (openclaw/run_agent.py)",
                                      max_tokens=1536, kind="diffref", harness=2)
# selftest-openclaw-skill and -agent (2026-12-30): selftest's prompt as an OpenClaw skill and as the AGENTS.md of an agent (openclaw/run_strategies.py). Harness 2, as for selftest-v2.
SELFTEST_OPENCLAW_SKILL = ExecStrategy("selftest-openclaw-skill", "OpenClaw skill selftest-oracle (openclaw/run_strategies.py)", max_tokens=768, kind="selftest", harness=2)
SELFTEST_OPENCLAW_AGENT = ExecStrategy("selftest-openclaw-agent", "OpenClaw agent with the skill's text in AGENTS.md (openclaw/run_strategies.py)", max_tokens=768, kind="selftest", harness=2)
# agree-v2 (pre-registered 2026-12-22, A1): reference-free baseline in the style of MBR-exec. Runs every candidate on
# diffref-v2's own gen_inputs and records a digest of each output; it never judges a candidate (verdict None).
# Selection by largest group of identical outputs is computed in verifier.analysis.agreement.
AGREE_V2 = ExecStrategy("agree-v2", DIFFREF_V2_TEMPLATE, max_tokens=1536, kind="agree", harness=2, source="diffref-v2")
# diffref-v2-strict (exploratory, 2026-12-23): diffref-v2's own references, but a list is not equal to a tuple, as in the benchmark.
DIFFREF_V2_STRICT = ExecStrategy("diffref-v2-strict", DIFFREF_V2_TEMPLATE, max_tokens=1536, kind="diffref", harness=3, source="diffref-v2")
# diffref-v2-official (2026-12-23): the verifier's own inputs, but the benchmark's official solution as the reference. This is a test of
# the error model and not a strategy: a real verifier has no official solution.
DIFFREF_V2_OFFICIAL = ExecStrategy("diffref-v2-official", DIFFREF_V2_TEMPLATE, max_tokens=1536, kind="diffref", harness=4, source="diffref-v2")
DIFFREF_V2_OFFICIAL_STRICT = ExecStrategy("diffref-v2-official-strict", DIFFREF_V2_TEMPLATE, max_tokens=1536, kind="diffref", harness=5, source="diffref-v2")
# diffref-v2-example (2026-12-29): the verdicts of diffref-v2, and with a rejection the failing call that has the shortest arguments, so that it can
# be shown to the coder (verifier.harness.repair_chain).
DIFFREF_V2_EXAMPLE = ExecStrategy("diffref-v2-example", DIFFREF_V2_TEMPLATE, max_tokens=1536, kind="diffref", harness=6, source="diffref-v2")
# diffref-v2-contract (2026-12-30): a check of the labels and not a strategy. The verifier's own inputs, the official solution as the reference, and
# only inputs that the benchmark's contract calls valid; a program labelled correct that differs there is wrong by the benchmark's own standard.
DIFFREF_V2_CONTRACT = ExecStrategy("diffref-v2-contract", DIFFREF_V2_TEMPLATE, max_tokens=1536, kind="diffref", harness=7, source="diffref-v2")
EXEC_STRATEGIES = {s.name: s for s in (SELFTEST, DIFFREF, SELFTEST_V2, DIFFREF_V2, DIFFREF_PERF, DIFFREF_V2_LONG, DIFFREF_NEMOIR,
                                       DIFFREF_OPENCLAW, DIFFREF_OPENCLAW_SKILL, DIFFREF_OPENCLAW_AGENT, SELFTEST_OPENCLAW_SKILL, SELFTEST_OPENCLAW_AGENT, AGREE_V2, DIFFREF_V2_STRICT, DIFFREF_V2_OFFICIAL,
                                       DIFFREF_V2_OFFICIAL_STRICT, DIFFREF_V2_EXAMPLE, DIFFREF_V2_CONTRACT)}


def problem_imports(prompt: str) -> str:
    """Top-level import statements of the problem statement (e.g. `from typing
    import List`), which the specification itself relies on."""
    import ast
    try:
        tree = ast.parse(prompt)
    except SyntaxError:
        return ""
    return "\n".join(ast.unparse(n) for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)))

# ------------------------------------------------------------ sandbox scripts
# The script runs inside the sandbox. Candidate/artefact stdout goes to
# /dev/null; the result is written to a duplicate of the original stdout fd,
# prefixed with a per-run nonce so untrusted code cannot forge it.

_PRELUDE = r'''
import ast, copy, json, math, os, signal, sys
_NONCE = __NONCE__
_OUT = os.dup(1)
_null = os.open(os.devnull, os.O_WRONLY)
os.dup2(_null, 1); os.dup2(_null, 2)
class _Timeout(Exception):
    pass
def _on_alarm(signum, frame):
    raise _Timeout()
signal.signal(signal.SIGALRM, _on_alarm)
def _limited(fn, *args, limit=2.0):
    signal.setitimer(signal.ITIMER_REAL, limit)
    try:
        return fn(*args)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
def _emit(d):
    os.write(_OUT, ("\n" + _NONCE + json.dumps(d) + "\n").encode())
    os._exit(0)
def _err(e):
    return type(e).__name__
_SOL = __SOL__
_ART = __ART__
_ENTRY = __ENTRY__
_IMPORTS = __IMPORTS__
'''

_SELFTEST_BODY = r'''
try:
    _tree = ast.parse(_ART)
except SyntaxError:
    _emit({"status": "artefact_invalid", "why": "syntax"})
_asserts = [n for n in _tree.body if isinstance(n, ast.Assert)][:20]
if not _asserts:
    _emit({"status": "artefact_invalid", "why": "no asserts"})
_ns = {"__name__": "candidate"}
try:
    _limited(exec, compile(_SOL, "candidate", "exec"), _ns, limit=5.0)
except BaseException as e:
    _emit({"status": "candidate_error", "error": _err(e)})
for _n in _tree.body:  # imports/helpers the tests rely on; never redefine the entry point
    if isinstance(_n, ast.Assert):
        continue
    if isinstance(_n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and _n.name == _ENTRY:
        continue
    try:
        _limited(exec, compile(ast.Module([_n], []), "tests", "exec"), _ns, limit=2.0)
    except BaseException:
        pass
_out = []
for _a in _asserts:
    _code = compile(ast.Module([_a], []), "tests", "exec")
    try:
        _limited(exec, _code, _ns, limit=2.0)
        _out.append("pass")
    except AssertionError:
        _out.append("fail")
    except _Timeout:
        _out.append("timeout")
    except BaseException:
        _out.append("error")
_emit({"status": "ok", "n": len(_out), "passed": _out.count("pass"), "outcomes": _out})
'''

_DIFFREF_BODY = r'''
def _eq(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if isinstance(a, float) or isinstance(b, float):
            if math.isnan(a) and math.isnan(b):
                return True
            return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9)
        return a == b
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_eq(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_eq(a[k], b[k]) for k in a)
    try:
        return bool(a == b)
    except BaseException:
        return False
_rns = {"__name__": "reference"}
try:
    _limited(exec, compile(_ART, "reference", "exec"), _rns, limit=5.0)
    _ref, _gen = _rns["reference"], _rns["gen_inputs"]
    _inputs = list(_limited(_gen, limit=5.0))[:50]
except BaseException as e:
    _emit({"status": "artefact_invalid", "why": _err(e)})
_ns = {"__name__": "candidate"}
try:
    _limited(exec, compile(_SOL, "candidate", "exec"), _ns, limit=5.0)
    _fn = _ns[_ENTRY]
except BaseException as e:
    _emit({"status": "candidate_error", "error": _err(e)})
_valid = _mismatch = _cerr = _ctime = 0
for _args in _inputs:
    if not isinstance(_args, tuple):
        _args = (_args,)
    try:
        _exp = _limited(_ref, *copy.deepcopy(_args), limit=2.0)
    except BaseException:
        continue  # the reference cannot evaluate this input: skip it
    _valid += 1
    try:
        _got = _limited(_fn, *copy.deepcopy(_args), limit=2.0)
    except _Timeout:
        _ctime += 1; _mismatch += 1; continue
    except BaseException:
        _cerr += 1; _mismatch += 1; continue
    if not _eq(_got, _exp):
        _mismatch += 1
if not _valid:
    _emit({"status": "artefact_invalid", "why": "no evaluable input", "n_inputs": len(_inputs)})
_emit({"status": "ok", "n_inputs": len(_inputs), "n_valid": _valid, "mismatches": _mismatch,
       "candidate_errors": _cerr, "candidate_timeouts": _ctime})
'''


# Harness 2 (selftest): the problem's imports are provided; tests = top-level
# asserts (each one test) + top-level functions named test* (each call one test).
_SELFTEST_BODY_V2 = r'''
try:
    _tree = ast.parse(_ART)
except SyntaxError:
    _emit({"status": "artefact_invalid", "why": "syntax"})
_asserts = [n for n in _tree.body if isinstance(n, ast.Assert)]
_tfuncs = [n.name for n in _tree.body
           if isinstance(n, ast.FunctionDef) and n.name.startswith("test") and n.name != _ENTRY]
if not _asserts and not _tfuncs:
    _emit({"status": "artefact_invalid", "why": "no tests"})
_ns = {"__name__": "candidate"}
try:
    exec(_IMPORTS, _ns)
except BaseException:
    pass
try:
    _limited(exec, compile(_SOL, "candidate", "exec"), _ns, limit=5.0)
except BaseException as e:
    _emit({"status": "candidate_error", "error": _err(e)})
for _n in _tree.body:  # imports/helpers/test functions; never redefine the entry point
    if isinstance(_n, ast.Assert):
        continue
    if isinstance(_n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and _n.name == _ENTRY:
        continue
    try:
        _limited(exec, compile(ast.Module([_n], []), "tests", "exec"), _ns, limit=2.0)
    except BaseException:
        pass
def _one(thunk):
    try:
        _limited(thunk, limit=2.0)
        return "pass"
    except AssertionError:
        return "fail"
    except _Timeout:
        return "timeout"
    except BaseException:
        return "error"
_out = []
for _a in _asserts[:20]:
    _code = compile(ast.Module([_a], []), "tests", "exec")
    _out.append(_one(lambda _c=_code: exec(_c, _ns)))
for _name in _tfuncs[:20]:
    _f = _ns.get(_name)
    _out.append(_one(_f) if callable(_f) else "error")
_emit({"status": "ok", "n": len(_out), "passed": _out.count("pass"), "outcomes": _out,
       "n_asserts": min(len(_asserts), 20), "n_test_functions": min(len(_tfuncs), 20)})
'''

# Harness 2 (diffref): identical to harness 1 except that the problem's imports
# are executed in the reference namespace first.
_RNS_LINE = '_rns = {"__name__": "reference"}\n'
assert _DIFFREF_BODY.count(_RNS_LINE) == 1
_DIFFREF_BODY_V2 = _DIFFREF_BODY.replace(
    _RNS_LINE, _RNS_LINE + "try:\n    exec(_IMPORTS, _rns)\nexcept BaseException:\n    pass\n")

_FINAL_EMIT = '''_emit({"status": "ok", "n_inputs": len(_inputs), "n_valid": _valid, "mismatches": _mismatch,
       "candidate_errors": _cerr, "candidate_timeouts": _ctime})'''
assert _DIFFREF_BODY_V2.count(_FINAL_EMIT) == 1
_STRESS = '''_stress = []
try:
    _gs = _rns.get("gen_stress_inputs")
    if callable(_gs):
        _stress = list(_limited(_gs, limit=10.0))[:3]
except BaseException:
    _stress = []
_st_n = _st_to = 0
for _args in _stress:
    if not isinstance(_args, tuple):
        _args = (_args,)
    _st_n += 1
    try:
        _limited(_fn, *copy.deepcopy(_args), limit=__STRESS_LIMIT__)
    except _Timeout:
        _st_to += 1
    except BaseException:
        pass  # a crash on a stress input is ignored: the input itself may be invalid
_emit({"status": "ok", "n_inputs": len(_inputs), "n_valid": _valid, "mismatches": _mismatch,
       "candidate_errors": _cerr, "candidate_timeouts": _ctime,
       "stress_n": _st_n, "stress_timeouts": _st_to})'''.replace("__STRESS_LIMIT__", repr(STRESS_LIMIT_S))
_DIFFPERF_BODY = _DIFFREF_BODY_V2.replace(_FINAL_EMIT, _STRESS)

# agree: same inputs for every candidate (random is seeded before gen_inputs), outputs normalised like _eq
# (numbers to 6 significant digits, list == tuple), then hashed. Errors and timeouts are outputs too.
_GEN_LINES = '''    _ref, _gen = _rns["reference"], _rns["gen_inputs"]
    _inputs = list(_limited(_gen, limit=5.0))[:50]
'''
assert _DIFFREF_BODY_V2.count(_GEN_LINES) == 1 and _DIFFREF_BODY_V2.count("_valid = _mismatch") == 1
_AGREE_BODY = _DIFFREF_BODY_V2[:_DIFFREF_BODY_V2.index("_valid = _mismatch")].replace(
    _GEN_LINES, '''    import random as _random
    _random.seed(0)
    _gen = _rns["gen_inputs"]
    _inputs = list(_limited(_gen, limit=5.0))[:50]
''') + r'''
import hashlib
def _norm(x, d=0):
    if d > 20:
        return "deep"
    if isinstance(x, bool) or x is None:
        return repr(x)
    if isinstance(x, (int, float)):
        try:
            return "n" + (str(int(x)) if x == int(x) else format(x, ".6g"))
        except BaseException:
            return "n" + repr(x)
    if isinstance(x, (list, tuple)):
        return "[" + ",".join(_norm(y, d + 1) for y in x) + "]"
    if isinstance(x, (set, frozenset)):
        return "{" + ",".join(sorted(_norm(y, d + 1) for y in x)) + "}"
    if isinstance(x, dict):
        return "{" + ",".join(sorted(_norm(k, d + 1) + ":" + _norm(v, d + 1) for k, v in x.items())) + "}"
    if isinstance(x, (str, bytes, complex)):
        return repr(x)
    return "obj:" + type(x).__name__
_outs = []
for _args in _inputs:
    if not isinstance(_args, tuple):
        _args = (_args,)
    try:
        _o = _limited(lambda: _norm(_fn(*copy.deepcopy(_args))), limit=2.0)
    except _Timeout:
        _o = "timeout"
    except BaseException as e:
        _o = "error:" + _err(e)
    _outs.append(hashlib.sha256(_o.encode("utf-8", "replace")).hexdigest()[:10])
if not _outs:
    _emit({"status": "artefact_invalid", "why": "no inputs"})
_emit({"status": "ok", "n_inputs": len(_outs), "outputs": _outs})
'''

_LIST_LINE = "        return len(a) == len(b) and all(_eq(x, y) for x, y in zip(a, b))\n"
assert _DIFFREF_BODY_V2.count(_LIST_LINE) == 1
_STRICT_BODY = _DIFFREF_BODY_V2.replace(_LIST_LINE, _LIST_LINE.replace("return ", "return isinstance(a, list) == isinstance(b, list) and "))

# Harness 4: gen_inputs comes from the verifier, the reference is the official solution in a namespace of its own.
_REF_LINE = '    _ref, _gen = _rns["reference"], _rns["gen_inputs"]\n'
assert _DIFFREF_BODY_V2.count(_REF_LINE) == 1
_OFFICIAL_BODY = _DIFFREF_BODY_V2.replace(_REF_LINE, '''    _gen, _ons = _rns["gen_inputs"], {"__name__": "official"}
    _limited(exec, compile(__OFFICIAL__, "official", "exec"), _ons, limit=5.0)
    _ref = _ons[_ENTRY]
''')

_STRICT_LINE = _LIST_LINE.replace("return ", "return isinstance(a, list) == isinstance(b, list) and ")
_OFFICIAL_STRICT_BODY = _OFFICIAL_BODY.replace(_LIST_LINE, _STRICT_LINE)  # harness 5: both changes
assert _OFFICIAL_STRICT_BODY != _OFFICIAL_BODY and _STRICT_LINE in _STRICT_BODY

# Harness 6: harness 2, and the failing call with the shortest arguments is reported. The verdict does not depend on it.
_LOOP_START, _LATE, _CRASH, _WRONG = ("_valid = _mismatch = _cerr = _ctime = 0\n", "        _ctime += 1; _mismatch += 1; continue\n",
                                      "    except BaseException:\n        _cerr += 1; _mismatch += 1; continue\n", "    if not _eq(_got, _exp):\n        _mismatch += 1\n")
assert all(_DIFFREF_BODY_V2.count(x) == 1 for x in (_LOOP_START, _LATE, _CRASH, _WRONG))
def _with_example(body: str) -> str:
    return body.replace(_LOOP_START, r'''_example = None
def _note(args, exp, how, got=""):
    global _example
    try:
        a = _limited(lambda: ", ".join(repr(x) for x in args), limit=2.0)
        e = _limited(repr, exp, limit=2.0)
        g = _limited(repr, got, limit=2.0) if how == "returned" else got
    except BaseException:
        return
    if len(a) <= 400 and len(e) <= 400 and (_example is None or len(a) < len(_example["args"])):
        _example = {"args": a, "expected": e, "how": how, "got": g[:400]}
''' + _LOOP_START).replace(_LATE, _LATE.replace("continue", '_note(_args, _exp, "timeout"); continue')).replace(
    _CRASH, _CRASH.replace("BaseException:", "BaseException as e:").replace("continue", '_note(_args, _exp, "raised", _err(e)); continue')).replace(
    _WRONG, _WRONG.replace("_mismatch += 1", '_mismatch += 1; _note(_args, _exp, "returned", _got)')).replace(
    _FINAL_EMIT, _FINAL_EMIT.replace('"candidate_timeouts": _ctime}', '"candidate_timeouts": _ctime, "example": _example}'))


_EXAMPLE_BODY = _with_example(_DIFFREF_BODY_V2)
assert _EXAMPLE_BODY.count("_note(") == 4 and '"example": _example' in _EXAMPLE_BODY
# Harness 7: harness 4 with an example, for checking labels. The official solution comes with its contract (with_contract), and results are compared by
# EvalPlus's own rules (evalplus.eval._special_oracle and unsafe_execute), which are looser than == for some problems and for numbers.
_SAME = r'''
_SETS = {"similar_elements", "find_char_long", "common_in_nested_lists", "extract_singly", "larg_nnum", "intersection_array", "find_dissimilar", "Diff"}
_SOME = {"check_str", "text_match_three", "text_starta_endb"}
def _near(a, b, tol):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not (isinstance(a, bool) or isinstance(b, bool)):
        return a == b or abs(a - b) <= tol + 1e-7 * abs(b)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_near(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_near(a[k], b[k], tol) for k in a)
    return _eq(a, b)
def _same(args, got, exp):
    tol = max(_ons.get("_ATOL", 0), 1e-6)
    try:
        if _eq(got, exp) or _ENTRY == "are_equivalent" or (_ENTRY == "sum_div" and got == 0):
            return True
        if _ENTRY in _SETS:
            return set(got) == set(exp)
        if _ENTRY in _SOME:
            return (got if isinstance(got, bool) else got is not None) == (exp if isinstance(exp, bool) else exp is not None)
        if _ENTRY == "surface_Area":
            b, h = args
            return abs(got - round(b ** 2 + 2 * b * math.sqrt((b / 2) ** 2 + h ** 2))) <= tol
        if _ENTRY == "digit_distance_nums":
            x, y = map(str, args); n = max(len(x), len(y))
            return got == sum(abs(int(p) - int(q)) for p, q in zip(x.zfill(n), y.zfill(n)))
        if _ENTRY == "find_zero":
            return abs(sum(c * math.pow(got, i) for i, c in enumerate(args[0]))) <= tol
        return _near(got, exp, tol)
    except BaseException:
        return False
'''
_CONTRACT_BODY = _with_example(_OFFICIAL_BODY.replace(_LOOP_START, _SAME + _LOOP_START)).replace("if not _eq(_got, _exp):", "if not _same(_args, _got, _exp):")
assert _CONTRACT_BODY.count("_note(") == 4 and "__OFFICIAL__" in _CONTRACT_BODY and _CONTRACT_BODY.count("_same(") == 2

_BODIES = {("diffref", 7): _CONTRACT_BODY, ("diffref", 6): _EXAMPLE_BODY, ("diffref", 5): _OFFICIAL_STRICT_BODY, ("diffref", 4): _OFFICIAL_BODY, ("diffref", 3): _STRICT_BODY, ("agree", 2): _AGREE_BODY, ("selftest", 1): _SELFTEST_BODY, ("diffref", 1): _DIFFREF_BODY,
           ("selftest", 2): _SELFTEST_BODY_V2, ("diffref", 2): _DIFFREF_BODY_V2,
           ("diffperf", 2): _DIFFPERF_BODY}


def with_contract(problem: dict) -> str:
    """The official solution with the benchmark's validity rule as the first lines of the function: an invalid input raises an exception, and the
    harness skips every input that the reference cannot evaluate. The problem's tolerance for numbers comes along as _ATOL."""
    tail = f"\n_ATOL = {float(problem.get('atol') or 0)!r}\n"
    if "def " + problem["entry_point"] not in problem["canonical_solution"]:  # HumanEval: the solution is only the body
        return problem["prompt"] + problem["contract"] + problem["canonical_solution"] + tail
    lines = problem["canonical_solution"].split("\n")
    i = next(i for i, x in enumerate(lines) if re.match(rf"def {re.escape(problem['entry_point'])}\b", x))
    return "\n".join(lines[:i + 1] + [problem["contract"].strip("\n")] + lines[i + 1:]) + tail


def build_script(kind: str, solution: str, artefact: str, entry_point: str, nonce: str,
                 harness: int = 1, imports: str = "", official: str | None = None) -> str:
    body = _BODIES[(kind, harness)]
    if harness in (4, 5, 7):
        if not official:
            raise ValueError("harnesses 4, 5 and 7 need the official solution")
        body = body.replace("__OFFICIAL__", ascii(official))
    values = {"NONCE": nonce, "SOL": solution, "ART": artefact, "ENTRY": entry_point,
              "IMPORTS": imports if harness >= 2 else ""}
    # single pass, so code that happens to contain a placeholder is not re-substituted. ascii(), not json.dumps: JSON
    # writes an emoji as two \u escapes, which Python reads as two broken characters (runs before 2026-12-23 had this fault)
    prelude = re.sub(r"__(NONCE|SOL|ART|ENTRY|IMPORTS)__",
                     lambda m: ascii(values[m.group(1)]), _PRELUDE)
    return prelude + body


def parse_result(stdout: str, nonce: str) -> dict | None:
    for line in reversed((stdout or "").splitlines()):
        if line.startswith(nonce):
            try:
                return json.loads(line[len(nonce):])
            except ValueError:
                return None
    return None


def decide(kind: str, result: dict | None) -> bool | None:
    """Verdict from one execution result (rules in the module docstring)."""
    if kind == "agree":
        return None  # records outputs only
    if result is None:  # process killed / timed out / no result line
        return False
    status = result.get("status")
    if status == "artefact_invalid":
        return None
    if status == "candidate_error":
        return False
    if kind == "selftest":
        return result["passed"] == result["n"]
    if kind == "diffperf":
        return result["mismatches"] == 0 and result.get("stress_timeouts", 0) == 0
    return result["mismatches"] == 0
