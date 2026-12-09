"""Flask request hooks and authentication event recording."""
import secrets
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, current_app, g, request
from werkzeug.wrappers import Response

from ctf.telemetry.writer import EventLog
from ctf.storage.database import get_session_epoch


def common_fields() -> dict[str, str]:
    """
    Returns the identifiers and timestamp shared by both event streams.

    Returns:
        dict[str, str]: The current run ID, request ID and request timestamp.
    """
    return {
        "run_id": current_app.extensions["event_log"].run_id,
        "request_id": g.request_id,
        "timestamp": g.request_time
    }


def is_observer_request() -> bool:
    """
    Identifies an authorised protected-page observation request.

    Returns:
        bool: True when the method, path and observer key match.
    """
    key = current_app.config["OBSERVER_KEY"]
    sent = request.headers.get("X-CTF-Observer", "")
    return (
        bool(key)
        and request.method == "GET"
        and request.path == "/account"
        and secrets.compare_digest(key.encode(), sent.encode())
    )


def start_request() -> None:
    """
    Prepares observer status or allocate the activity request ID and timestamp.

    Returns:
        None: Stores per-request state on Flask g.
    """
    g.observer = is_observer_request()
    if g.observer:
        return

    g.request_id = current_app.extensions["event_log"].next_request_id()
    g.request_time = datetime.now(timezone.utc).isoformat()


def record_access(
        response: Response
) -> Response:
    """
    Records sanitised activity or attach observer-only response metadata.

    Args:
        response (Response): Flask response about to be returned.

    Returns:
        Response: The response with the applicable identification headers.
    """
    if g.observer:
        response.headers["X-CTF-Observation"] = "protected-page-v1"
        response.headers["X-Run-ID"] = current_app.extensions["event_log"].run_id
        response.headers["X-CTF-Epoch"] = get_session_epoch()
        response.headers["Cache-Control"] = "no-store"
        return response

    event_log = current_app.extensions["event_log"]
    # The matched route, so unknown paths never copy visitor input.
    path = request.url_rule.rule if request.url_rule else "/unmatched"
    event_log.write("access.jsonl", {
        **common_fields(),
        "source": event_log.source_for(request.remote_addr or "unknown"),
        "method": request.method,
        "path": path,
        "status": response.status_code
    })
    response.headers["X-Run-ID"] = event_log.run_id
    response.headers["X-Request-ID"] = g.request_id
    return response


def record_login(
        account: str,
        outcome: str
) -> None:
    """
    Appends the application authentication decision for the current request.

    Args:
        account (str): Fictional account name, or unknown_account for an unrecognised name.
        outcome (str): Application decision: accepted or rejected.

    Returns:
        None: Writes one authentication event to the current run.
    """
    current_app.extensions["event_log"].write("auth.jsonl", {
        **common_fields(),
        "event": "login",
        "account": account,
        "outcome": outcome
    })


def init_app(
        app: Flask
) -> None:
    """
    Registers event logging state and Flask request hooks.

    Args:
        app (Flask): Application instance configured for the current operation.

    Returns:
        None: Configures logging for the application instance.
    """
    app.extensions["event_log"] = EventLog(Path(app.config["RUNS_DIR"]))
    app.before_request(start_request)
    app.after_request(record_access)
