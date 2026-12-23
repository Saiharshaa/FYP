"""The repair loop with the corrected verdicts (emoji fault, lab notebook 2026-12-23). No model is called.

    python scripts/loop/rejudge.py      # results/loop/state.json as first run is kept as state.before-emoji-fix.json

Every answer in the logged histories is judged again from the corrected logs. An answer that is now accepted ends its history there,
because the loop would have stopped. If a verdict went the other way the loop would need new repairs, so the script stops with an error.
"""
import json
import shutil

import loop

OLD = loop.STATE.with_name("state.before-emoji-fix.json")


def main():
    if not OLD.exists():
        shutil.copy(loop.STATE, OLD)
    state, cache, changed = json.loads(OLD.read_text()), {}, []
    for cond, problems in state.items():
        for pid, hist in problems.items():
            for i, h in enumerate(hist):
                run = h["corpus_run"]
                if run not in cache:
                    cache[run] = (loop.corpus_rows(run), {v: loop.verdicts(f"verify-{run}-{v}") for v in ("x7b", "xopus")})
                rows, vds = cache[run]
                now = loop.judge(cond, rows[pid, h["cid"]], vds)
                if now != h["accepted"]:
                    assert now, f"{cond} {pid}: now rejected, the loop would have asked for another repair"
                    changed.append((cond, pid, i, f"{len(hist) - i - 1} later answers dropped"))
                    h["accepted"] = True
                    del hist[i + 1:]
                    break
    loop.STATE.write_text(json.dumps(state, indent=1))
    print(changed or "nothing changed")


if __name__ == "__main__":
    main()
