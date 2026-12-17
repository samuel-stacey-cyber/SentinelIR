"""Rehearse aggregate reporting with fictional ratings."""
import json
import subprocess
import sys

import pytest

from ctf.evaluation.copies import prepare_batch
from ctf.evaluation.response_summary import describe, summarise


def fixture_batch() -> tuple:
    """
    Build two complete pairs with opposite orders and one incomplete pair.

    Returns:
        tuple: Private operator links and ratings keyed by shuffled code.
    """
    rows = []
    scores = {}
    for index, (pair, case, mode, value) in enumerate([
        ("one", "A", "plain", 0), ("one", "B", "guided", 2),
        ("two", "A", "guided", 1), ("two", "B", "plain", 2),
        ("three", "A", "plain", 1),
    ]):
        key = f"private-{index}"
        rows.append(dict(
            response_id=key,
            pair_id=pair,
            case=case,
            condition=mode,
            answer="Fictional text"
        ))
        scores[key] = dict(
            completeness=dict(
                verification=value,
                conditional_actions=value,
                follow_up=value
            ),
            appropriateness=dict(
                verification=1,
                conditional_actions=1,
                follow_up=1
            )
        )
    _, private = prepare_batch(rows, 17)
    return private, {
        code: scores[key]
        for code, key in private["lookup"].items()
    }


def test_distributions():
    """
    Preserve positive, negative and zero differences.

    Returns:
        None: Checks denominators, direction, median and inclusive IQR.
    """
    result = summarise(*fixture_batch())
    assert result["eligible"] == 2
    assert result["incomplete_pairs"] == 1
    assert result["missing_ratings"] == 0
    delta = result["measures"]["completeness"]["difference"]
    assert delta == dict(n=2, median=1.5, iqr=4.5, frequencies={"-3": 1, "6": 1})
    assert result["measures"]["appropriateness"]["difference"]["frequencies"] == {"0": 2}


def test_missing():
    """
    Separate unavailable scores from absent responses.

    Returns:
        None: Assertions verify empty and singleton summaries.
    """
    private, _ = fixture_batch()
    result = summarise(private, {})
    assert result["missing_ratings"] == 2
    assert result["incomplete_pairs"] == 1
    assert result["eligible"] == 0
    assert describe([])["median"] is None
    assert describe([0])["iqr"] is None


def test_invalid_links():
    """
    Reject unknown ratings and duplicates in the operator mapping.

    Returns:
        None: Both invalid linkage attempts fail.
    """
    private, ratings = fixture_batch()
    with pytest.raises(ValueError, match="Unknown"):
        summarise(private, {"unknown": {}})
    private["pairs"]["one"]["A"] = private["pairs"]["one"]["B"]
    with pytest.raises(ValueError, match="links"):
        summarise(private, ratings)


def test_summary_cli(
        tmp_path
) -> None:
    """
    Verify the public command prints only aggregate data.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Output matches the helper and contains no fictional identifiers.
    """
    private, ratings = fixture_batch()
    operator = tmp_path / "operator.json"
    saved = tmp_path / "ratings.json"
    operator.write_text(json.dumps(private))
    saved.write_text(json.dumps(ratings))
    cmd = [
        sys.executable,
        "-m",
        "ctf.evaluation.response_summary",
        str(operator),
        str(saved)
    ]
    raw = subprocess.check_output(cmd)
    assert json.loads(raw) == summarise(private, ratings)
    assert b"private-" not in raw
    assert b"R000" not in raw
