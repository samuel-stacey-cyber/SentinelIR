import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timedelta


import pytest
from ctf.dev_capture import capture


def test_paired_cli_replay(
        tmp_path: Path
) -> None:
    """
    Replays identical access bytes with the labels withheld.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check both command outputs.
    """

    run = tmp_path / "run"
    capture(run)
    (run / "evaluation").rename(tmp_path / "held-out")

    access = run / "inputs/access.jsonl"
    saved = access.read_bytes()
    command = [sys.executable, "-m", "app.cli.replay", "--access", str(access)]

    for extra, mode, confirmation in [
        ([], "access_only", None),
        (["--auth", str(run / "inputs/auth.jsonl")], "combined", True)
    ]:
        result = subprocess.run(
            command + extra,
            check=True,
            capture_output=True,
            text=True
        )

        report = json.loads(result.stdout)
        assert report["mode"] == mode

        finding, = report["findings"]
        assert finding["source"] == "source-02"
        assert finding["signal"] == "repeated_login_submissions"
        assert finding["request_ids"] == ["r002", "r003", "r004", "r005", "r006"]
        assert finding["five_failures_confirmed"] is confirmation
        assert access.read_bytes() == saved


@pytest.mark.parametrize("case", ["outside_window", "unrelated_path"])
def test_access_only_ignores_nonqualifying_window(
    tmp_path: Path,
    case: str
) -> None:
    """
    Checks that a near miss produces no access-only findings.

    Args:
        tmp_path (Path): Temporary directory for the synthetic capture.
        case (str): Single change to the last request.

    Returns:
        None: Assertions check the CLI report.
    """

    capture(tmp_path)
    access = tmp_path / "inputs/access.jsonl"
    rows = [json.loads(line) for line in access.read_text().splitlines()]
    last = rows[-1]
    assert last["request_id"] == "r006"

    if case == "outside_window":
        timestamp = datetime.fromisoformat(last["timestamp"])
        last["timestamp"] = (timestamp + timedelta(milliseconds=1)).isoformat()
    else:
        last["path"] = "/help"

    access.write_text("".join(json.dumps(row) + "\n" for row in rows))
    result = subprocess.run(
        [sys.executable, "-m", "app.cli.replay", "--access", str(access)],
        check=True,
        capture_output=True,
        text=True
    )
    report = json.loads(result.stdout)
    assert report["mode"] == "access_only"
    assert report["findings"] == []
