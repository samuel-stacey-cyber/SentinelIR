"""Serves the local SentinelIR CTF website."""

from typing import Any

from flask import Flask, render_template

from ctf.config import build_defaults
from ctf.storage import database as db
from ctf.routes import auth
from ctf.telemetry import hooks as event_logging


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
    app.config.from_mapping(build_defaults(app.instance_path))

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
            str: The rendered home page HTML.
        """

        return render_template("home.html")

    return app
