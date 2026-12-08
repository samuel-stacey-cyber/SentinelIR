"""Stores the fictional CTF accounts in SQLite."""

import sqlite3
from pathlib import Path

import click
from flask import Flask, current_app, g
from werkzeug.security import generate_password_hash
from flask.cli import with_appcontext


FICTIONAL_ACCOUNTS = (
    ("test_account", "fixture_password"),
    ("alex_demo", "demo_password_1"),
    ("dan_demo", "demo_password_2"),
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


def close_db(
        error: BaseException | None = None
) -> None:
    """
    Closes the request's database connection, if one was opened.

    Args:
        error (BaseException | None): Unhandled error passed in by Flask.
            Defaults to None.

    Returns:
        None
    """
    connection = g.pop("db", None)

    if connection is not None:
        connection.close()


def get_user_by_username(
        username: str
) -> sqlite3.Row | None:
    """
    Looks up one fictional account.

    Args:
        username (str): Submitted account name.

    Returns:
        sqlite3.Row | None: The account, or None if it does not exist.
    """
    return get_db().execute(
        "SELECT id, username, password_hash FROM accounts WHERE username = ?",
        (username,)
    ).fetchone()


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

    with current_app.open_resource("schema.sql") as schema:
        connection.executescript(schema.read().decode("utf-8"))

    with connection:
        for username, password in FICTIONAL_ACCOUNTS:
            connection.execute(
                "INSERT OR IGNORE INTO accounts (username, password_hash) "
                "VALUES (?, ?)",
                (username, generate_password_hash(password))
            )


@click.command("init-db")
@with_appcontext
def init_db_command() -> None:
    """
    Creates and seeds the CTF database.

    Returns:
        None
    """
    init_db()
    click.echo("CTF database ready.")


def init_app(
        app: Flask
) -> None:
    """
    Registers database clean-up and the init-db command.

    Args:
        app (Flask): Application being configured.

    Returns:
        None
    """
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
