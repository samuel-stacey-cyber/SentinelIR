import json
from pathlib import Path

import pytest

from ctf.runner import run_episode


def rows(
        path: Path
) -> list[dict]:
    """
    Reads JSON Lines records from a file.

    Args:
        path (Path): File or route being inspected.

    Returns:
        list[dict]: The decoded records in file order.
    """

    return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.mark.parametrize("episode, expected", [
    ("successful_login", ["test_account"]),
    ("benign_mistake", [None, "test_account"]),
])
def test_labels_are_separate_and_match_inputs(
        episode,
        expected,
        server_url: str,
        tmp_path: Path
) -> None:
    """
    Check episode membership, observed outcomes and separation of labels from inputs.

    Args:
        episode (str): Development episode selected for the test.
        expected (list[str | None]): Expected independently observed accounts in attempt order.
        server_url (str): Origin supplied by the running local-server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions verify the captured development episode.
    """
    labels = run_episode(
        episode, "test-observer", tmp_path / "runs", server_url
    )
    inputs = labels.parent.parent / "inputs"
    label = rows(labels)[0]
    access = rows(inputs / "access.jsonl")

    assert [row["request_id"] for row in access] == label["request_ids"]
    assert [
        item["signed_in_account"] for item in label["observations"]
    ] == expected
    assert sum(row["path"] == "/account" for row in access) == 1
    assert sorted(path.name for path in inputs.iterdir()) == [
        "access.jsonl", "auth.jsonl",
    ]


def test_wrong_observer_key_stops_the_run(
        server_url: str,
        tmp_path: Path
) -> None:
    """
    Check that an incorrect observer key prevents a verified capture.

    Args:
        server_url (str): Origin supplied by the running local-server fixture.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Asserts that the runner raises an error.
    """
    with pytest.raises(RuntimeError):
        run_episode(
            "successful_login", "wrong", tmp_path / "runs", server_url
        )
