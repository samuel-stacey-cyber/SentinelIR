from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient
from threading import Thread
from werkzeug.serving import make_server

from ctf.storage.database import init_db
from ctf.web import create_app


@pytest.fixture
def app(
        tmp_path: Path
) -> Flask:
    """
    Create a test application with a temporary database and run directory.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        Flask: The configured application with seeded fictional accounts.
    """
    application = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "ctf.sqlite3"),
        "RUNS_DIR": str(tmp_path / "runs")
    })

    with application.app_context():
        init_db()

    return application


@pytest.fixture
def client(
        app: Flask
) -> FlaskClient:
    """
    Create a Flask test client for the isolated application.

    Args:
        app (Flask): Application instance configured for the current operation.

    Returns:
        FlaskClient: A client with its own test session.
    """
    return app.test_client()


@pytest.fixture
def server_url(
    app
):
    """
    Serves the test application on a temporary loopback port.

    Shuts down the server and closes its socket when the fixture finishes.

    Args:
        app (Flask): Application instance configured for the current operation.

    Yields:
        str: The local HTTP origin of the running test server.
    """
    app.config["OBSERVER_KEY"] = "test-observer"
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        yield f"http://127.0.0.1:{server.server_port}"

    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
