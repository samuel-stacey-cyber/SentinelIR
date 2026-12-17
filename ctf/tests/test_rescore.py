"""Check selection and disagreement reporting on fictional pairs."""
from datetime import date
from copy import deepcopy

import pytest

from ctf.evaluation.rescore import differences, reconcile, select_pairs


@pytest.mark.parametrize("size,count", [(0, 0), (1, 1), (4, 1), (5, 2), (20, 5)])
def test_selection(
    size,
    count
):
    """
    Verify rounding and exclusion before sampling.

    Args:
        size (int): Number of complete fictional pairs.
        count (int): Expected sample size after rounding upwards.

    Returns:
        None: Assertions check membership, completeness and reproducibility.
    """
    pairs = {str(i): {"A": f"a{i}", "B": f"b{i}"} for i in range(size)}
    pairs["partial"] = {"A": "extra"}
    result = select_pairs(pairs, 17)
    assert result == select_pairs(dict(reversed(list(pairs.items()))), 17)
    assert result["incomplete"] == ["partial"]
    assert len(result["selected"]) == count
    for key, cases in result["selected"].items():
        assert set(cases) == {"A", "B"}
        assert cases == pairs[key]


def test_duplicate():
    """
    Reject reuse of one response across two cases.

    Returns:
        None: Selection fails before sampling.
    """
    with pytest.raises(ValueError):
        select_pairs({"one": {"A": "same", "B": "same"}}, 17)


def test_offsetting_changes():
    """
    Detect disagreements even when the total stays unchanged.

    Returns:
        None: Assertions check both changes and preserve the first assessment.
    """
    row = dict(verification=2, conditional_actions=1, follow_up=0)
    original = dict(completeness=row.copy(), appropriateness=row.copy())
    repeat = deepcopy(original)
    repeat["appropriateness"].update(verification=1, follow_up=1)
    assert differences(original, original) == []
    assert differences(original, repeat) == [
        dict(measure="appropriateness", criterion="verification", initial=2, repeat=1),
        dict(measure="appropriateness", criterion="follow_up", initial=0, repeat=1),
    ]
    assert original["appropriateness"] == row


def review_inputs():
    """
    Build one selected fictional pair with a single changed criterion.

    Returns:
        tuple: Selection, initial ratings and separate repeat ratings.
    """
    row = dict(verification=1, conditional_actions=1, follow_up=1)
    scores = dict(completeness=row.copy(), appropriateness=row.copy())
    initial = {"a": scores, "b": deepcopy(scores)}
    repeat = deepcopy(initial)
    repeat["a"]["appropriateness"]["follow_up"] = 2
    return {"p": {"A": "a", "B": "b"}}, initial, repeat


@pytest.mark.parametrize("method,day", [("delayed_self", 8), ("second_assessor", 1)])
def test_review(
    method,
    day
):
    """
    Include unchanged responses and distinguish the two review methods.

    Args:
        method (str): Development review procedure.
        day (int): Earliest valid January date for this example.

    Returns:
        None: Both responses count and exactly one has a change.
    """
    data = review_inputs()
    result = reconcile(*data, method, date(2027, 1, 1), date(2027, 1, day))
    assert result["checked"] == 2
    assert result["changed"] == 1
    assert result["changes"]["b"] == []
    assert result["changes"]["a"][0]["criterion"] == "follow_up"


def test_early_or_incomplete():
    """
    Reject a six-day delay and a missing second response.

    Returns:
        None: Both invalid review attempts must fail.
    """
    data = review_inputs()
    with pytest.raises(ValueError, match="too early"):
        reconcile(*data, "delayed_self", date(2027, 1, 1), date(2027, 1, 7))
    del data[2]["b"]
    with pytest.raises(ValueError, match="coverage"):
        reconcile(*data, "delayed_self", date(2027, 1, 1), date(2027, 1, 8))
