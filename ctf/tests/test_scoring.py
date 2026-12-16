"""Check the arithmetic and structure of synthetic assessor ratings."""
from copy import deepcopy

import pytest

from ctf.evaluation.scoring import score_plan


def example_ratings(
    value=0
):
    """
    Build independent rating rows for a fictional response.

    Args:
        value (int): Initial score for each criterion.

    Returns:
        dict: Fresh rating rows for both measures.
    """
    return {
        measure: {
            "verification": value,
            "conditional_actions": value,
            "follow_up": value,
        }
        for measure in ("completeness", "appropriateness")
    }


@pytest.mark.parametrize("value,expected", [(0, 0), (1, 3), (2, 6)])
def test_totals(
    value,
    expected
):
    """
    Check the lower, middle and upper totals.

    Args:
        value (int): Rating supplied for each criterion.
        expected (int): Expected total for each separate measure.

    Returns:
        None: Assertions verify both totals and prohibit a combined score.
    """
    result = score_plan(example_ratings(value))
    assert set(result) == {"completeness", "appropriateness"}
    assert result["completeness"]["total"] == expected
    assert result["appropriateness"]["total"] == expected


def test_incorrect_action():
    """
    Preserve coverage credit when a fully described action is incorrect.

    Returns:
        None: Assertions verify independent totals and unchanged source ratings.
    """
    ratings = example_ratings(2)
    ratings["appropriateness"]["conditional_actions"] = 0
    ratings["appropriateness"]["follow_up"] = 1
    before = deepcopy(ratings)
    result = score_plan(ratings)
    assert ratings == before
    assert result["completeness"]["total"] == 6
    assert result["appropriateness"]["total"] == 3
    assert result["appropriateness"]["ratings"] == before["appropriateness"]
    ratings["appropriateness"]["verification"] = 0
    assert result["appropriateness"]["ratings"]["verification"] == 2


@pytest.mark.parametrize("value", [True, False, None, "2", 1.0, -1, 3])
def test_invalid_rating(
    value
):
    """
    Reject malformed values without coercing missing ratings to zero.

    Args:
        value (object): Invalid value substituted for one follow-up rating.

    Returns:
        None: The error must identify the affected measure and criterion.
    """
    ratings = example_ratings()
    ratings["completeness"]["follow_up"] = value
    with pytest.raises(ValueError, match=r"completeness\.follow_up"):
        score_plan(ratings)


@pytest.mark.parametrize("fault", ["missing_measure", "missing_item", "extra", "metadata"])
def test_shape(
    fault
):
    """
    Reject incomplete rating rows and unexpected metadata.

    Args:
        fault (str): Structural change applied to the example.

    Returns:
        None: Each malformed record must raise ValueError.
    """
    ratings = example_ratings()
    if fault == "missing_measure":
        del ratings["appropriateness"]
    elif fault == "missing_item":
        del ratings["completeness"]["verification"]
    elif fault == "extra":
        ratings["appropriateness"]["penalty"] = 1
    else:
        ratings["condition"] = "guided"
    with pytest.raises(ValueError):
        score_plan(ratings)
