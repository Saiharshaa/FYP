import json, textwrap, ast
from verifier.strategies.exec_based import extract_code
arts = {(r["problem_id"], r["seed"]): r for r in map(json.loads, open("results/gen-heldout-mac-xds/log.jsonl"))
        if r["strategy"] == "diffref-v2"}
checks = [json.loads(l) for l in open("results/gen-heldout-mac-xds/artefact_checks.jsonl") if l.strip()]
bad = [c for c in checks if c["strategy"] == "diffref-v2" and (c["result"] or {}).get("why") == "IndentationError"]
fixed = 0
for c in bad:
    code = extract_code(arts[(c["problem_id"], c["seed"])]["response"])
    try:
        ast.parse(textwrap.dedent(code))
        fixed += 1
    except SyntaxError:
        pass
print("IndentationError artefacts:", len(bad), "| parse after dedent:", fixed)
c = bad[0]
print(repr(extract_code(arts[(c["problem_id"], c["seed"])]["response"])[:200]))

import re
FENCE = re.compile(r"^\s*```[A-Za-z0-9_+-]*\s*$")
def clean(code):
    return textwrap.dedent("\n".join(l for l in code.splitlines() if not FENCE.match(l)))
ok2 = 0
for c in bad:
    try:
        ast.parse(clean(extract_code(arts[(c["problem_id"], c["seed"])]["response"]))); ok2 += 1
    except SyntaxError:
        pass
print("parse after stripping stray fence lines + dedent:", ok2, "/", len(bad))
qa = {(r["problem_id"], r["seed"]): r for r in map(json.loads, open("results/gen-heldout-mac-x7b/log.jsonl")) if r["strategy"] == "diffref-v2"}
changed = sum(clean(extract_code(r["response"])) != extract_code(r["response"]) for r in qa.values())
print("Qwen held-out diffref artefacts changed by the cleaning:", changed, "/", len(qa))

print("=" * 30, "RAW RESPONSE")
print(arts[(c["problem_id"], c["seed"])]["response"][:1200])

import collections
fr = collections.Counter(arts[(b["problem_id"], b["seed"])]["finish_reason"] for b in bad)
ot = [arts[(b["problem_id"], b["seed"])]["output_tokens"] for b in bad]
print("finish_reason among IndentationError artefacts:", dict(fr), "| output tokens min/max:", min(ot), max(ot))
allfr = collections.Counter(r["finish_reason"] for r in arts.values())
print("finish_reason across all 369 DeepSeek diffref artefacts:", dict(allfr))
