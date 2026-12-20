"""Check fictional timing examples and refusal paths."""
import json
import subprocess
import sys

import pytest

from ctf.evaluation.timing import timing_summary


def rehearsal():
    """
    Build a worked session with one decline and a five-minute pause.

    Returns:
        dict: Ordered fictional intervals in seconds.
    """
    rows = [
        ("setup", 0, 300, "completed"),
        ("reservation", 300, 900, "completed"),
        ("first_plan", 900, 2700, "completed"),
        ("second_plan", 3000, 4800, "completed"),
        ("feedback", 4800, 4800, "declined"),
        ("debrief", 4800, 5100, "completed"),
    ]
    return dict(stopped=False, intervals=[
        dict(phase=name, start=start, end=end, status=status)
        for name, start, end, status in rows
    ])


def test_complete():
    """
    Reconcile active time and elapsed time with a declined questionnaire.

    Returns:
        None: Assertions check both totals and the retained debrief.
    """
    result = timing_summary(rehearsal())
    assert result["elapsed"] == 5100
    assert result["active"] == 4800
    assert result["gaps"] == 300
    assert result["durations"]["feedback"] == 0
    assert result["durations"]["debrief"] == 300
    assert result["outstanding"] == []


def test_stopped():
    """
    Keep interrupted sessions distinguishable from completed ones.

    Returns:
        None: The remaining stages are listed without invented durations.
    """
    data = rehearsal()
    data["intervals"] = data["intervals"][:2]
    with pytest.raises(ValueError, match="Incomplete"):
        timing_summary(data)
    data["stopped"] = True
    result = timing_summary(data)
    assert result["stopped"]
    assert result["outstanding"] == ["first_plan", "second_plan", "feedback", "debrief"]
    assert result["elapsed"] == 900


@pytest.mark.parametrize("index,change", [
    (0, dict(start=True)), (0, dict(start=-1)), (1, dict(end=200)),
    (2, dict(status="declined")), (3, dict(start=2600)), (4, dict(end=4900)),
    (5, dict(phase="feedback")), (5, dict(status="unknown")), (5, dict(code="x")),
])
def test_bad_intervals(
    index,
    change
):
    """
    Reject malformed timing rows before reporting totals.

    Args:
        index (int): Position of the row to modify.
        change (dict): Deliberate fault applied to one interval.

    Returns:
        None: Invalid data raises ValueError.
    """
    data = rehearsal()
    data["intervals"][index].update(change)
    with pytest.raises(ValueError):
        timing_summary(data)


def test_command(
    tmp_path
):
    """
    Compare the command and helper on identical inputs.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Checks deterministic output and clean rejection.
    """
    path = tmp_path / "timing.json"
    path.write_text(json.dumps(rehearsal()))
    cmd = [sys.executable, "-m", "ctf.evaluation.timing", str(path)]
    assert json.loads(subprocess.check_output(cmd)) == timing_summary(rehearsal())
    path.write_text("{}")
    result = subprocess.run(cmd, capture_output=True)
    assert result.returncode == 2
    assert not result.stdout
