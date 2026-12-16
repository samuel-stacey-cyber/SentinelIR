"""Development checks for the fictional library journey."""
import pytest

from ctf.development.validation import page_field


@pytest.mark.parametrize("path", ["/", "/login"])
def test_public_shell(
    client,
    path
):
    """
    Check the shared exercise notice and keyboard navigation targets.

    Args:
        client (FlaskClient): Isolated browser session supplied by pytest.
        path (str): Public page to inspect.

    Returns:
        None: Assertions check the notice, landmarks and current page.
    """
    response = client.get(path)
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Marlowe Community Library" in html
    assert "Fictional exercise" in html
    assert html.index('href="#main"') < html.index("<nav")
    assert html.count('id="main"') == 1
    assert html.count('aria-current="page"') == 1
    assert "The Moonstone" not in html
    assert "/play" not in html


def test_start_signed_out(
    client
):
    """
    Follow the public task entry through the protected account route.

    Args:
        client (FlaskClient): Fresh signed-out client supplied by pytest.

    Returns:
        None: Assertions check the entry target and redirect to login.
    """
    home = client.get("/").get_data(as_text=True)
    assert 'href="/account">Check my reservation</a>' in home
    response = client.get("/account")
    assert response.status_code == 302
    assert response.location.endswith("/login")
    page = client.get("/login").get_data(as_text=True)
    assert page_field(page, "tokens")


def submit_card(
    client,
    password
):
    """
    Submit the development account using the token from the rendered form.

    Args:
        client (FlaskClient): Isolated client that retains the form session.
        password (str): Fictional fixture password for this test.

    Returns:
        TestResponse: Response to the form submission before any redirect.

    Raises:
        CaptureError: The form has no unique non-empty token.
    """
    page = client.get("/login").get_data(as_text=True)
    return client.post("/login", data={
        "username": "test_account",
        "password": password,
        "csrf_token": page_field(page, "tokens"),
    })


def test_login_help(
    client
):
    """
    Check labels and generic feedback on an unsuccessful submission.

    Args:
        client (FlaskClient): Isolated client supplied by pytest.

    Returns:
        None: Assertions check the feedback and protected content boundary.
    """
    response = submit_card(client, "wrong")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'aria-describedby="login-help login-error"' in html
    assert 'role="alert"' in html
    assert "Incorrect username or password." in html
    for field in ("username", "password"):
        assert f'for="{field}"' in html
        assert f'id="{field}"' in html
    assert "The Moonstone" not in html
    assert client.get("/account").status_code == 302


def test_reservation(
    client
):
    """
    Confirm that the account page preserves the existing observation fields.

    Args:
        client (FlaskClient): Isolated client supplied by pytest.

    Returns:
        None: Assertions check the identity, reservation and sign-out form.

    Raises:
        CaptureError: The protected page lacks a unique account or token.
    """
    response = submit_card(client, "fixture_password")
    assert response.status_code == 302
    assert response.location.endswith("/account")
    account = client.get("/account")
    html = account.get_data(as_text=True)
    assert account.cache_control.no_store
    assert page_field(html, "accounts") == "test_account"
    assert html.count("The Moonstone — Ready for collection") == 1
    assert 'method="post" action="/logout"' in html
    assert page_field(html, "tokens")
