"""Check per-episode results and changes between replay windows."""
import json

import pytest

from ctf.evaluation.batch import load_runs
from ctf.evaluation.paired import score_window
from ctf.evaluation.window_changes import window_changes
from ctf.tests.batch_samples import manifest, sample


def test_windows(
        tmp_path
):
    """
    Check pooled ratios with one longer positive and one benign contradiction.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check pooled scores and paired outcomes at both windows.
    """
    sample(tmp_path)
    sample(tmp_path, "two", end=10, scenario="benign_burst")
    runs = load_runs(tmp_path, manifest(tmp_path, "one", "two"))
    short = score_window(runs, 10)
    long = score_window(runs, 20)
    assert short["eligible"] == long["eligible"] == 2
    assert short["pooled"]["access_only"]["FP"] == 1
    assert short["pooled"]["combined"]["precision"] is None
    assert short["pooled"]["combined"]["FN"] == 1
    assert long["pooled"]["access_only"]["precision"] == 0.5
    assert long["pooled"]["combined"]["precision"] == 1
    assert long["pooled"]["combined"]["recall"] == 1
    assert long["paired"]["benign"]["combined_only_correct"] == 1


def test_fallback(
        tmp_path
):
    """
    Keep the raw diagnostic when one fallback episode is excluded.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions distinguish raw fallback counts from eligible episodes.
    """
    sample(tmp_path, missing=True)
    path = sample(tmp_path, "two", missing=True)
    label = json.loads(path.read_bytes())
    label["verification_status"] = "unverified"
    path.write_text(json.dumps(label))
    runs = load_runs(tmp_path, manifest(tmp_path, "one", "two"))
    result = score_window(runs, 20)
    assert result["issues"]["combined"]["fallbacks"] == 2
    assert result["eligible_fallback_episodes"] == 1
    assert result["eligible"] == 1
    assert result["excluded"][0]["reasons"] == ["unverified"]


def test_episode_rows(
        tmp_path
):
    """
    Separate suppressed, fallback, absent and excluded cases.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check each eligbile outcome and evidence count.
    """
    sample(tmp_path, "one", end=10, scenario="benign_burst")
    sample(tmp_path, "two", end=10, missing=True)
    sample(tmp_path, "three", end=11)
    sample(tmp_path, "four", end=10, scenario="below_threshold")
    path = manifest(tmp_path, "one", "two", "three", "four")
    runs = load_runs(tmp_path, path)
    result = score_window(runs, 10)
    rows = result["episodes"]
    assert len(rows) == result["eligible"] == 3
    assert [row["key"][0] for row in rows] == ["one", "two", "three"]
    assert [row["combined"] for row in rows] == ["TN", "TP", "FN"]
    assert [row["access_only"] for row in rows] == ["FP", "TP", "FN"]
    assert [row["contradicted"] for row in rows] == [1, 0, 0]
    assert [row["unavailable"] for row in rows] == [0, 1, 0]
    assert score_window(runs, 20)["episodes"][2]["confirmed"] == 1


def test_changes(
    tmp_path
):
    """
    Track gained detections and new benign alerts despite reordered rows.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check exact transitions and reject changed membership.
    """
    sample(tmp_path, "one", end=11)
    sample(tmp_path, "two", end=11, scenario="benign_burst")
    sample(tmp_path, "three", end=10, missing=True)
    runs = load_runs(tmp_path, manifest(tmp_path, "one", "two", "three"))
    short = score_window(runs, 10)
    long = score_window(runs, 20)
    long["episodes"].reverse()
    result = window_changes(short, long)
    assert result["transitions"] == {
        "access_only": {"FN_to_TP": 1, "TN_to_FP": 1, "TP_to_TP": 1},
        "combined": {"FN_to_TP": 1, "TN_to_TN": 1, "TP_to_TP": 1},
    }
    long["episodes"][0]["key"] = ["other", "e"]
    with pytest.raises(ValueError, match="Eligible episodes differ"):
        window_changes(short, long)


def test_duplicate_keys(
    tmp_path
):
    """
    Reject duplicates even when the supplied eligible total appears correct.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: The comparison must reject repeated episode keys.
    """
    sample(tmp_path)
    runs = load_runs(tmp_path, manifest(tmp_path, "one"))
    short = score_window(runs, 10)
    long = score_window(runs, 20)
    long["episodes"].append(long["episodes"][0])
    with pytest.raises(ValueError, match="Duplicate"):
        window_changes(short, long)
