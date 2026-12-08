"""Writes the website's access and authentication event logs."""

import json
import secrets
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4


from flask import Flask, current_app, g, request
from werkzeug.wrappers import Response


class EventLog:
    """Holds one run's identifiers and appends its events."""

    def __init__(
            self,
            runs_directory: Path
    ) -> None:
        self.run_id = uuid4().hex
        self.inputs = runs_directory / self.run_id / "inputs"
        self._request_count = 0
        self._sources: dict[str, str] = {}
        self._lock = Lock()

    def next_request_id(self) -> str:
        with self._lock:
            self._request_count += 1
            return f"r{self._request_count:03d}"

    def source_for(
            self,
            address: str
    ) -> str:
        """Replaces an address with a label that lasts for this run."""
        with self._lock:
            label = f"source-{len(self._sources) + 1:02d}"
            return self._sources.setdefault(address, label)

    def write(
            self,
            filename: str,
            row: dict[str, str | int]
    ) -> None:
        with self._lock:
            self.inputs.mkdir(parents=True, exist_ok=True)

            with (self.inputs / filename).open("a", encoding="utf-8") as log:
                print(json.dumps(row), file=log)


def common_fields() -> dict[str, str]:
    """
    Returns the fields that link both streams for this request.

    Returns:
        dict[str, str]: Run ID, request ID and timestamp.
    """
    return {
        "run_id": current_app.extensions["event_log"].run_id,
        "request_id": g.request_id,
        "timestamp": g.request_time
    }


def is_observer_request() -> None:
    """Checks for the observer's read of the protected page."""
    key = current_app.config["OBSERVER_KEY"]
    sent = request.headers.get("X-CTF-Observer", "")
    return (
        bool(key)
        and request.method == "GET"
        and request.path == "/account"
        and secrets.compare_digest(key.encode(), sent.encode())
    )


def start_request() -> None:
    """Gives the request its ID and timestamp."""
    g.observer = is_observer_request()
    if g.observer:
        return

    g.request_id = current_app.extensions["event_log"].next_request_id()
    g.request_time = datetime.now(timezone.utc).isoformat()


def record_access(
        response: Response
) -> Response:
    """
    Writes one access event without querying strings, bodies or cookies.

    Args:
        response (Response): Response about to be sent.

    Returns:
        Response: The response, with run and request ID headers added.
    """
    if g.observer:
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
    Writes the application's decision on one login attempt.

    Args:
        account (str): Fictional account name, or "unknown_account".
        outcome (str): "accepted" or "rejected".

    Returns:
        None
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
    Starts a new run and records every request.

    Args:
        app (Flask): Application being configured.

    Returns:
        None
    """
    app.extensions["event_log"] = EventLog(Path(app.config["RUNS_DIR"]))
    app.before_request(start_request)
    app.after_request(record_access)
