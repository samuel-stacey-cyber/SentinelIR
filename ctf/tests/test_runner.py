import json
from collections.abc import Iterator
from pathlib import Path
from threading import Thread

import pytest
from flask import Flask
from werkzeug.serving import make_server

from ctf.runner import run_episode


@pytest.fixture
def server_url(
        app: Flask
) -> Iterator[str]:
    """
    Serves the test application on a free local port.

    Args:
        app (Flask): Application using temporary storage.

    Returns:
        Iterator[str]: Yields the server address.
    """

    app.config["OBSERVER_KEY"] = "test-observer"
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join()
    server.server_close()


def rows(
        path: Path
) -> list[dict]:
    """
    Reads a JSON Lines file.

    Args:
        path (Path): File to read.

    Returns:
        list[dict]: One dictionary per line.
    """

    return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.mark.parametrize("episode, expected", [("successful_login", ["test_account"]), ("benign_mistake", [None, "test_account"])])
def test_labels_are_separate_and_match_inputs(
        episode, expected,
        server_url: str,
        tmp_path: Path
) -> None:
    """
    Checks labels match the inputs but are stored apart.

    Args:
        server_url (str): Local test server.
        tmp_path (Path): Temporary directory.

    Returns:
        None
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
    Checks a refused observer key stops the episode.

    Args:
        server_url (str): Local test server.
        tmp_path (Path): Temporary directory.

    Returns:
        None
    """

    with pytest.raises(RuntimeError):
        run_episode(
            "successful_login", "wrong", tmp_path / "runs", server_url
        )
