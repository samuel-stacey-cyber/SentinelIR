import pytest
from flask import Flask
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from ctf.db import get_db, init_db


def log_in(
        client: FlaskClient,
        username: str,
        password: str
) -> TestResponse:
    client.get("/login")

    with client.session_transaction() as session:
        token = session["csrf_token"]

    return client.post("/login", data={
        "csrf_token": token,
        "username": username,
        "password": password
    })


@pytest.mark.parametrize("path", ["/", "/login"])
def test_public_pages_load(
    client: FlaskClient,
    path: str
) -> None:
    assert client.get(path).status_code == 200


def test_seeding_twice_keeps_hashed_unique_accounts(
        app: Flask
) -> None:
    with app.app_context():
        init_db()
        rows = get_db().execute("SELECT * FROM accounts").fetchall()

    assert len(rows) == 3
    assert all(row["password_hash"].startswith("scrypt:") for row in rows)


def test_signed_out_account_redirects(
        client: FlaskClient
) -> None:
    response = client.get("/account")
    assert response.status_code == 302
    assert response.location.endswith("/login")


def test_correct_password_signs_in(client: FlaskClient) -> None:
    response = log_in(client, "test_account", "fixture_password")
    assert response.location.endswith("/account")
    assert b"Signed in as test_account." in client.get("/account").data


@pytest.mark.parametrize("username", ["test_account", "nobody"])
def test_bad_login_is_rejected(client: FlaskClient, username: str) -> None:
    response = log_in(client, username, "wrong")
    assert response.status_code == 200
    assert b"Incorrect username or password." in response.data
    assert client.get("/account").status_code == 302


def test_post_without_token_is_refused(client: FlaskClient) -> None:
    response = client.post("/login", data={
        "username": "test_account", "password": "fixture_password",
    })
    assert response.status_code == 400
    assert client.get("/account").status_code == 302


def test_clients_do_not_share_a_session(app: Flask) -> None:
    first, second = app.test_client(), app.test_client()
    log_in(first, "test_account", "fixture_password")
    assert first.get("/account").status_code == 200
    assert second.get("/account").status_code == 302
