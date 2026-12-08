"""Handles website login, logout and the protected account page."""

import secrets

from flask import (
    Blueprint,
    abort,
    make_response,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.wrappers import Response

from ctf.db import get_session_epoch, get_user_by_username
from ctf.event_logging import record_login


bp = Blueprint("auth", __name__)

# Checked for unknown usernames so both failures do similar work.
DUMMY_HASH = generate_password_hash("not_a_real_account")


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


def is_signed_in() -> bool:
    """
    Checks for a login made since the last database reset.

    Returns:
        bool: True if the session is still valid.
    """
    return (
        "user_id" in session
        and session.get("epoch") == get_session_epoch()
    )


@bp.route("/login", methods=["GET", "POST"])
def login() -> str | Response:
    """
    Shows the login form and checks submitted credentials.

    Returns:
        str | Response: The login page, or a redirect after success.
    """
    error = None

    if request.method == "POST":
        require_csrf_token()

        user = get_user_by_username(request.form.get("username", ""))
        stored_hash = user["password_hash"] if user else DUMMY_HASH
        password_matches = check_password_hash(
            stored_hash, request.form.get("password", "")
        )

        accepted = user is not None and password_matches
        record_login(
            user["username"] if user else "unknown_account",
            "accepted" if accepted else "rejected"
        )

        if accepted:
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["epoch"] = get_session_epoch()
            return redirect(url_for("auth.account"))

        session.pop("user_id", None)
        session.pop("username", None)
        error = "Incorrect username or password."

    return render_template(
        "login.html", error=error, csrf_token=csrf_token()
    )

@bp.get("/account")
def account() -> Response:
    """
    Shows the protected page to signed-in users only.

    Returns:
        Response: The account page, or a redirect to the login page.
    """
    if not is_signed_in():
        return redirect(url_for("auth.login"))

    response = make_response(render_template(
        "account.html",
        username=session["username"],
        csrf_token=csrf_token(),
    ))
    # Stops the Back button showing a stored copy after logout.
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.post("/logout")
def logout() -> Response:
    """
    Ends this browser's session.

    Returns:
        Response: Redirect to the home page.
    """
    require_csrf_token()
    session.clear()
    return redirect(url_for("home"))
