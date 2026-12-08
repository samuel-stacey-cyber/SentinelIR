import json
from pathlib import Path

from flask import Flask
from flask.testing import FlaskClient


def read_log(app: Flask, name: str) -> list[dict]:
    path = app.extensions["event_log"].inputs / name
    return [json.loads(line) for line in path.read_text().splitlines()]


def attempt(client: FlaskClient, username: str, password: str) -> None:
    client.get("/login")

    with client.session_transaction() as session:
        token = session["csrf_token"]

    client.post("/login", data={
        "csrf_token": token, "username": username, "password": password,
    })


def test_streams_link_by_unique_request_id(
    app: Flask, client: FlaskClient
) -> None:
    attempt(client, "test_account", "wrong-secret")
    attempt(client, "test_account", "fixture_password")

    access = read_log(app, "access.jsonl")
    auth = read_log(app, "auth.jsonl")
    by_id = {row["request_id"]: row for row in access}

    assert len(by_id) == len(access) == 4
    assert [row["outcome"] for row in auth] == ["rejected", "accepted"]

    for row in auth:
        match = by_id[row["request_id"]]
        assert (match["method"], match["path"]) == ("POST", "/login")
        assert match["run_id"] == row["run_id"]
        assert match["timestamp"] == row["timestamp"]


def test_logs_leave_out_sensitive_input(
    app: Flask, client: FlaskClient, tmp_path: Path
) -> None:
    attempt(client, "typed-secret", "another-secret")
    client.get("/missing-secret?token=query-secret")

    with client.session_transaction() as session:
        token = session["csrf_token"]

    text = "".join(
        path.read_text() for path in tmp_path.glob("runs/*/inputs/*.jsonl")
    )

    assert "secret" not in text
    assert token not in text
    assert "127.0.0.1" not in text
    assert read_log(app, "auth.jsonl")[0]["account"] == "unknown_account"
    assert read_log(app, "access.jsonl")[-1]["path"] == "/unmatched"
