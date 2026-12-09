from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient

from ctf.storage.database import init_db
from ctf.web import create_app


@pytest.fixture
def app(
    tmp_path: Path
) -> Flask:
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
    return app.test_client()
