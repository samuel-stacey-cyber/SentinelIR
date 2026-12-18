"""Rehearse independent choices and the right to stop."""
import json
import subprocess
import sys

import pytest

from ctf.evaluation.handover import handover


def example(
        **changes
) -> dict:
    """
    Create a ficitonal completed session with optional feedback declined.

    Args:
        **changes (object): Replacement fields for a single branch test.

    Returns:
        dict: Independent rehearsal recorde.
    """
    row = dict(
        plans=2,
        stopped=False,
        questionnaire="declined",
        permission="declined",
        debrief="requested",
        observation="unverified"
    )
    row.update(changes)
    return row


@pytest.mark.parametrize("updates,expected", [
    (dict(plans=0), "await_plans"),
    (dict(plans=1), "await_plans"),
    (dict(questionnaire="pending"), "offer_questionnaire"),
    (dict(debrief="pending"), "offer_private_debrief"),
    (dict(debrief="declined"), "end"),
    (dict(stopped=True, permission="granted"), "end"),
])
def test_early_exit(
    updates,
    expected
):
    """
    Prevent disclosure before both tasks and the questionnaire choice.

    Args:
        updates (dict): Session changes for this test.
        expected (str): Expected operator instruction.

    Returns:
        None: Checks that no private wording or report access is returned.
    """
    result = handover(example(**updates))
    assert result == dict(next_step=expected, wording=None, report_allowed=False)


@pytest.mark.parametrize("choice", ["completed", "declined"])
@pytest.mark.parametrize("permission", ["pending", "granted", "declined"])
def test_independent_choices(
    choice,
    permission
):
    """
    Allow the private debrief after either questionnaire decision.

    Args:
        choice (str): Completed or declined questionnaire.
        permission (str): Separate longer-report choice.

    Returns:
        None: Assertions check independent permission and cautious wording.
    """
    row = example(questionnaire=choice, permission=permission)
    result = handover(row)
    assert result["next_step"] == "private_debrief"
    assert result["report_allowed"] is (permission == "granted")
    assert "could not independently verify" in result["wording"]
    row["observation"] = "verified"
    assert "cannot establish intent" in handover(row)["wording"]


@pytest.mark.parametrize("change", [
    dict(plans=True), dict(plans=3), dict(stopped=1), dict(name="extra"),
    dict(permission="yes"), dict(observation="assumed"),
])
def test_invalid_fields(
    change
):
    """
    Reject unexpected fields and ambiguous values.

    Args:
        change (dict): Invalid field or unsupported option.

    Returns:
        None: No instruction is produced for invalid input.
    """
    with pytest.raises(ValueError):
        handover(example(**change))


def test_handover_cli(
    tmp_path
):
    """
    Check that the command leaves the input untouched.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Checks the successful output and a rejected malformed input.
    """
    path = tmp_path / "demo.json"
    path.write_text(json.dumps(example()))
    saved = path.read_bytes()
    cmd = [sys.executable, "-m", "ctf.evaluation.handover", str(path)]
    assert json.loads(subprocess.check_output(cmd)) == handover(example())
    assert path.read_bytes() == saved
    path.write_text("{}")
    failed = subprocess.run(cmd, capture_output=True)
    assert failed.returncode == 2
    assert not failed.stdout
