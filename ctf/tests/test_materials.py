"""Development checks for the operator's paired case materials."""
import json

import pytest

from app.cli.case import PROMPTS, sheet_pair
from app.detection.http_replay import replay
from ctf.dev_capture import capture


def example_report(
    folder,
    alias="desk"
):
    """
    Return a fictional replay with a controlled display alias.

    Args:
        folder (Path): Disposable capture location supplied by the test.
        alias (str): Fictional alias used only in the in-memory report.

    Returns:
        dict: Combined replay containing a single candidate.
    """
    capture(folder)
    inputs = folder / "inputs"
    report = replay(
        inputs / "access.jsonl",
        inputs / "auth.jsonl",
        include_decisions=True
    )
    report["findings"][0]["source"] = alias
    return report


@pytest.mark.parametrize("field,value", [
    ("source", "desk\nGuidance"),
    ("source", "   "),
    ("request_ids", "12345"),
    ("request_ids", ["1", "2", "3", "4", None]),
    ("counted_alerts", True),
    ("fallback", 0),
])
def test_bad_fields(
    tmp_path,
    field,
    value
):
    """
    Reject misleading display values and loosely typed decisions.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.
        field (str): Field to replace in the synthetic report.
        value (object): Invalid replacement value.

    Returns:
        None: The renderer must reject each malformed report.
    """
    report = example_report(tmp_path)
    finding = report["findings"][0]
    target = finding if field in finding else finding["decision"]
    target[field] = value
    with pytest.raises(ValueError):
        sheet_pair(report)


def test_exact_prompts(
    tmp_path
):
    """
    Pin the wording and confirm that guidance only appends questions.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check wording, byte equality and source preservation.
    """
    report = example_report(tmp_path)
    before = json.dumps(report, sort_keys=True)
    plain, guided = sheet_pair(report)
    assert PROMPTS == (
        "\nGuidance\n"
        "What else might explain these observations?\n"
        "What would you check before acting?\n"
        "Which action depends on the result, and how would you follow up?\n"
    )
    assert guided == plain + PROMPTS.encode("utf-8")
    assert json.dumps(report, sort_keys=True) == before
