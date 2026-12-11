"""Regression checks for the modular CTF and database command entry points."""
from pathlib import Path

from ctf.storage.database import FICTIONAL_ACCOUNTS, get_db
from ctf.development.runner import DEFAULT_RUNS
from ctf import dev_capture, login, runner, scenario_fixture
from ctf.development.fixtures import capture, scenarios


def test_cli_init_and_reset_without_outer_app_context(app):
    runner = app.test_cli_runner()
    for command in ("init-db", "init-db"):
        result = runner.invoke(args=[command])
        assert result.exit_code == 0, result.output
    with app.app_context():
        assert (
            get_db()
            .execute("SELECT COUNT(*) FROM accounts")
            .fetchone()[0]
            == len(FICTIONAL_ACCOUNTS)
        )
    client = app.test_client()
    client.get("/login")
    with client.session_transaction() as session:
        token = session["csrf_token"]
    client.post(
        "/login",
        data={
            "username": "test_account",
            "password": "fixture_password",
            "csrf_token": token,
        },
    )
    assert client.get("/account").status_code == 200
    result = runner.invoke(args=["reset-db"])
    assert result.exit_code == 0, result.output
    assert client.get("/account").status_code == 302
    with app.app_context():
        assert (
            get_db()
            .execute("SELECT COUNT(*) FROM accounts")
            .fetchone()[0]
            == len(FICTIONAL_ACCOUNTS)
        )


def test_compatibility_exports_and_runtime_path():
    assert dev_capture.capture is capture.capture
    assert dev_capture.Session is capture.Session
    assert scenario_fixture.capture_variant is scenarios.capture_variant
    assert login.check_login("test_account", "fixture_password")
    assert callable(runner.run_episode)
    assert DEFAULT_RUNS == Path(__file__).resolve().parents[2] / "instance" / "runs"


def test_schema_still_uses_ctf_resource_root(app):
    with app.open_resource("storage/schema.sql") as resource:
        assert b"CREATE TABLE IF NOT EXISTS accounts" in resource.read()
    assert client_status(app, "/") == 200
    assert client_status(app, "/login") == 200


def client_status(app, path):
    return app.test_client().get(path).status_code
