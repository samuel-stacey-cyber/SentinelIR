"""Check two local fictional sessions with independent runtime storage."""
import json

import pytest

from ctf.development.validation import page_field
from ctf.storage.database import init_db, reset_db
from ctf.web import create_app


def isolated_app(
        folder
):
    """
    Initialise a disposable database and capture directory.

    Args:
        folder (Path): New private runtime directory beneath tmp_path.

    Returns:
        Flask: Test application with an independently seeded database.

    Raises:
        OSError: The runtime folder cannot be created.
    """
    folder.mkdir(mode=0o700)
    app = create_app({
        "TESTING": True,
        "DATABASE": str(folder / "library.sqlite3"),
        "RUNS_DIR": str(folder / "runs"),
        "OBSERVER_KEY": None,
    })
    with app.app_context():
        init_db()
    return app


def signed_client(
        app
):
    """
    Open a fresh fictional session and confirm the protected page.

    Args:
        app (Flask): Disposable development application.

    Returns:
        FlaskClient: Signed-in test client with its own cookies.

    Raises:
        CaptureError: A required page field cannot be read.
    """
    client = app.test_client()
    login = client.get("/login").get_data(as_text=True)
    response = client.post("/login", data={
        "username": "test_account",
        "password": "fixture_password",
        "csrf_token": page_field(login, "tokens"),
    })
    assert response.status_code == 302
    account = client.get("/account").get_data(as_text=True)
    assert page_field(account, "accounts") == "test_account"
    return client


def test_adjacent_sessions(
        tmp_path
):
    """
    Verify separation of adjacent runs and the effect of one database reset.

    Args:
        tmp_path (Path): Disposable root supplied by pytest.

    Returns:
        None: Checks run identity, separate logs and the unaffected session.
    """
    left = isolated_app(tmp_path / "left")
    right = isolated_app(tmp_path / "right")
    first = signed_client(left)
    second = signed_client(right)
    inputs = [
        app.extensions["event_log"].inputs
        for app in (left, right)
    ]
    assert inputs[0].is_relative_to(tmp_path / "left")
    assert inputs[1].is_relative_to(tmp_path / "right")
    ids = set()
    for folder in inputs:
        web = (folder / "access.jsonl").read_text()
        auth = (folder / "auth.jsonl").read_text()
        assert "fixture_password" not in web + auth
        record, = [
            json.loads(line)
            for line in auth.splitlines()
        ]
        assert record["outcome"] == "accepted"
        ids.add(record["run_id"])
        assert {
            json.loads(line)["run_id"]
            for line in web.splitlines()
        } == {record["run_id"]}
    assert len(ids) == 2
    saved = {
        p: p.read_bytes()
        for p in inputs[1].glob("*.jsonl")
    }
    with left.app_context():
        reset_db()
    assert first.get("/account").status_code == 302
    assert saved == {p: p.read_bytes() for p in inputs[1].glob("*.jsonl")}
    assert second.get("/account").status_code == 200


@pytest.mark.parametrize("path", [
    "/library/.sqlite3", "/runs/", "/inputs/access.jsonl", "/evaluation/labels.jsonl",
])
def test_runtime_paths(
    client,
    path
):
    """
    Check that the application does not serve four representative runtime paths.

    Args:
        client (FlaskClient): Local test client supplied by pytest.
        path (str): Requested application path.

    Returns:
        None: Each representative path must return a missing-page response.
    """
    assert client.get(path).status_code == 404
