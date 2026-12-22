"""HTTP transport used by the local development runner."""
from collections.abc import Mapping
from http.cookiejar import CookieJar
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import (
    HTTPRedirectHandler,
    HTTPCookieProcessor,
    OpenerDirector,
    ProxyHandler,
    Request,
    build_opener,
)

from ctf.development.validation import CaptureError


class NoRedirect(HTTPRedirectHandler):
    """Returns redirects to the caller so every request ID is seen."""

    def redirect_request(
            self,
            *args: object
    ) -> None:
        """
        Prevent urllib from automatically following a redirect.

        Args:
            *args (object): Redirect arguments, intentionally ignored.

        Returns:
            None: Leaves the redirect response available to the caller.
        """
        return None


def fresh_client() -> OpenerDirector:
    """
    Creates a local client with independent session cookies.

    Returns:
        OpenerDirector: Client with a new cookie jar.
    """
    return build_opener(
        ProxyHandler({}),
        HTTPCookieProcessor(CookieJar()),
        NoRedirect()
    )


def send(
        opener: OpenerDirector,
        url: str,
        data: dict[str, str] | None = None,
        headers: dict[str, str] | None = None
) -> tuple[int, Mapping[str, str], str]:
    """
    Sends one HTTP request without automatically following redirects.

    Args:
        opener (OpenerDirector): HTTP client holding cookies and redirect behaviour.
        url (str): HTTP address under inspection.
        data (dict[str, str] | None): Optional form fields. A non-None
            value makes the request a POST. Defaults to None.
        headers (dict[str, str] | None): Optional extra request headers.
            Defaults to None.

    Returns:
        tuple[int, Mapping[str, str], str]: Status code, response headers
            and decoded page text.

    Raises:
        CaptureError: If the local server cannot be reached.
    """
    body = urlencode(data).encode() if data else None
    request = Request(url, data=body, headers=headers or {})

    try:
        response = opener.open(request, timeout=10)

    except HTTPError as error:
        response = error

    except (URLError, TimeoutError, OSError) as error:
        raise CaptureError(
            "Cannot reach the local CTF server"
        ) from error

    with response:
        return (
            response.status,
            response.headers,
            response.read().decode(),
        )
