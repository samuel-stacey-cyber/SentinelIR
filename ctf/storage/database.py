"""Stores the fictional CTF accounts in SQLite."""

import secrets
import sqlite3
from pathlib import Path

import click
from flask import Flask, current_app, g
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash


# Fictional test credentials only. Never put real passwords here.
FICTIONAL_ACCOUNTS = (
    ("test_account", "fixture_password"),
    ("alex_demo", "demo_password_1"),
    ("sam_demo", "demo_password_2"),
    ("casey_demo", "demo_password_3"),
    ("jordan_demo", "demo_password_4"),
)


def get_db() -> sqlite3.Connection:
    """
    Opens one database connection for the current request.

    Returns:
        sqlite3.Connection: Connection whose rows allow access by column name.
    """
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row

    return g.db


def close_db(error: BaseException | None = None) -> None:
    """
    Closes the request's database connection, if one was opened.

    Args:
        error (BaseException | None): Unhandled error passed in by Flask.

    Returns:
        None
    """
    connection = g.pop("db", None)

    if connection is not None:
        connection.close()


def get_user_by_username(username: str) -> sqlite3.Row | None:
    """
    Looks up one fictional account.

    Args:
        username (str): Submitted account name.

    Returns:
        sqlite3.Row | None: The account, or None if it does not exist.
    """
    return get_db().execute(
        "SELECT id, username, password_hash FROM accounts WHERE username = ?",
        (username,),
    ).fetchone()


def get_session_epoch() -> str:
    """
    Reads the value that ties sessions to the current database state.

    Returns:
        str: Random value that changes on every reset.
    """
    return get_db().execute(
        "SELECT value FROM meta WHERE key = 'session_epoch'"
    ).fetchone()["value"]


def init_db() -> None:
    """
    Creates the table and adds any missing fictional accounts.

    Returns:
        None: Existing accounts are left unchanged.
    """
    Path(current_app.config["DATABASE"]).parent.mkdir(
        parents=True, exist_ok=True
    )
    connection = get_db()

    with current_app.open_resource("storage/schema.sql") as schema:
        connection.executescript(schema.read().decode("utf-8"))

    with connection:
        connection.execute(
            "INSERT OR IGNORE INTO meta (key, value) "
            "VALUES ('session_epoch', ?)",
            (secrets.token_hex(16),),
        )
        for username, password in FICTIONAL_ACCOUNTS:
            connection.execute(
                "INSERT OR IGNORE INTO accounts (username, password_hash) "
                "VALUES (?, ?)",
                (username, generate_password_hash(password)),
            )


def reset_db() -> None:
    """
    Restores the starting accounts and ends all existing sessions.

    Returns:
        None: Any change to the accounts or meta tables is discarded.
    """
    get_db().executescript(
        "DROP TABLE IF EXISTS accounts; DROP TABLE IF EXISTS meta;"
    )
    init_db()


@click.command("init-db")
@with_appcontext
def init_db_command() -> None:
    """Creates and seeds the CTF database."""
    init_db()
    click.echo("CTF database ready.")


@click.command("reset-db")
@with_appcontext
def reset_db_command() -> None:
    """Resets the CTF accounts and sessions."""
    reset_db()
    click.echo("CTF database reset.")


def init_app(app: Flask) -> None:
    """
    Registers database clean-up and the database commands.

    Args:
        app (Flask): Application being configured.

    Returns:
        None
    """
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(reset_db_command)
