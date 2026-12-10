import json
import subprocess
import sys
from pathlib import Path

import pytest

from ctf.dev_capture import capture


def invoke(
        access: Path,
        auth: Path | None = None
) -> subprocess.CompletedProcess:
    """
    Run the public replay command and capture its output bytes.

    Args:
        access (Path): Saved access stream.
        auth (Path | None): Optional authentication stream.

    Returns:
        subprocess.CompletedProcess: Output and exit status.
    """
    command = [sys.executable, "-m", "app.cli.replay", "--access", str(access)]
    if auth is not None:
        command.extend(["--auth", str(auth)])
    return subprocess.run(command, capture_output=True)


@pytest.mark.parametrize("case", ["matched", "missing", "conflicting", "duplicate"])
def test_replay_evidence(
        tmp_path: Path,
        case: str
) -> None:
    """
    Check reproducibility and match counts on isolated synthetic copies.

    Args:
        tmp_path (Path): Fresh directory supplied by pytest.
        case (str): Variant of the final request's authentication evidence.

    Returns:
        None: Assertions verify both modes.
    """
    capture(tmp_path)
    labels = tmp_path / "evaluation/labels.jsonl"
    labels.unlink()
    access = tmp_path / "inputs/access.jsonl"
    auth = tmp_path / "inputs/auth.jsonl"
    rows = [json.loads(line) for line in auth.read_text().splitlines()]
    last = rows[-1]
    if case == "missing":
        rows.pop()
    elif case == "conflicting":
        rows.append({**last, "outcome": "accepted"})
    elif case == "duplicate":
        rows.append(last)
    rows.append({**last, "request_id": "orphan"})
    auth.write_text("".join(json.dumps(row) + "\n" for row in rows))

    for stream in (None, auth):
        first = invoke(access, stream)
        second = invoke(access, stream)
        assert first.returncode == second.returncode == 0, first.stderr
        assert first.stdout == second.stdout
        report = json.loads(first.stdout)
        finding, = report["findings"]
        assert finding["request_ids"] == ["r002", "r003", "r004", "r005", "r006"]
        if stream is None:
            assert report["match_counts"] is None
            assert finding["five_failures_confirmed"] is None
        else:
            counts = dict(
                matched=5,
                missing=0,
                duplicate=0,
                conflicting=0,
                orphan_rows=1,
            )
            counts[case] += 1
            assert report["match_counts"] == counts
            expected = True if case == "matched" else None
            assert finding["five_failures_confirmed"] is expected


@pytest.mark.parametrize(
    "stream,field",
    [
        ("access", "intended_activity"),
        ("auth", "participant_allocation"),
    ],
)
def test_reject_evaluation_fields(
        tmp_path: Path,
        stream: str,
        field: str
) -> None:
    """
    Verify that extra evaluation fields fail input validation.

    Args:
        tmp_path (Path): Fresh directory supplied by pytest.
        stream (str): Input to modify.
        field (str): Disallowed evaluation field.

    Returns:
        None: Checks for a failed CLI invocation.
    """
    capture(tmp_path)
    inputs = tmp_path / "inputs"
    path = inputs / f"{stream}.jsonl"
    rows = path.read_text().splitlines()
    rows[0] = json.dumps({**json.loads(rows[0]), field: "test-only"})
    path.write_text("\n".join(rows) + "\n")
    result = invoke(inputs / "access.jsonl", inputs / "auth.jsonl")
    assert result.returncode != 0
    assert b"unexpected record fields" in result.stderr


def test_auth_match_requires_same_run(
        tmp_path: Path
) -> None:
    """
    Checks that a reused request ID cannot join evidence across runs.

    Args:
        tmp_path (Path): Directory for the synthetic capture.

    Returns:
        None: Assertions check the combined CLI report.
    """

    capture(tmp_path)
    access = tmp_path / "inputs/access.jsonl"
    auth = tmp_path / "inputs/auth.jsonl"

    rows = [json.loads(line) for line in auth.read_text().splitlines()]
    last = rows[-1]
    assert last["request_id"] == "r006"
    last["run_id"] += "-other"
    auth.write_text("".join(json.dumps(row) + "\n" for row in rows))

    result = invoke(access, auth)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["match_counts"] == {
        "matched": 5, "missing": 1, "duplicate": 0,
        "conflicting": 0, "orphan_rows": 1
    }
    finding, = report["findings"]
    assert finding["request_ids"] == ["r002", "r003", "r004", "r005", "r006"]
    assert finding["five_failures_confirmed"] is None
