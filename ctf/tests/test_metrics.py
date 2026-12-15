"""Hand-calculated paired development examples."""
import json

import pytest

from app.detection.http_replay import replay
from ctf.dev_capture import capture
from ctf.evaluation.metrics import compare, scores


def example():
    """
    Build eight eligible episodes and two exclusions.

    Returns:
        tuple: Access report, combined report and independent labels.
    """
    access = {"mode": "access_only", "findings": []}
    combined = {"mode": "combined", "findings": []}
    labels = []
    for i in range(10):
        scenario = "positive_case" if i < 4 else "benign_burst"
        labels.append({
            "run_id": "dev", "episode_id": str(i), "request_ids": [str(i)],
            "scenario": "below_threshold" if i == 9 else scenario,
            "actor": "simulated_attacker" if i < 4 or i == 9 else "legitimate_user",
            "verification_status": "unknown" if i == 8 else "verified",
        })
        if i in (3, 7, 9):
            continue
        for report in (access, combined):
            suppress = report is combined and i in (2, 6)
            report["findings"].append({
                "run_id": "dev", "request_ids": [str(i)], "signal": "demo",
                "decision": {"counted_alerts": int(not suppress),
                             "fallback": report is combined and i == 1},
            })
    return access, combined, labels


def test_paired_counts():
    """
    Check totals, ratios, exclusions and paired correctness.

    Returns:
        None: Both modes must score the same eight episodes.
    """
    result = compare(*example())
    assert result["eligible"] == 8
    assert result["pooled"]["access_only"] == dict(
        TP=3, FN=1, FP=3, TN=1, precision=0.5, recall=0.75
    )
    assert result["pooled"]["combined"] == dict(
        TP=2, FN=2, FP=2, TN=2, precision=0.5, recall=0.5
    )
    assert result["scenarios"]["benign_burst"]["combined"]["FP"] == 2
    assert result["scenarios"]["positive_case"]["access_only"]["TP"] == 3
    assert result["issues"]["combined"]["fallbacks"] == 1
    assert [r["reasons"] for r in result["excluded"]] == [
        ["unverified"], ["development_only"]
    ]
    assert result["paired"]["positive"] == dict(
        both_correct=2, both_wrong=1, access_only_correct=1, combined_only_correct=0
    )
    assert result["paired"]["benign"] == dict(
        both_correct=1, both_wrong=2, access_only_correct=0, combined_only_correct=1
    )
    assert sum(sum(row.values()) for row in result["paired"].values()) == 8


def test_exclude_from_both():
    """
    Check ambiguity present in only one mode.

    Returns:
        None: Both denominators lose the same affected episodes.
    """
    a, b, labels = example()
    for report in (a, b):
        report["findings"][2]["request_ids"].append("3")
    result = compare(a, b, labels)
    assert result["eligible"] == 6
    assert result["issues"]["access_only"]["ambiguous"] == 1
    assert result["issues"]["combined"]["ambiguous"] == 0
    assert result["excluded"][0]["reasons"] == ["ambiguous"]


def test_invalid_pair():
    """
    Reject incomparable reports.

    Returns:
        None: Removing a candidate must stop comparison.
    """
    a, b, labels = example()
    b["findings"].pop()
    with pytest.raises(ValueError, match="membership"):
        compare(a, b, labels)


def test_denominators():
    """
    Distinguish undefined metrics from measured zeros.

    Returns:
        None: Assertions cover absent alerts and absent positives.
    """
    assert scores([])["precision"] is None
    assert scores(["TN"])["recall"] is None
    assert scores(["FN"])["recall"] == 0
    assert scores(["FP"])["precision"] == 0


def test_label_independence(
    tmp_path
):
    """
    Replay before, during and after a label-only marker change.

    Args:
        tmp_path (Path): Temporary fixture directory.

    Returns:
        None: Both replay reports must remain identical within each mode.
    """
    capture(tmp_path)
    folder = tmp_path / "inputs"
    path = tmp_path / "evaluation" / "labels.jsonl"
    original = path.read_bytes()
    for auth in (None, folder / "auth.jsonl"):
        path.write_bytes(original)
        access = folder / "access.jsonl"
        first = replay(access, auth, include_decisions=True)
        assert first["findings"]
        rows = [json.loads(line) for line in original.splitlines()]
        rows[0]["marker"] = "EVALUATOR_ONLY_94"
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        assert replay(access, auth, include_decisions=True) == first
        path.unlink()
        assert replay(access, auth, include_decisions=True) == first
        assert "EVALUATOR_ONLY_94" not in json.dumps(first)
