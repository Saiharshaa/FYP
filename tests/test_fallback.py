"""Reading when the references do not settle a candidate."""
from verifier.analysis.fallback import READ, REF, one, rules, summary, three, unanimous

T, F, N = True, False, None


def test_one_reference():
    assert [one(T, F), one(F, T), one(N, T), one(N, F)] == [T, F, T, F]


def test_three_references():
    assert three([T, T, F], F) is T and three([F, F, T], T) is F  # a majority decides, whatever reading says
    assert three([T, N, N], F) is T and three([F, N, N], T) is F  # an unusable reference has no vote
    assert three([T, F, N], F) is F and three([T, F, N], T) is T  # split: read
    assert three([N, N, N], T) is T and three([N, N, N], F) is F  # nothing ran: read


def test_unanimous():
    assert unanimous([T, T, N], F) is T and unanimous([T, T, F], F) is F and unanimous([N, N, N], T) is T


def test_rules_against_the_plain_vote():
    label = {("P", "a"): T, ("P", "b"): F, ("Q", "a"): T, ("Q", "b"): F}
    refs = {("P", "a"): (T, N, N), ("P", "b"): (F, N, N), ("Q", "a"): (T, T, T), ("Q", "b"): (F, F, T)}
    v = {k: {(READ, 0): label[k], **{(REF, s): r for s, r in enumerate(rs)}} for k, rs in refs.items()}
    got = {k: [i.verdict for i in x] for k, x in rules(label, v).items()}
    assert got["vote"] == [F, F, T, F]  # one reference that runs cannot win a strict vote of three
    assert got["three"] == [T, F, T, F] and got["one"] == got["reference"] == [T, F, T, F]
    d = summary(label, v)
    assert d["read instead, one"] == 0 and d["rates"]["three"]["mcc"] == 1.0 and d["three minus vote"]["frr"]["diff"] == -0.5
