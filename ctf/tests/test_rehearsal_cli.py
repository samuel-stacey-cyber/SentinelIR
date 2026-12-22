"""Verify development CLI output, selection rejection and audit failures."""
import json
import subprocess
import sys

import pytest

from ctf.evaluation.audit_report import audit
from ctf.tests.batch_samples import manifest, sample


def test_cli(
    tmp_path
):
    """
    Require identical output and a clean rejection of a formal selection.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check repeatable output and rejection of formal inputs.
    """
    sample(tmp_path)
    path = manifest(tmp_path, "one")
    cmd = [
        sys.executable,
        "-m",
        "ctf.evaluation.rehearse",
        str(tmp_path),
        str(path)
    ]
    first = subprocess.check_output(cmd)
    assert first == subprocess.check_output(cmd)
    result = json.loads(first)
    assert result["changes"]["transitions"]["combined"] == {"FN_to_TP": 1}
    assert len(result["sha256"]) == 4
    assert [
        row["window_seconds"]
        for row in result["windows"]
    ] == [10, 20]
    assert b"reader" not in first
    assert str(tmp_path).encode() not in first
    path.write_text(json.dumps(dict(
        partition="formal",
        runs=["one"]))
    )
    failed = subprocess.run(cmd, capture_output=True)
    assert failed.returncode == 2
    assert not failed.stdout
    assert b"development partition" in failed.stderr


def rehearsal_fixture(
        tmp_path
) -> dict:
    """
    Rehearse a mixture of positive, benign, fallback and excluded rows.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        dict: Saved command output decoded as JSON.
    """
    sample(tmp_path, "one", end=11)
    sample(tmp_path, "two", end=10, scenario="benign_burst")
    sample(tmp_path, "three", end=10, missing=True)
    sample(tmp_path, "four", end=10, scenario="below_threshold")
    path = manifest(tmp_path, "one", "two", "three", "four")
    cmd = [
        sys.executable,
        "-m",
        "ctf.evaluation.rehearse",
        str(tmp_path),
        str(path)
    ]
    return json.loads(subprocess.check_output(cmd))


def test_audit_cli(
    tmp_path
):
    """
    Check both coverage denominators through the command.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions verify the aggregate and excluded population.
    """
    path = tmp_path / "report.json"
    path.write_text(json.dumps(rehearsal_fixture(tmp_path)))
    cmd = [
        sys.executable,
        "-m",
        "ctf.evaluation.audit_report",
        str(path)
    ]
    short, long = json.loads(subprocess.check_output(cmd))
    assert short["confirmation_fraction"] == 0
    assert long["confirmation_fraction"] == pytest.approx(1 / 3)
    for row in (short, long):
        assert row["eligible"] == 3
        assert row["excluded"] == 1
        assert row["fallback_episodes"] == 1


@pytest.mark.parametrize("fault", ["pool", "group", "fallback", "transition", "duplicate"])
def test_bad_report(
    tmp_path,
    fault
):
    """
    Reject a changed report even when the JSON remains readable.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.
        fault (str): One deliberate inconsistency in a disposable report.

    Returns:
        None: The audit rejects each corrupted summary.
    """
    report = rehearsal_fixture(tmp_path)
    short = report["windows"][0]
    if fault == "pool":
        short["pooled"]["combined"]["TP"] += 1
    elif fault == "group":
        short["scenarios"]["benign_burst"]["combined"]["TN"] += 1
    elif fault == "fallback":
        short["eligible_fallback_episodes"] = 0
    elif fault == "transition":
        report["changes"]["eligible"] = 99
    else:
        short["episodes"][1]["key"] = short["episodes"][0]["key"]
    with pytest.raises(ValueError):
        audit(report)
