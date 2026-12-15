"""
Development HTTP capture through both
public replay modes; no formal metrics.
"""
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

import pytest
from app.detection.http_replay import replay
from ctf.development.runner import run_episode
from ctf.evaluation.matching import match_episodes


def capture_pair(
    episode,
    server_url,
    tmp_path
):
    """
    Capture one isolated development case and replay both modes.

    Args:
        episode (str): Development scenario name.
        server_url (str): Temporary local Flask server.
        tmp_path (Path): Unique directory for this test case.

    Returns:
        tuple: Independent label, access path, baseline and combined reports.
    """
    labels = run_episode(
        episode,
        "test-observer",
        tmp_path / "runs",
        server_url
    )
    folder = tmp_path / "replay-inputs"
    shutil.copytree(labels.parent.parent / "inputs", folder)
    access = folder / "access.jsonl"
    auth = folder / "auth.jsonl"
    saved = access.read_bytes()
    baseline = replay(
        access,
        include_decisions=True
    )
    assert access.read_bytes() == saved
    combined = replay(
        access,
        auth,
        include_decisions=True
    )
    assert access.read_bytes() == saved
    label, = rows(labels)
    assert label["scenario"] == episode
    assert label["verification_status"] == "verified"
    return label, access, baseline, combined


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


def test_multi_account_confirmation_requires_distinct_accounts(
        server_url,
        tmp_path
) -> None:
    """
    Check that five rejected logins need five distinct accounts
        for confirmation.

    Args:
        server_url (str): Origin supplied by the local CTF server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions separate failure confirmation from account diversity.
    """
    labels = run_episode(
        "multi_account_guessing",
        "test-observer",
        tmp_path / "runs",
        server_url
    )

    inputs = labels.parent.parent / "inputs"
    auth_path = inputs / "auth.jsonl"
    auth_rows = rows(auth_path)

    normal = replay(
        inputs / "access.jsonl",
        auth_path
    )
    normal_finding, = normal["findings"]

    assert normal_finding["five_failures_confirmed"] is True
    assert (
        normal_finding["multi_account_rejections_confirmed"]
        is True
    )
    assert len(normal_finding["targeted_accounts"]) == 5

    auth_rows[-1]["account"] = auth_rows[0]["account"]

    auth_path.write_text(
        "".join(
            json.dumps(row) + "\n"
            for row in auth_rows
        )
    )

    reduced = replay(
        inputs / "access.jsonl",
        auth_path
    )
    reduced_finding, = reduced["findings"]

    assert reduced_finding["five_failures_confirmed"] is True
    assert (
        reduced_finding["multi_account_rejections_confirmed"]
        is None
    )
    assert reduced_finding["targeted_accounts"] is None


