"""Hand-check episode attribution on fictional records."""
import pytest

from ctf.evaluation.matching import match_episodes


def test_membership():
    """
    Check duplicate collapse, run isolation and uncertain labels.

    Returns:
        None: Assertions verify the episode and diagnostic counts.
    """
    labels = [
        dict(
            run_id=run, episode_id=request,
            request_ids=[request], actor=actor,
            verification_status=status
        )
        for run, request, actor, status in [
            ("one", "a", "legitimate_user", "verified"),
            ("two", "a", "simulated_attacker", "verified"),
            ("one", "b", "simulated_attacker", "verified"),
            ("one", "c", "legitimate_user", "verified"),
            ("one", "d", "legitimate_user", "unknown"),
        ]
    ]
    report = {"findings": [
        dict(
            run_id="one",
            request_ids=ids,
            decision=dict(counted_alerts=1, fallback=index == 0)
        )
        for index, ids in enumerate([["a"], ["a"], ["b", "c"], ["z"], ["d"]])
    ]}
    result = match_episodes(report, labels)
    assert result["episodes"] == {
        ("one", "a"): "FP", ("two", "a"): "FN",
        ("one", "b"): "ambiguous", ("one", "c"): "ambiguous",
        ("one", "d"): "unverified",
    }
    assert result["issues"] == {
        "duplicates": 1, "ambiguous": 1, "unmatched": 1, "fallbacks": 1
    }


@pytest.mark.parametrize("ids,count,expected", [
    (["a"], 1, "TP"),
    (["a"], 0, "FN"),
    (["a", "unknown"], 1, "ambiguous"),
])
def test_partial_coverage(
    ids,
    count,
    expected
):
    """
    Check suppression and partial request coverage.

    Args:
        ids (list[str]): Candidate membership.
        count (int): Counted alert value.
        expected (str): Expected episode outcome.

    Returns:
        None: Assertions check attribution and missing decision rejection.
    """
    label = dict(
        run_id="one", episode_id="e", request_ids=["a"],
        actor="simulated_attacker", verification_status="verified"
    )
    finding = dict(run_id="one", request_ids=ids)
    report = {"findings": [finding]}
    with pytest.raises(ValueError):
        match_episodes(report, [label])
    finding["decision"] = dict(counted_alerts=count, fallback=False)
    assert match_episodes(report, [label])["episodes"][("one", "e")] == expected
