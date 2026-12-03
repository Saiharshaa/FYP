"""MBPP+ support (second benchmark). Dataset tests need no execution; the
oracle test runs a trusted fixture in the sandbox and is skipped where the
network-namespace sandbox is unavailable (macOS)."""
import pytest

from verifier.config import load_config
from verifier.corpus import labelling
from verifier.corpus.categorise import categorise, rerun_script, special_oracle
from verifier.corpus.labelling import Label


def test_mbpp_config_selects_dataset_and_clears_excludes():
    cfg = load_config("configs/mbpp_local.toml")
    # HumanEval excludes are replaced; the two time-limit-flaky MBPP+ canonicals are excluded
    assert cfg["corpus"]["dataset"] == "mbpp" and cfg["corpus"]["exclude"] == ["Mbpp/255", "Mbpp/392"]
    assert load_config("configs/pilot_local.toml")["corpus"].get("dataset", "humaneval") == "humaneval"


def test_load_problems_per_dataset():
    he = labelling.load_problems(["HumanEval/32"], "humaneval")
    mb = labelling.load_problems([], "mbpp")
    assert len(he) == 163 and len(mb) == 378
    assert all(k.startswith("Mbpp/") for k in mb)
    assert labelling.dataset_info("mbpp")["dataset"] == "MbppPlus"
    assert labelling.dataset_info("humaneval")["dataset"] == "HumanEvalPlus"


def test_unknown_dataset_refused():
    with pytest.raises(ValueError):
        labelling.current_dataset("apps")


def test_special_oracle_families():
    assert special_oracle("mbpp", "similar_elements") == "set_eq"
    assert special_oracle("mbpp", "check_str") == "not_none"
    assert special_oracle("mbpp", "next_smallest_palindrome") is None
    assert special_oracle("humaneval", "similar_elements") is None


def test_rerun_payload_carries_dataset():
    prob = {"entry_point": "similar_elements", "base_input": [[(1, 2), (2, 3)]], "atol": 0}
    script = rerun_script(prob, "x = 1", {"base": [(2,)], "base_time": [0.01]}, "base", 0, 1.0, "mbpp")
    assert "__VERIFIER_RERUN__" in script


def _sandbox():
    from verifier.sandbox import SubprocessSandbox
    try:
        sb = SubprocessSandbox()
        if sb.network_isolation != "namespace":
            pytest.skip("no network-namespace sandbox here")
        return sb
    except Exception as e:  # InsecureNetworkIsolation on macOS
        pytest.skip(f"sandbox unavailable: {type(e).__name__}")


def test_set_eq_reordered_output_is_slow_not_wrong():
    # A failing label whose re-run returns the right SET in another order must be
    # categorised as matching (slow), exactly as evalplus's MBPP oracle accepts it.
    sb = _sandbox()
    prob = {"task_id": "Mbpp/2", "entry_point": "similar_elements",
            "base_input": [[(3, 4, 5, 6), (5, 7, 4, 10)]], "plus_input": [], "atol": 0}
    expected = {"base": [(4, 5)], "base_time": [0.001], "plus": [], "plus_time": []}
    sol = "def similar_elements(a, b):\n    return (5, 4)\n"
    lab = Label("Mbpp/2", "fail", "pass", 0, 0, "base", 0)
    out = categorise(lab, prob, sol, expected, sb, 5, 512, dataset="mbpp")
    assert out.failure_category == "slow" and out.rerun["matches"] is True
    out_he = categorise(lab, prob, sol, expected, sb, 5, 512, dataset="humaneval")
    assert out_he.failure_category == "wrong_output"
