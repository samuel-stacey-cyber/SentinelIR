"""Check that repeated assessor codes cannot silently mix different sheets."""
import json
import subprocess
import sys

import pytest

from ctf.evaluation.copies import prepare_batch
from ctf.evaluation.linked_scores import linked_summary, read_batch


def export_fixture(
    root,
    text="First"
):
    """
    Save a disposable paired example with predictable codes.

    Args:
        root (Path): New batch root.
        text (str): First fictional answer.

    Returns:
        dict: Empty rating return linked to this export.
    """
    rows = [
        dict(response_id="a", pair_id="p", case="A", condition="plain", answer=text),
        dict(response_id="b", pair_id="p", case="B", condition="guided", answer="Next"),
    ]
    copies, links = prepare_batch(rows, 17)
    for name, data in (("assessor", copies), ("operator", links)):
        path = root / name
        path.mkdir(parents=True)
        (path / "batch.json").write_text(json.dumps(data))
    _, slots, digest = read_batch(root)
    return dict(batch_sha256=digest, ratings=slots)


def test_wrong_batch(
    tmp_path
):
    """
    Reject a second export with identical codes but different text.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: The original digest cannot validate a changed batch.
    """
    first = export_fixture(tmp_path / "one")
    second = export_fixture(tmp_path / "two", "Different")
    assert first["ratings"] == second["ratings"]
    with pytest.raises(ValueError, match="Wrong batch"):
        linked_summary(tmp_path / "two", first)


def test_null_and_zero(
    tmp_path
):
    """
    Distinguish an absent assessment from an explicit all-zero rating.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Checks eligibility and rejection of a removed slot.
    """
    sheet = export_fixture(tmp_path)
    assert linked_summary(tmp_path, sheet)["missing_ratings"] == 1
    zero = dict(verification=0, conditional_actions=0, follow_up=0)
    for key in sheet["ratings"]:
        sheet["ratings"][key] = dict(completeness=zero, appropriateness=zero)
    assert linked_summary(tmp_path, sheet)["eligible"] == 1
    sheet["ratings"].popitem()
    with pytest.raises(ValueError, match="slots"):
        linked_summary(tmp_path, sheet)


def test_return_cli(
    tmp_path
):
    """
    Check exclusive output and a complete command round trip.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check the template, aggregate and error status.
    """
    expected = export_fixture(tmp_path)
    path = tmp_path / "return.json"
    cmd = [sys.executable, "-m", "ctf.evaluation.linked_scores", str(tmp_path)]
    subprocess.run(cmd + ["--create", str(path)], check=True)
    assert json.loads(path.read_bytes()) == expected
    assert subprocess.run(cmd + ["--create", str(path)], capture_output=True).returncode == 2
    report = json.loads(subprocess.check_output(cmd + ["--check", str(path)]))
    assert report["missing_ratings"] == 1
