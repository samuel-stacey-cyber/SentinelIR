"""Check fixed evidence and guided output using a saved development fixture."""
import hashlib
import json
import subprocess
import sys

import pytest

from app.cli.case import PROMPTS, evidence
from app.detection.http_replay import replay
from ctf.dev_capture import capture


@pytest.mark.parametrize("combined", [False, True])
def test_sheets(
    tmp_path,
    combined
):
    """
    Compare the two exported conditions byte for byte.

    Args:
        tmp_path (Path): Disposable operator directory.
        combined (bool): Whether to include the fixture authentication stream.

    Returns:
        None: Checks evidence parity, digest and overwrite protection.
    """
    capture(tmp_path)
    inputs = tmp_path / "inputs"
    auth = inputs / "auth.jsonl" if combined else None
    report = replay(inputs / "access.jsonl", auth, include_decisions=True)
    report["private_marker"] = "DO_NOT_PRINT"
    saved = tmp_path / "report.json"
    saved.write_text(json.dumps(report), encoding="utf-8")
    sheets = []
    hashes = []
    for guided in (False, True):
        path = tmp_path / f"sheet-{guided}.txt"
        cmd = [sys.executable, "-m", "app.cli.case", str(saved), str(path)]
        if guided:
            cmd.append("--guided")
        hashes.append(subprocess.check_output(cmd, text=True).strip())
        sheets.append(path.read_bytes())
        assert subprocess.run(cmd, capture_output=True).returncode != 0
        assert path.read_bytes() == sheets[-1]
    assert sheets[1] == sheets[0] + PROMPTS.encode()
    assert b"DO_NOT_PRINT" not in sheets[1]
    assert hashes == [hashlib.sha256(sheets[0]).hexdigest()] * 2
    assert (b"confirmed within" if combined else b"unknown") in sheets[0]


def test_uncertainty(
    tmp_path
):
    """
    Reject suppressed alerts and keep fallback wording explicit.

    Args:
        tmp_path (Path): Temporary synthetic evidence directory.

    Returns:
        None: Checks wording and rejection of invalid case inputs.
    """
    capture(tmp_path)
    inputs = tmp_path / "inputs"
    auth = inputs / "auth.jsonl"
    auth.write_bytes(b"")
    report = replay(inputs / "access.jsonl", auth, include_decisions=True)
    assert "Unconfirmed" in evidence(report)
    report["findings"][0]["decision"]["counted_alerts"] = 0
    with pytest.raises(ValueError):
        evidence(report)
    with pytest.raises(ValueError):
        evidence({"findings": []})
