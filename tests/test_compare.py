from verifier.analysis.compare import paired
from verifier.analysis.metrics import Item


def items(verdict_fn):
    out = []
    for p in range(20):
        for c in range(4):
            correct = c < 2
            out.append(Item(f"P{p}", f"c{c}", correct, verdict_fn(correct)))
    return out


def test_perfect_vs_always_accept():
    perfect, yes = items(lambda ok: ok), items(lambda ok: True)
    r = paired(perfect, yes, n_boot=300)
    assert r["mcc"]["a"] == 1.0 and r["mcc"]["b"] is None or r["mcc"]["b"] == 0.0
    assert r["far"]["diff"] == -1.0 and r["far"]["diff_ci95"] == (-1.0, -1.0)
    assert r["n_problems"] == 20 and r["n_items"] == 80


def test_identical_strategies_zero_difference():
    a = items(lambda ok: ok)
    r = paired(a, list(a), n_boot=200)
    assert r["accuracy"]["diff"] == 0 and r["accuracy"]["diff_ci95"] == (0.0, 0.0)
