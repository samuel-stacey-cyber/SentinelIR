"""Development checks for the operator's paired case materials."""
import hashlib
import json
import subprocess
import sys

import pytest

from app.cli.case import PROMPTS, sheet_pair
from app.detection.http_replay import replay
from ctf.dev_capture import capture
from ctf.evaluation.materials import export_pair
from ctf.evaluation.orders import schedule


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


def test_export(
    tmp_path
):
    """
    Check all exported hashes and reject reuse of the output directory.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check file contents, paired bytes and overwrite protection.
    """
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    folder = tmp_path / "private"
    report = example_report(tmp_path)
    first.write_text(json.dumps(report))
    second.write_bytes(first.read_bytes())
    with pytest.raises(ValueError, match="Identical visible cases"):
        export_pair(first, second, folder)
    assert not folder.exists()
    report["findings"][0]["source"] = "library"
    second.write_text(json.dumps(report))
    cmd = [sys.executable, "-m", "ctf.evaluation.materials", str(first), str(second), str(folder)]
    subprocess.run(cmd, check=True)
    records = json.loads((folder / "operator.json").read_text())
    for case, source in (("A", first), ("B", second)):
        plain = (folder / f"{case}-plain.txt").read_bytes()
        guided = (folder / f"{case}-guided.txt").read_bytes()
        assert guided == plain + PROMPTS.encode()
        assert records[case] == {
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "evidence_sha256": hashlib.sha256(plain).hexdigest(),
            "guided_sha256": hashlib.sha256(guided).hexdigest(),
        }
    before = {p.name: p.read_bytes() for p in folder.iterdir()}
    assert subprocess.run(cmd, capture_output=True).returncode == 2
    assert before == {p.name: p.read_bytes() for p in folder.iterdir()}


def test_balance():
    """
    Reconcile every four-slot block independently.

    Returns:
        None: Assertions check repetition, position, condition and invalid sizes.
    """
    slots = schedule(3, 17)
    assert slots == schedule(3, 17)
    assert [row["slot"] for row in slots] == list(range(1, 13))
    for number in (1, 2, 3):
        block = [row for row in slots if row["block"] == number]
        assert len(block) == 4
        assert {(row["first"], row["second"]) for row in block} == {
            ("A-plain.txt", "B-guided.txt"),
            ("A-guided.txt", "B-plain.txt"),
            ("B-plain.txt", "A-guided.txt"),
            ("B-guided.txt", "A-plain.txt"),
        }
    with pytest.raises(ValueError):
        schedule(0, 17)


def test_order_cli(
    tmp_path
):
    """
    Reject a changed sheet before publishing any rehearsal order.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Checks validation, successful export and exclusive creation.
    """
    report = example_report(tmp_path)
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    first.write_text(json.dumps(report))
    report["findings"][0]["source"] = "library"
    second.write_text(json.dumps(report))
    folder = tmp_path / "private"
    export_pair(first, second, folder)
    sheet = folder / "B-guided.txt"
    saved = sheet.read_bytes()
    sheet.write_bytes(saved + b"extra")
    cmd = [sys.executable, "-m", "ctf.evaluation.orders", str(folder), "--seed", "17"]
    path = folder / "orders.json"
    assert subprocess.run(cmd, capture_output=True).returncode == 2
    assert not path.exists()
    sheet.write_bytes(saved)
    subprocess.run(cmd, check=True)
    before = path.read_bytes()
    assert json.loads(before)["slots"] == schedule(1, 17)
    assert subprocess.run(cmd, capture_output=True).returncode == 2
    assert path.read_bytes() == before
