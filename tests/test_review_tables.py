from verifier.analysis.review_tables import counts, majority, paired


def test_counts_treats_correct_as_positive():
    c = counts([(True, True), (True, False), (False, True), (False, False), (False, False)])
    assert (c["tp"], c["fn"], c["fp"], c["tn"]) == (1, 1, 1, 2)
    assert c["far"] == 1 / 3 and c["frr"] == 1 / 2


def test_majority_needs_two_of_three_and_all_seeds():
    d = {("p", "a", s): (True, s < 2) for s in range(3)} | {("p", "b", s): (False, s == 0) for s in range(3)}
    assert sorted(majority(d)) == [(False, False), (True, True)]
    del d[("p", "a", 0)]
    assert majority(d) is None


def test_paired_difference_is_reference_minus_reading():
    ref, read = {}, {}
    for i in range(20):
        ref[(f"p{i}", "good", 0)] = read[(f"p{i}", "good", 0)] = (True, True)
        ref[(f"p{i}", "bad", 0)] = (False, False)
        read[(f"p{i}", "bad", 0)] = (False, True)
    r = paired(ref, read)
    assert r["far"]["diff"] == -1 and r["far"]["ci"] == [-1, -1] and r["frr"]["diff"] == 0 and r["mcc"]["reference"] == 1
