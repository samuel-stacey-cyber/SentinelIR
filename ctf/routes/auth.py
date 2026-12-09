"""Login, account and logout routes."""
from flask import Blueprint, make_response, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.wrappers import Response
from ctf.storage.database import get_session_epoch, get_user_by_username
from ctf.security.csrf import csrf_token, require_csrf_token
from ctf.security.sessions import is_signed_in
from ctf.telemetry.hooks import record_login

bp = Blueprint("auth", __name__)


DUMMY_HASH = generate_password_hash("not_a_real_account")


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
