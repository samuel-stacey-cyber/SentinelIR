"""Development HTTP capture through both public replay modes; no formal metrics."""
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import pytest
from app.detection.http_replay import replay
from ctf.development.runner import run_episode


def rows(
        path
):
    """
    Reads JSON Lines records from a file.

    Args:
        path (Path): File or route being inspected.

    Returns:
        list[dict]: The decoded records in file order.
    """
    return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.mark.parametrize("episode, expected_findings", [
    ("successful_login", 0),
    ("benign_mistake", 0),
    ("below_threshold", 0),
    ("repeated_failures", 1),
    ("failures_then_success", 1)
])
def test_web_capture_and_paired_cli(
    episode,
    expected_findings,
    server_url,
    tmp_path
):
    """
    Capture real HTTP activity and verify deterministic replay in both CLI modes.

    Args:
        episode (str): Development episode selected for the test.
        expected_findings (int): Number of findings expected for the isolated episode.
        server_url (str): Origin supplied by the running local-server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check findings, matching counts and unchanged access inputs.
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
    if episode == "failures_then_success":
        assert len(submissions) == 6
        assert label["verification_status"] == "verified"
        assert label["initial_signed_in_account"] is None

        assert [
            item["signed_in_account"] for item in label["observations"]
        ] == [None] * 5 + ["test_account"]

        assert [
            item["request_id"] for item in label["observations"]
        ] == [row["request_id"] for row in submissions]

        assert [row["outcome"] for row in rows(auth)] == [
            "rejected"
        ] * 5 + ["accepted"]

        assert all(row["account"] == "test_account" for row in rows(auth))
        elapsed = (
            datetime.fromisoformat(submissions[-1]["timestamp"])
            - datetime.fromisoformat(submissions[0]["timestamp"])
        )
        assert elapsed.total_seconds() <= 10, (
            "Development burst exceeded ten seconds; preserve the capture."
        )

    if episode == "repeated_failures":
        elapsed = (
            datetime.fromisoformat(submissions[-1]["timestamp"])
            - datetime.fromisoformat(submissions[0]["timestamp"])
        )
        assert elapsed.total_seconds() <= 10, (
            "Machine too slow for this development burst; do not edit capture timestamps."
        )
        assert all(
            item["signed_in_account"] is None
            for item in label["observations"]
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
                matched=len(submissions), missing=0, duplicate=0, conflicting=0, orphan_rows=0
            )
        if expected_findings:
            finding, = report["findings"]

            assert finding["five_failures_confirmed"] is (
                True if combined else None
            )
            assert finding["request_ids"] == [
                row["request_id"] for row in submissions
            ]
            success_confirmed = (
                combined and episode == "failures_then_success"
            )
            assert finding["success_after_failures_confirmed"] is (
                True if success_confirmed else None
            )
            assert finding["success_request_id"] == (
                submissions[-1]["request_id"]
                if success_confirmed
                else None
            )

    assert access.read_bytes() == before
    assert not (isolated / "labels.jsonl").exists()


@pytest.mark.parametrize("fault", ["missing", "duplicate", "conflicting"])
def test_ambiguous_auth_does_not_confirm_failure(
        fault,
        server_url,
        tmp_path
):
    """
    Modify a copied auth stream and verify that ambiguous evidence cannot confirm failures.

    Args:
        fault (str): Evidence or transport fault to inject.
        server_url (str): Origin supplied by the running local-server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check the retained signal and evidence-gap category.
    """
    labels = run_episode(
        "repeated_failures",
        "test-observer",
        tmp_path / "runs",
        server_url
    )
    original = labels.parent.parent / "inputs"
    inputs = tmp_path / "mutated-inputs"

    shutil.copytree(original, inputs)
    auth = rows(inputs / "auth.jsonl")
    last = auth[-1]

    if fault == "missing":
        auth.pop()
    elif fault == "duplicate":
        auth.append(dict(last))
    else:
        auth.append({
            **last,
            "account": "different_test_account"
        })

    (inputs / "auth.jsonl").write_text("".join(json.dumps(row) + "\n" for row in auth))
    result = replay(
        inputs / "access.jsonl",
        inputs / "auth.jsonl"
    )
    finding, = result["findings"]
    assert finding["five_failures_confirmed"] is None
    assert result["match_counts"][fault] == 1


@pytest.mark.parametrize("fault", ["missing", "duplicate", "conflicting"])
def test_ambiguous_success_auth_does_not_confirm_success(
    fault,
    server_url,
    tmp_path
):
    """
    Checks that ambiguous evidence for the accepted request cannot confirm success.

    Args:
        fault (str): Authentication evidence fault applied to the accepted request.
        server_url (str): Origin supplied by the running local-server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions retain confirmed failures but withhold success confirmation.
    """
    labels = run_episode(
        "failures_then_success",
        "test-observer",
        tmp_path / "runs",
        server_url
    )
    original = labels.parent.parent / "inputs"
    inputs = tmp_path / "mutated-success-inputs"

    shutil.copytree(original, inputs)
    auth = rows(inputs / "auth.jsonl")
    success = auth[-1]

    assert success["outcome"] == "accepted"

    if fault == "missing":
        auth.pop()
    elif fault == "duplicate":
        auth.append(dict(success))
    else:
        auth.append({
            **success,
            "outcome": "rejected"
        })

    (inputs / "auth.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in auth)
    )

    result = replay(
        inputs / "access.jsonl",
        inputs / "auth.jsonl"
    )
    finding, = result["findings"]

    assert finding["five_failures_confirmed"] is True
    assert finding["success_after_failures_confirmed"] is None
    assert finding["success_request_id"] is None
    assert result["match_counts"][fault] == 1


def test_success_after_failures_requires_same_account(
        server_url,
        tmp_path
) -> None:
    """
    Check that an accepted login for another account does not qualify the finding.

    Args:
        server_url (str): Origin supplied by the running local-server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions require account continuity for success confirmation.
    """
    labels = run_episode(
        "failures_then_success",
        "test-observer",
        tmp_path / "runs",
        server_url
    )
    original = labels.parent.parent / "inputs"
    inputs = tmp_path / "different-account-inputs"

    shutil.copytree(original, inputs)
    auth = rows(inputs / "auth.jsonl")
    auth[-1]["account"] = "alex_demo"

    (inputs / "auth.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in auth)
    )

    result = replay(
        inputs / "access.jsonl",
        inputs / "auth.jsonl"
    )
    finding, = result["findings"]

    assert result["match_counts"]["matched"] == 6
    assert finding["five_failures_confirmed"] is True
    assert finding["success_after_failures_confirmed"] is None
    assert finding["success_request_id"] is None


@pytest.mark.parametrize("seconds, count, expected", [
    (10, 5, 1), (10.001, 5, 0), (9, 4, 0), (9, 6, 1),
])
def test_exact_rule_boundaries(
        seconds,
        count,
        expected,
        tmp_path
):
    """
    Check threshold and window boundaries using explicitly synthetic timestamps.

    Args:
        seconds (float): Total interval between the first and last synthetic submissions.
        count (int): Number of synthetic login submissions.
        expected (int): Expected number of findings at this boundary.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Asserts the expected number of replay findings.
    """
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    access = tmp_path / "access.jsonl"
    events = [dict(
        run_id="synthetic-boundary",
        request_id=f"r{i}",
        timestamp=(start + timedelta(seconds=i * seconds / (count-1))).isoformat(),
        source="source-01",
        method="POST",
        path="/login",
        status=200)
        for i in range(count)
    ]
    access.write_text("".join(json.dumps(row) + "\n" for row in events))
    assert len(replay(access)["findings"]) == expected
