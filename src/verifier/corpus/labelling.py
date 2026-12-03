"""Ground-truth labelling of candidate solutions via EvalPlus (HumanEval+ or MBPP+).

The dataset comes from `[corpus] dataset` in the run config ("humaneval", the
default, or "mbpp"; added 2026-11-30 for the second benchmark).

Thin wrapper over the same functions ``evalplus.evaluate.evaluate`` uses
internally: ``get_human_eval_plus``, ``get_groundtruth`` and
``check_correctness``. evalplus is pinned to commit 6eb1e19 (v0.3.1 plus the
find_zero fix, #241). Calling these directly avoids the CLI's file-based I/O and
its on-disk result cache, while keeping identical pass/fail semantics.

Two properties of EvalPlus matter for interpreting labels:

* ``expected`` outputs are produced by executing each problem's canonical
  solution (``get_groundtruth`` -> ``trusted_exec``). A label therefore means
  "agrees with the canonical solution on the base/plus inputs".
* Per-test time limits are ``max(1.0s, 4 x canonical runtime)``, with the
  canonical runtime measured on the current machine. A test that exceeds its
  limit is reported as ``fail``, not ``timeout`` (``timeout`` only when the
  whole worker hangs). ``verifier.corpus.categorise`` derives the failure type.

The correctness label is the raw evalplus status and is never rewritten.
"""

from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from importlib.metadata import distribution, version

from evalplus.data import (get_human_eval_plus, get_human_eval_plus_hash, get_mbpp_plus,
                           get_mbpp_plus_hash)
from evalplus.data.humaneval import HUMANEVAL_PLUS_VERSION
from evalplus.data.mbpp import MBPP_PLUS_VERSION
from evalplus.eval import PASS
from evalplus.eval._special_oracle import MBPP_OUTPUT_NOT_NONE_TASKS
from evalplus.evaluate import check_correctness, get_groundtruth

# name -> (loader, hash fn, version, display name, tasks whose output is only
# checked for not-None; mirrors evalplus.evaluate.evaluate)
DATASETS = {
    "humaneval": (get_human_eval_plus, get_human_eval_plus_hash, HUMANEVAL_PLUS_VERSION,
                  "HumanEvalPlus", []),
    "mbpp": (get_mbpp_plus, get_mbpp_plus_hash, MBPP_PLUS_VERSION, "MbppPlus",
             MBPP_OUTPUT_NOT_NONE_TASKS),
}


LCB = "lcb"  # LiveCodeBench post-cutoff subset (verifier.corpus.lcb); not an evalplus dataset


def current_dataset(dataset: str | None = None) -> str:
    """Explicit name, else `[corpus] dataset` from the run config, else humaneval."""
    if dataset is None:
        from verifier.config import load_config
        dataset = load_config().get("corpus", {}).get("dataset", "humaneval")
    if dataset not in DATASETS and dataset != LCB:
        raise ValueError(f"unknown dataset {dataset!r}; choose one of {sorted([*DATASETS, LCB])}")
    return dataset


def _lcb_cfg() -> dict:
    from verifier.config import load_config
    return load_config().get("lcb", {})


@dataclass(frozen=True)
class Label:
    task_id: str
    base_status: str  # raw evalplus status: "pass" | "fail" | "timeout"
    plus_status: str
    n_base_passed: int  # tests passed before stopping (all, if fast_check=False)
    n_plus_passed: int
    failing_suite: str | None = None  # "base" | "plus": where the first failure is
    failing_index: int | None = None  # index into that suite's inputs
    # Derived by categorise(); never feeds back into `correct`.
    failure_category: str | None = None
    rerun: dict | None = None

    @property
    def correct(self) -> bool:
        """Ground truth: correct iff it passes both base and plus suites."""
        return self.base_status == PASS and self.plus_status == PASS


def require_posix() -> None:
    # evalplus's reliability_guard imports `resource` and uses SIGALRM. On
    # Windows it raises inside the worker before the result is recorded, so
    # every candidate is silently reported as "timeout". Refuse instead.
    if os.name != "posix":
        raise RuntimeError(
            "EvalPlus execution needs a POSIX host (resource, SIGALRM); "
            "run under Linux/WSL2, not native Windows."
        )


