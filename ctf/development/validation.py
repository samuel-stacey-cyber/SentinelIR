"""Validates local transport and parses explicit page fields for development capture."""

import re
from html.parser import HTMLParser
from urllib.parse import urlsplit


class CaptureError(RuntimeError):
    """The activity cannot be recorded as a verified development episode."""


def local_origin(
        value: str
) -> str:
    """
    Validate an HTTP IPv4 loopback origin without credentials or URL extras.

    Args:
        value (str): Local server address to validate and normalise.

    Returns:
        str: The normalised local origin, including its port.

    Raises:
        CaptureError: If the address is not a permitted loopback origin.
    """
    try:
        parsed = urlsplit(value)
        port = 80 if parsed.port is None else parsed.port

    except ValueError as exc:
        raise CaptureError("Invalid local server address.") from exc

    if (
        parsed.scheme != "http"
        or parsed.hostname != "127.0.0.1"
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
        or not 1 <= port <= 65535
    ):
        raise CaptureError("Use http://127.0.0.1:<port> only.")

    return f"http://127.0.0.1:{port}"


def expected_redirect(
        location: str,
        path: str,
        origin: str
) -> bool:
    """
    Check whether a redirect points to the expected local route.

    Args:
        location (str): Redirect Location header value.
        path (str): Expected relative redirect route.
        origin (str): Normalised local HTTP origin.

    Returns:
        bool: True when the location is the expected relative or absolute URL.
    """
    return location in (path, origin + path)


class Fields(HTMLParser):
    def __init__(self):
        """
        Initialise the HTML parser and collected form/account fields.

        Returns:
            None
        """
        super().__init__(convert_charrefs=True)
        self.tokens = []
        self.accounts = []

    def handle_starttag(
            self,
            tag: str,
            attrs: list[tuple[str, str | None]]
    ) -> None:
        """
        Collect CSRF values and explicitly identified account fields.

        Args:
            tag (str): HTML start-tag name.
            attrs (list[tuple[str, str | None]]): Tag attributes.

        Returns:
            None
        """
        attrs = dict(attrs)

        if (
            tag == "input"
            and attrs.get("name") == "csrf_token"
        ):
            self.tokens.append(
                attrs.get("value", "")
            )

        if attrs.get("id") == "signed-in-account":
            self.accounts.append(
                attrs.get("data-account", "")
            )


def page_field(
        page: str,
        field: str
) -> str:
    """
    Extract exactly one non-empty field from returned HTML.

    Args:
        page (str): HTML response to inspect.
        field (str): Parser collection to read: tokens or accounts.

    Returns:
        str: The decoded field value.

    Raises:
        CaptureError: If the selected field is absent, empty or ambiguous.
    """
    parser = Fields()
    parser.feed(page)
    values = getattr(parser, field)

    if len(values) != 1 or not values[0]:
        raise CaptureError(
            f"Expected one non-empty {field} field in the page."
        )

    return values[0]


def checked_id(
        value: str | None,
        kind: str
) -> str:
    """
    Validate a run or request identifier before using it in a capture.

    Args:
        value (str | None): Identifier read from a response header.
        kind (str): Identifier category: run or request.

    Returns:
        str: The validated identifier.

    Raises:
        CaptureError: If the identifier is missing or malformed.
    """
    pattern = (
        r"[0-9a-f]{32}"
        if kind == "run"
        else r"r[0-9]+"
    )

    if (
        value is None
        or re.fullmatch(pattern, value) is None
    ):
        raise CaptureError(
            f"Missing or malformed {kind} identifier."
        )

    return value
