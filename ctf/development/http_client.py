"""HTTP transport used by the local development runner."""
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, OpenerDirector, Request

class NoRedirect(HTTPRedirectHandler):
    """Returns redirects to the caller so every request ID is seen."""

    def redirect_request(
            self,
            *args: object
    ) -> None:
        """
        Stops urllib following a redirect.

        Args:
            *args (object): Redirect details, which are ignored.

        Returns:
            None: Leaves the redirect response for the caller.
        """
        return None


def send(
        opener: OpenerDirector,
        url: str,
        data: dict[str, str] | None = None,
        headers: dict[str, str] | None = None
) -> tuple[int, dict, str]:
    """
    Sends one request without following redirects.

    Args:
        opener (OpenerDirector): Client that holds the cookies.
        url (str): Full local address.
        data (dict[str, str] | None): Form fields. Makes the request a POST.
            Defaults to None.
        headers (dict[str, str] | None): Extra request headers.
            Defaults to None.

    Returns:
        tuple[int, dict, str]: Status, response headers and page text.
    """
    body = urlencode(data).encode() if data else None
    request = Request(url, data=body, headers=headers or {})

    try:
        response = opener.open(request, timeout=10)
    except HTTPError as error:
        response = error

    with response:
        return (
            response.status,
            response.headers,
            response.read().decode()
        )
