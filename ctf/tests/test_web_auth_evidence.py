"""Check ambiguous decisions and account attribution in copied evidence."""
import json
import shutil

import pytest

from app.detection.http_replay import replay
from ctf.development.runner import run_episode
from ctf.tests.web_samples import rows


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
        inputs / "auth.jsonl",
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

    shutil .copytree(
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