@pytest.mark.parametrize("fault", ["missing", "duplicate", "conflicting"])
def test_ambiguous_auth_does_not_confirm_failure(
        fault,
        server_url,
        tmp_path
):
    """
    Modify a copied auth stream and verify that ambiguous
        evidence cannot confirm failures.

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

    (inputs / "auth.jsonl").write_text(
        "".join(json.dumps(row) + "\n"
                for row in auth)
    )
    result = replay(
        inputs / "access.jsonl",
        inputs / "auth.jsonl"
    )
    finding, = result["findings"]
    assert finding["five_failures_confirmed"] is None
    assert result["match_counts"][fault] == 1


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "duplicate",
        "conflicting",
    ],
)
def test_ambiguous_success_auth_does_not_confirm_success(
        fault,
        server_url,
        tmp_path
) -> None:
    """
    Check ambiguous later-success evidence cannot confirm success.

    Args:
        fault (str): Evidence fault applied to the accepted auth row.
        server_url (str): Origin supplied by the local CTF server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions preserve confirmed failures but withhold success.
    """
    labels = run_episode(
        "failures_then_success",
        "test-observer",
        tmp_path / "runs",
        server_url
    )

    original = labels.parent.parent / "inputs"
    inputs = tmp_path / f"success-{fault}-inputs"

    shutil.copytree(
        original,
        inputs
    )

    auth_path = inputs / "auth.jsonl"
    auth_rows = rows(auth_path)
    last = auth_rows[-1]

    if fault == "missing":
        auth_rows.pop()

    elif fault == "duplicate":
        auth_rows.append(
            dict(last)
        )

    else:
        auth_rows.append({
            **last,
            "outcome": "rejected",
        })

    auth_path.write_text(
        "".join(
            json.dumps(row) + "\n"
            for row in auth_rows
        )
    )

    result = replay(
        inputs / "access.jsonl",
        auth_path
    )

    finding, = result["findings"]

    assert finding["five_failures_confirmed"] is True

    assert (
        finding["success_after_failures_confirmed"]
        is None
    )

    assert finding["success_request_id"] is None

    assert result["match_counts"][fault] == 1


def test_success_after_failures_requires_same_account(
        server_url,
        tmp_path
) -> None:
    """
    Check an accepted login for another account does not qualify.

    Args:
        server_url (str): Origin supplied by the local CTF server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions require account continuity.
    """
    labels = run_episode(
        "failures_then_success",
        "test-observer",
        tmp_path / "runs",
        server_url
    )

    original = labels.parent.parent / "inputs"
    inputs = tmp_path / "different-account-inputs"

    shutil.copytree(
        original,
        inputs
    )

    auth_path = inputs / "auth.jsonl"
    auth_rows = rows(auth_path)

    auth_rows[-1]["account"] = "alex_demo"

    auth_path.write_text(
        "".join(
            json.dumps(row) + "\n"
            for row in auth_rows
        )
    )

    result = replay(
        inputs / "access.jsonl",
        auth_path
    )

    finding, = result["findings"]

    assert finding["five_failures_confirmed"] is True

    assert (
        finding["success_after_failures_confirmed"]
        is None
    )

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
    Check threshold and window boundaries using
        explicitly synthetic timestamps.

    Args:
        seconds (float): Total interval between the first
            and last synthetic submissions.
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
        timestamp=(
            start + timedelta(seconds=i * seconds / (count-1))
        ).isoformat(),
        source="source-01",
        method="POST",
        path="/login",
        status=200)
        for i in range(count)
    ]
    access.write_text("".join(json.dumps(row) + "\n" for row in events))
    assert len(replay(access)["findings"]) == expected


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "duplicate",
        "conflicting",
    ],
)
def test_multi_account_confirmation_requires_unambiguous_auth(
    fault,
    server_url,
    tmp_path
) -> None:
    """
    Checks that ambiguous auth evidence cannot
        confirm multi-account rejections.

    Args:
        fault (str): Authentication-evidence fault applied to the last request.
        server_url (str): Origin supplied by the local CTF server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions retain the access signal but withhold confirmation.
    """
    labels = run_episode(
        "multi_account_guessing",
        "test-observer",
        tmp_path / "runs",
        server_url
    )

    original = labels.parent.parent / "inputs"
    inputs = tmp_path / f"multi-account-{fault}"

    shutil.copytree(original, inputs)

    auth_path = inputs / "auth.jsonl"
    auth_rows = rows(auth_path)
    last = auth_rows[-1]

    if fault == "missing":
        auth_rows.pop()
    elif fault == "duplicate":
        auth_rows.append(dict(last))
    else:
        auth_rows.append({
            **last,
            "account": "test_account",
        })

    auth_path.write_text(
        "".join(
            json.dumps(row) + "\n"
            for row in auth_rows
        )
    )

    result = replay(
        inputs / "access.jsonl",
        auth_path
    )
    finding, = result["findings"]

    assert finding["five_failures_confirmed"] is None
    assert finding["multi_account_rejections_confirmed"] is None
    assert finding["targeted_accounts"] is None
    assert result["match_counts"][fault] == 1


@pytest.mark.parametrize("episode,last_account,state,count", [
    ("benign_burst", "test_account", "contradicted", 0),
    ("forgotten_credential", None, "confirmed", 1),
])
def test_benign_controls(
    episode,
    last_account,
    state,
    count,
    server_url,
    tmp_path
):
    """
    Compare two legitimate development cases against protected-page observations.

    Args:
        episode (str): Local development case.
        last_account (str | None): Expected final signed-in identity.
        state (str): Expected combined evidence state.
        count (int): Expected combined alert count.
        server_url (str): Isolated server URL supplied by pytest.
        tmp_path (Path): Fresh test directory.

    Returns:
        None: Assertions check independent observations and paired decisions.
    """
    label, _, baseline, combined = capture_pair(
        episode,
        server_url,
        tmp_path
    )
    assert label["scenario"] == episode
    assert label["actor"] == "legitimate_user"
    assert label["verification_status"] == "verified"
    assert label["initial_signed_in_account"] is None
    observations = label["observations"]
    assert [o["signed_in_account"] for o in observations] == (
        [None] * 4 + [last_account]
    )
    ids = [o["request_id"] for o in observations]
    assert len(set(ids)) == 5
    for report in (baseline, combined):
        finding, = report["findings"]
        assert finding["run_id"] == label["run_id"]
        assert set(finding["request_ids"]) == set(ids)
    assert baseline["findings"][0]["decision"]["counted_alerts"] == 1
    decision = combined["findings"][0]["decision"]
    assert combined["match_counts"]["matched"] == 5
    assert decision["evidence_state"] == state
    assert decision["counted_alerts"] == count
    assert decision["fallback"] is False
    key = (
        label["run_id"],
        label["episode_id"]
    )
    assert match_episodes(
        baseline,
        [label]
    )["episodes"][key] == "FP"
    expected = "FP" if count else "TN"
    assert match_episodes(
        combined,
        [label]
    )["episodes"][key] == expected


def test_shared_kiosk(
    server_url,
    tmp_path
):
    """
    Verify distinct reader sessions behind one shared source alias.

    Args:
        server_url (str): Local server fixture.
        tmp_path (Path): Isolated capture directory.

    Returns:
        None: Checks identity isolation, paired alerts and matched outcomes.
    """
    label, access, baseline, combined = capture_pair(
        "shared_kiosk", server_url, tmp_path
    )
    reports = (baseline, combined)
    observations = label["observations"]
    assert label["actor"] == "legitimate_user"
    assert label["verification_status"] == "verified"
    assert [o["session_index"] for o in observations] == list(range(5))
    assert all(o["initial_signed_in_account"] is None for o in observations)
    assert [o["signed_in_account"] for o in observations] == [
        "test_account", "alex_demo", "sam_demo", "casey_demo", "jordan_demo"
    ]
    submissions = [r for r in rows(access) if r["method"] == "POST"]
    assert len(submissions) == 5
    assert len({r["source"] for r in submissions}) == 1
    ids = {o["request_id"] for o in observations}
    assert ids == {r["request_id"] for r in submissions}
    assert reports[1]["match_counts"]["matched"] == 5
    for report, state, count in zip(reports, ("access_only", "contradicted"), (1, 0)):
        finding, = report["findings"]
        assert set(finding["request_ids"]) == ids
        assert finding["run_id"] == label["run_id"]
        assert finding["decision"]["evidence_state"] == state
        assert finding["decision"]["counted_alerts"] == count
        result = match_episodes(report, [label])
        key = (label["run_id"], label["episode_id"])
        assert result["episodes"][key] == ("FP" if count else "TN")


@pytest.mark.parametrize("scenario,expected_fp", [
    ("benign_burst", 0),
    ("forgotten_credential", 1),
    ("shared_kiosk", 0),
])
def test_benign_rehearsal(
    scenario,
    expected_fp,
    server_url,
    tmp_path
):
    """
    Rehearse one isolated benign capture through the public command.

    Args:
        scenario (str): Development control to capture.
        expected_fp (int): Expected combined false alerts.
        server_url (str): Local Flask origin supplied by the test fixture.
        tmp_path (Path): Isolated directory shared with the test server.

    Returns:
        None: Assertions check source preservation, exclusions and false alerts.
    """
    root = tmp_path / "runs"
    path = run_episode(scenario, "test-observer", root, server_url)
    label, = rows(path)
    assert label["scenario"] == scenario
    assert label["verification_status"] == "verified"
    names = [label["run_id"]]
    selection = tmp_path / "selection.json"
    spec = dict(partition="development", runs=names)
    selection.write_text(json.dumps(spec), encoding="utf-8")
    saved = {path: path.read_bytes() for path in root.rglob("*.jsonl")}
    cmd = [sys.executable, "-m", "ctf.evaluation.rehearse", str(root), str(selection)]
    first = subprocess.check_output(cmd)
    assert first == subprocess.check_output(cmd)
    assert saved == {path: path.read_bytes() for path in root.rglob("*.jsonl")}
    report = json.loads(first)
    assert len(report["sha256"]) == 4
    assert [item["window_seconds"] for item in report["windows"]] == [10, 20]
    for item in report["windows"]:
        assert item["eligible"] == 1
        assert item["excluded"] == []
        assert item["pooled"]["access_only"]["FP"] == 1
        assert item["pooled"]["combined"]["FP"] == expected_fp
        assert item["pooled"]["combined"]["TN"] == 1 - expected_fp
        assert item["pooled"]["combined"]["recall"] is None
        assert item["scenarios"][scenario]["combined"]["FP"] == expected_fp
