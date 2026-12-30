"""Verification strategies: judge a candidate from the problem statement and
code alone (never the hidden tests), returning a binary verdict.

Runtime-agnostic on purpose: the plan implements strategies as OpenClaw skills
behind a thin adapter, and that adapter should reuse these prompts and parsers.
Implemented so far: (a) "direct", its answer-order control "direct-swapped",
and (b) "reason", with "reason-swapped" for the other order. (e) majority vote is computed from repeated seeds in
verifier.analysis. (c)/(d) execute model-written code and are not implemented
yet.
"""

from verifier.strategies.base import Strategy
from verifier.strategies.judge import (
    DIRECT, DIRECT_SWAPPED, PARSERS, REASON, REASON_SWAPPED, parse_verdict, parse_verdict_v2)

STRATEGIES: dict[str, Strategy] = {s.name: s for s in (DIRECT, DIRECT_SWAPPED, REASON, REASON_SWAPPED)}

__all__ = ["Strategy", "STRATEGIES", "DIRECT", "DIRECT_SWAPPED", "REASON", "REASON_SWAPPED",
           "PARSERS", "parse_verdict", "parse_verdict_v2"]
