"""Serves the local SentinelIR CTF website."""

import os
import secrets
from pathlib import Path
from typing import Any

from flask import Flask, render_template

from ctf import db, auth, event_logging


def create_app(
        test_config: dict[str, Any] | None = None
) -> Flask:
    """
    Creates and configures the CTF application.

    Args:
        test_config (dict[str, Any] | None): Settings that override defaults.
            Defaults to None.

    Returns:
        Flask: The configured application.
    """

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("CTF_SECRET_KEY") or secrets.token_hex(32),
        DATABASE=os.environ.get(
            "CTF_DATABASE", str(Path(app.instance_path) / "ctf.sqlite3")
        ),
        RUNS_DIR=os.environ.get(
            "CTF_RUNS_DIR", str(Path(app.instance_path) / "runs")
        ),
        OBSERVER_KEY=os.environ.get("CTF_OBSERVER_KEY"),
        SESSION_COOKIE_SAMESITE="Lax"
    )

    if test_config is not None:
        app.config.update(test_config)

    event_logging.init_app(app)
    db.init_app(app)
    app.register_blueprint(auth.bp)

    @app.get("/")
    def home() -> str:
        """
        Renders the CTF home page.

        Returns:
            str: _description_
        """

        return render_template("home.html")

    return app
