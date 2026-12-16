"""Reconcile the fictional calibration examples with the scoring helper."""
import pytest

from ctf.evaluation.scoring import CRITERIA, score_plan


@pytest.mark.parametrize("example,coverage,quality,expected", [
    ("copied", (0, 0, 0), (0, 0, 0), (0, 0)),
    ("partial", (1, 1, 1), (1, 1, 1), (3, 3)),
    ("justified", (2, 2, 2), (2, 2, 2), (6, 6)),
    ("incorrect", (2, 2, 2), (2, 0, 2), (6, 4)),
])
def test_anchor_totals(
    example,
    coverage,
    quality,
    expected
):
    """
    Reconcile human-assigned example ratings with separate expected totals.

    Args:
        example (str): Name of the fictional calibration response.
        coverage (tuple): Completeness ratings in criterion order.
        quality (tuple): Appropriateness ratings in criterion order.
        expected (tuple): Hand-calculated totals for both measures.

    Returns:
        None: Assertions check the criterion order and both totals.
    """
    assert CRITERIA == ("verification", "conditional_actions", "follow_up")
    scores = score_plan({
        "completeness": dict(zip(CRITERIA, coverage, strict=True)),
        "appropriateness": dict(zip(CRITERIA, quality, strict=True)),
    })
    actual = scores["completeness"]["total"], scores["appropriateness"]["total"]
    assert actual == expected, example