def load_problems(exclude: list[str] | tuple[str, ...] = (),
                  dataset: str | None = None) -> dict[str, dict]:
    """Benchmark problems, minus any excluded task_ids (see [corpus] exclude)."""
    dataset = current_dataset(dataset)
    if dataset == LCB:
        from verifier.corpus.lcb import load_subset
        problems = load_subset(_lcb_cfg())
    else:
        problems = DATASETS[dataset][0]()
    unknown = set(exclude) - problems.keys()
    if unknown:
        raise ValueError(f"excluded task_ids not in dataset: {sorted(unknown)}")
    return {t: p for t, p in problems.items() if t not in set(exclude)}


def evalplus_info() -> dict[str, str | None]:
    info = json.loads(distribution("evalplus").read_text("direct_url.json") or "{}")
    return {"version": version("evalplus"),
            "commit": info.get("vcs_info", {}).get("commit_id")}


def dataset_info(dataset: str | None = None) -> dict[str, str]:
    # md5 of the cached jsonl. evalplus writes it in text mode, so a Windows
    # cache (CRLF) hashes differently from Linux; the Linux value is canonical.
    dataset = current_dataset(dataset)
    if dataset == LCB:
        from verifier.corpus.lcb import subset_info
        return subset_info(_lcb_cfg())
    _, hash_fn, ver, name, _ = DATASETS[dataset]
    return {"dataset": name, "version": ver, "md5": hash_fn()}


def load_expected(problems: dict[str, dict], dataset: str | None = None) -> dict[str, dict]:
    # Cached by evalplus under its user cache dir, keyed by the hash of the FULL
    # dataset, so always compute on the full set and then subset.
    dataset = current_dataset(dataset)
    if dataset == LCB:  # tests carry their own expected outputs
        return {t: {} for t in problems}
    loader, hash_fn, _, _, not_none = DATASETS[dataset]
    full = get_groundtruth(loader(), hash_fn(), not_none)
    return {t: full[t] for t in problems}


def _first_failure(details: list[bool]) -> int:
    # fast_check stops at the first failing test, recording it as False; if the
    # worker hung or crashed before recording, the failure is the next index.
    return details.index(False) if False in details else len(details)


def label_solution(problem: dict, solution: str, expected: dict,
                   fast_check: bool = True, dataset: str = "humaneval") -> Label:
    """Label one complete solution (prompt + body) against base and plus tests."""
    require_posix()
    r = check_correctness(dataset, 0, problem, solution, expected,
                          base_only=False, fast_check=fast_check)
    (b_stat, b_det), (p_stat, p_det) = r["base"], r["plus"]
    b_det, p_det = list(b_det), list(p_det)
    suite = index = None
    if b_stat != PASS:
        suite, index = "base", _first_failure(b_det)
    elif p_stat != PASS:
        suite, index = "plus", _first_failure(p_det)
    return Label(problem["task_id"], b_stat, p_stat, int(sum(b_det)), int(sum(p_det)),
                 suite, index)


def label_many(items: list[tuple[str, str]], problems: dict[str, dict],
               expected: dict[str, dict], workers: int | None = None,
               fast_check: bool = True, dataset: str | None = None) -> list[Label]:
    """Label (task_id, solution) pairs in parallel; output order matches input."""
    require_posix()
    dataset = current_dataset(dataset)  # resolved once, on the host
    workers = workers or max(1, (os.cpu_count() or 2) // 2)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(label_solution, problems[t], s, expected[t], fast_check, dataset)
                for t, s in items]
        return [f.result() for f in futs]


def canonical_solution(problem: dict) -> str:
    # Same composition evaluate() uses for "completion"-style samples.
    return problem["prompt"] + problem["canonical_solution"]


def to_dict(label: Label) -> dict:
    return {**asdict(label), "correct": label.correct}
