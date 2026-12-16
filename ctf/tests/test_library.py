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
