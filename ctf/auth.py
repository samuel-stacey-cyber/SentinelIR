"""Handles website login and the protected account page."""

import secrets

from flask import (
    Blueprint,
    abort,
    redirect,
    render_template,
    request,
    session,
    url_for
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.wrappers import Response

from ctf.db import get_user_by_username


bp = Blueprint("auth", __name__)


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


@bp.route("/login", methods=["GET", "POST"])
def login() -> str | Response:
    """
    Shows the login form and checks submitted credentials.

    Returns:
        str | Response: The login page, or a redirect after success.
    """
    error = None

    if request.method == "POST":
        expected = session.get("csrf_token", "")
        submitted = request.form.get("csrf_token", "")

        if not expected or not secrets.compare_digest(
            expected.encode(), submitted.encode()
        ):
            abort(400)

        user = get_user_by_username(request.form.get("username", ""))
        stored_hash = user["password_hash"] if user else DUMMY_HASH
        password_matches = check_password_hash(
            stored_hash, request.form.get("password", "")
        )

        if user is not None and password_matches:
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("auth.account"))

        session.pop("user_id", None)
        session.pop("username", None)
        error = "Incorrect username or password."

    return render_template(
        "login.html",
        error=error,
        csrf_token=csrf_token()
    )


@bp.get("/account")
def account() -> str | Response:
    """
    Shows the protected page to signed-in users only.

    Returns:
        str | Response: The account page, or a redirect to the login page.
    """
    if "user_id" not in session:
        return redirect(url_for("auth.login"))

    return render_template("account.html", username=session["username"])
