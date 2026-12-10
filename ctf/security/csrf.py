"""Session-bound form tokens."""

import secrets

from flask import abort, request, session


def csrf_token() -> str:
    """
    Returns this session's form token, creating it if needed.

    Returns:
        str: Token to place in a hidden form field.
    """
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)

    return session["csrf_token"]


def require_csrf_token() -> None:
    """
    Stops a form submission whose token does not match the session.

    Returns:
        None: Aborts with status 400 on a missing or wrong token.
    """
    expected = session.get("csrf_token", "")
    submitted = request.form.get("csrf_token", "")

    if not expected or not secrets.compare_digest(
        expected.encode(), submitted.encode()
    ):
        abort(400)
