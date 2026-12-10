import json
from pathlib import Path

from ctf.dev_capture import capture


def read_rows(
        path: Path
) -> list[dict[str, object]]:
    """
    Reads the capture records in file order.

    Args:
        path (Path): Path to a JSONL capture file.

    Returns:
        list[dict[str, object]]: One decoded record per line.
    """

    return [json.loads(line) for line in path.read_text().splitlines()]


def test_two_episode_capture(
        tmp_path: Path
) -> None:
    """
    Verifies the fields, request IDs and outcomes for both episodes.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Raises an assertion error if a capture check fails.
    """

    capture(tmp_path)
    access = read_rows(tmp_path / "inputs" / "access.jsonl")
    auth = read_rows(tmp_path / "inputs" / "auth.jsonl")

    common = {"run_id", "request_id", "timestamp"}
    assert len(access) == len(auth) == 6
    assert len({row["run_id"] for row in access + auth}) == 1

    assert all(
        set(row) == common | {"source", "method", "path", "status"} for row in access)
    assert all(
        set(row) == common | {"event", "account", "outcome"} for row in auth)

    access_ids = [row["request_id"] for row in access]
    assert len(set(access_ids)) == 6
    assert access_ids == [row["request_id"] for row in auth]

    assert all(
        (row["method"], row["path"], row["status"]) == ("POST", "/login", 200) for row in access)
    assert [row["outcome"] for row in auth] == ["accepted"] + ["rejected"] * 5
