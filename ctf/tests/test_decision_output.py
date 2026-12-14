"""
Check opt-in decisions using synthetic saved records only.
"""
import json
import subprocess
import sys

import pytest

from app.detection.http_replay import replay


@pytest.mark.parametrize("pattern,expected,count", [
    ("RRRR", None, 0),
    ("RRRRR", "confirmed", 1),
    ("RRRRA", "contradicted", 0),
    ("RRRR?", "unavailable", 1),
    ("RRRRD", "unavailable", 1),
    ("RRRRC", "unavailable", 1),
    ("RRRRRA", "confirmed", 1),
    ("?RRRRR", "confirmed", 1),
    ("RRRRR?", "confirmed", 1),
    ("?RRRRA", "unavailable", 1),
])
def test_decision_output(
    tmp_path,
    pattern,
    expected,
    count
):
    """
    Verify optional decisions and the original CLI output.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.
        pattern (str): R means rejection, A acceptance, ? missing,
            D duplicate and C conflicting evidence.
        expected (str | None): Combined state or None for no finding.
        count (int): Expected number of counted alerts.

    Returns:
        None: Assertions check decision fields and default replay output.
    """
    access = tmp_path / "access.jsonl"
    auth = tmp_path / "auth.jsonl"
    access_rows = []
    auth_rows = []
    for i, token in enumerate(pattern):
        common = dict(run_id="demo", request_id=str(i),
                      timestamp=f"2026-12-14T00:00:{i:02d}+00:00")
        access_rows.append(dict(
            common, source="desk", method="POST", path="/login", status=200
        ))
        if token == "?":
            continue
        row = dict(common, event="login", account="reader",
                   outcome="accepted" if token == "A" else "rejected")
        auth_rows.append(row)
        if token in ("D", "C"):
            auth_rows.append(row if token == "D" else dict(row, outcome="accepted"))

    for path, rows in ((access, access_rows), (auth, auth_rows)):
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    for stream in (None, auth):
        command = [sys.executable, "-m", "app.cli.replay", "--access", str(access)]
        if stream:
            command.extend(["--auth", str(stream)])
        raw = subprocess.check_output(command + ["--decisions"])
        result = json.loads(raw)
        findings = result["findings"]
        assert len(findings) == int(expected is not None)
        if findings:
            decision = findings[0].pop("decision")
            fallback = stream is not None and expected == "unavailable"
            assert decision == {
                "claim": "five_rejections_in_window",
                "evidence_state": expected if stream else "access_only",
                "counted_alerts": count if stream else 1,
                "fallback": fallback,
                "fallback_reason": "missing_or_ambiguous_auth" if fallback else None,
            }
        assert result == replay(access, stream)
        assert result == json.loads(subprocess.check_output(command))
