def check_login(
        username: str,
        password: str
) -> bool:
    """
    Check the supplied credentials against the fictional account.

    Args:
        username (str): Submitted fictional account name.
        password (str): Submitted test password.

    Returns:
        bool: True if both credentials match, otherwise False.
    """
    return username == "test_account" and password == "fixture_password"
