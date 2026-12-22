"""Development HTTP capture through both public replay modes; no formal metrics."""
import json
import shutil
import subprocess
import sys
from datetime import datetime

import pytest

from ctf.development.runner import run_episode
from ctf.tests.web_samples import rows


@pytest.mark.parametrize("episode, expected_findings", [
    ("successful_login", 0),
    ("benign_mistake", 0),
    ("below_threshold", 0),
    ("repeated_failures", 1),
    ("failures_then_success", 1),
    ("multi_account_guessing", 1),
])
def test_web_capture_and_paired_cli(
    episode,
    expected_findings,
    server_url,
    tmp_path
):
    """
    Capture real HTTP activity and verify
    deterministic replay in both CLI modes.

    Args:
        episode (str): Development episode selected for the test.
        expected_findings (int): Number of findings expected
            for the isolated episode.
        server_url (str): Origin supplied by the running local-server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check findings, matching counts
            and unchanged access inputs.
    """
    labels = run_episode(
        episode,
        "test-observer",
        tmp_path / "runs",
        server_url
    )
    label = rows(labels)[0]
    source = labels.parent.parent / "inputs"
    isolated = tmp_path / "replay-inputs"

    shutil.copytree(source, isolated)
    access, auth = isolated / "access.jsonl", isolated / "auth.jsonl"
    before = access.read_bytes()

    submissions = [
        row for row in rows(access)
        if row["method"] == "POST" and row["path"] == "/login"
    ]
    if episode == "repeated_failures":
        elapsed = (
            datetime.fromisoformat(submissions[-1]["timestamp"])
            - datetime.fromisoformat(submissions[0]["timestamp"])
        )
        assert elapsed.total_seconds() <= 10, (
            "Machine too slow for this development burst; "
            "do not edit capture timestamps."
        )
        assert all(
            item["signed_in_account"] is None
            for item in label["observations"]
        )

    if episode == "multi_account_guessing":
        expected_accounts = [
            "test_account",
            "alex_demo",
            "sam_demo",
            "casey_demo",
            "jordan_demo",
        ]

        assert len(submissions) == 5
        assert label["verification_status"] == "verified"
        assert label["initial_signed_in_account"] is None
        assert label["actor"] == "simulated_attacker"

        assert [
            item["attempted_account"]
            for item in label["observations"]
        ] == expected_accounts

        auth_rows = rows(auth)

        assert [
            row["account"]
            for row in auth_rows
        ] == expected_accounts

        assert [
            row["outcome"]
            for row in auth_rows
        ] == ["rejected"] * 5

        elapsed = (
            datetime.fromisoformat(submissions[-1]["timestamp"])
            - datetime.fromisoformat(submissions[0]["timestamp"])
        )

        assert elapsed.total_seconds() <= 10, (
            "Development burst exceeded ten seconds; preserve the capture."
        )

    for combined in (False, True):
        command = [
            sys.executable,
            "-m",
            "app.cli.replay",
            "--access",
            str(access)
        ]
        if combined:
            command += ["--auth", str(auth)]
        outputs = [
            subprocess.run(
                command,
                capture_output=True,
                check=True
            ).stdout for _ in range(2)
        ]
        assert outputs[0] == outputs[1]
        report = json.loads(outputs[0])
        assert len(report["findings"]) == expected_findings

        if combined:
            assert report["match_counts"] == dict(
                matched=len(submissions),
                missing=0,
                duplicate=0,
                conflicting=0,
                orphan_rows=0
            )
        if expected_findings:
            finding, = report["findings"]

            assert (
                finding["five_failures_confirmed"]
                is (True if combined else None)
            )
            assert (
                finding["request_ids"] ==
                [row["request_id"] for row in submissions]
            )

            success_confirmed = (
                combined
                and episode == "failures_then_success"
            )

            assert (
                finding["success_after_failures_confirmed"]
                is (
                    True
                    if success_confirmed
                    else None
                )
            )

            assert finding["success_request_id"] == (
                submissions[-1]["request_id"]
                if success_confirmed
                else None
            )

            if episode == "multi_account_guessing":
                if combined:
                    assert (
                        finding["multi_account_rejections_confirmed"]
                        is True
                    )
                    assert finding["targeted_accounts"] == sorted([
                        "test_account",
                        "alex_demo",
                        "sam_demo",
                        "casey_demo",
                        "jordan_demo",
                    ])
                else:
                    assert (
                        finding["multi_account_rejections_confirmed"]
                        is None
                    )
                    assert finding["targeted_accounts"] is None

    assert access.read_bytes() == before
    assert not (isolated / "labels.jsonl").exists()
