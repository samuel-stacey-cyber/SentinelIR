"""
Check candidate policy independently of replay and ground truth.
"""
import pytest

from ctf.evaluation.decision import decide_candidate


@pytest.mark.parametrize("mode,state,count,fallback", [
    ("access_only", None, 1, False),
    ("combined", "confirmed", 1, False),
    ("combined", "contradicted", 0, False),
    ("combined", "unavailable", 1, True),
])
def test_policy(
    mode,
    state,
    count,
    fallback
):
    """
    Verify the decision for one valid candidate.

    Args:
        mode (str): Replay configuration under test.
        state (str | None): Evidence state supplied to the policy.
        count (int): Expected number of counted alerts.
        fallback (bool): Whether a fallback alert is expected.

    Returns:
        None: Assertions check the count, evidence state and fallback.
    """
    decision = decide_candidate(mode, state)
    assert decision.counted_alerts == count
    assert decision.evidence_state == (state or "access_only")
    assert decision.fallback is fallback


@pytest.mark.parametrize("mode,state", [
    ("other", "confirmed"),
    ("access_only", "confirmed"),
    ("combined", None),
    ("combined", "unknown"),
])
def test_invalid_input(
    mode,
    state
):
    """
    Check that invalid mode and state combinations are rejected.

    Args:
        mode (str): Replay configuration under test.
        state (str | None): Evidence state supplied to the policy.

    Returns:
        None: The test expects a ValueError for each invalid combination.
    """
    with pytest.raises(ValueError):
        decide_candidate(mode, state)


@pytest.mark.parametrize("positive,state,expected", [
    (False, None, ("TN", "TN")),
    (False, "contradicted", ("FP", "TN")),
    (False, "confirmed", ("FP", "FP")),
    (True, "confirmed", ("TP", "TP")),
    (True, "unavailable", ("TP", "TP")),
    (True, "contradicted", ("TP", "FN")),
    (True, None, ("FN", "FN")),
])
def test_single_episode(
    positive,
    state,
    expected
):
    """
    Compare both modes against one independently labelled episode.

    Args:
        positive (bool): Independent truth used only for scoring.
        state (str | None): Combined state or None for no candidate.
        expected (tuple[str, str]): Expected outcomes in replay order.

    Returns:
        None: Assertions check paired outcomes and the alert subset rule.
    """
    counts = (0, 0) if state is None else (
        decide_candidate("access_only").counted_alerts,
        decide_candidate("combined", state).counted_alerts,
    )
    assert counts[1] <= counts[0]
    outcomes = ("FN", "TP") if positive else ("TN", "FP")
    assert tuple(outcomes[count] for count in counts) == expected
