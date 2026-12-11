"""Check session validity against the database reset epoch."""

from flask import session

from ctf.storage.database import get_session_epoch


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
