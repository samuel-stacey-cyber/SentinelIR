"""Offline development boundaries using synthetic saved records."""
import json
import subprocess
import sys
from datetime import timedelta

import pytest

from app.detection.http_replay import replay
from ctf.evaluation.metrics import compare


def saved_inputs(
    folder,
    end,
    last="reader4"
):
    """
    Write five fictional events with a configurable final timestamp.

    Args:
        folder (Path): Empty test directory.
        end (int): Final offset in seconds.
        last (str): Last account alias.

    Returns:
        tuple: Access and authentication paths.
    """
    access = folder / "access.jsonl"
    auth = folder / "auth.jsonl"
    with access.open("x") as web, auth.open("x") as events:
        for i, second in enumerate((0, 2, 4, 6, end)):
            base = dict(run_id="demo", request_id=str(i),
                        timestamp=f"2026-12-15T09:00:{second:02d}+00:00")
            print(json.dumps(dict(base, source="desk", method="POST",
                                  path="/login", status=200)), file=web)
            name = last if i == 4 else f"reader{i}"
            print(json.dumps(dict(base, event="login", account=name,
                                  outcome="rejected")), file=events)
    return access, auth


@pytest.mark.parametrize("end,short,long", [
    (10, 1, 1), (11, 0, 1), (20, 0, 1), (21, 0, 0),
])
def test_windows(
    tmp_path,
    end,
    short,
    long
):
    """
    Compare both modes at each boundary using unchanged input bytes.

    Args:
        tmp_path (Path): Isolated fixture directory.
        end (int): Span of the case.
        short (int): Expected default findings.
        long (int): Expected longer-window findings.

    Returns:
        None: Checks CLI parity, grouping and paired results.
    """
    access, auth = saved_inputs(tmp_path, end)
    saved = (access.read_bytes(), auth.read_bytes())
    label = dict(run_id="demo", episode_id="e", scenario="timing_fixture",
                 request_ids=list("01234"), actor="simulated_attacker",
                 verification_status="verified")
    for seconds, expected in ((10, short), (20, long)):
        reports = []
        for stream in (None, auth):
            options = dict(include_decisions=True, window=timedelta(seconds=seconds))
            report = replay(access, stream, **options)
            if seconds == 10:
                assert report == replay(access, stream, include_decisions=True)
            cmd = [sys.executable, "-m", "app.cli.replay", "--access", str(access),
                   "--decisions", "--window-seconds", str(seconds)]
            if stream:
                cmd.extend(["--auth", str(stream)])
            assert json.loads(subprocess.check_output(cmd)) == report
            assert len(report["findings"]) == expected
            if expected and stream:
                assert report["findings"][0]["multi_account_rejections_confirmed"] is True
            reports.append(report)
        paired = compare(*reports, [label])
        for result in paired["pooled"].values():
            assert result["TP"] == expected
            assert result["FN"] == 1 - expected
    assert saved == (access.read_bytes(), auth.read_bytes())


def test_unknown_and_invalid_window(
    tmp_path
):
    """
    Keep unknown identities out of distinct-account confirmation.

    Args:
        tmp_path (Path): Temporary storage.

    Returns:
        None: Checks identity handling and rejects zero duration.
    """
    access, auth = saved_inputs(tmp_path, 10, "unknown_account")
    finding, = replay(access, auth)["findings"]
    assert finding["multi_account_rejections_confirmed"] is None
    assert finding["five_failures_confirmed"] is True
    with pytest.raises(ValueError, match="positive"):
        replay(access, window=timedelta(0))
