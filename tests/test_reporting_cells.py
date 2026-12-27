"""Check visible failed-login values independently of log parsing."""
import re
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.reporting.statistics import Statistics
from app.utils.formatting import http_display_values


@pytest.mark.parametrize("severity, code", [
    ("HIGH", 401),
    ("MEDIUM", 403),
    ("LOW", None),
])
def test_failed_login_cells(
    severity,
    code,
    capsys
):
    """
    Verify that the final two cells preserve separate status and severity values.

    Args:
        severity (str): Expected severity label.
        code (int | None): HTTP status or an absent value.
        capsys (pytest.CaptureFixture): Captured terminal output.

    Returns:
        None: Checks the visible row after removing colour codes.
    """
    entry = SimpleNamespace(
        service="HTTP", user="reader", ip="192.0.2.5",
        method="POST", path="/login", status_code=code, severity=severity
    )
    reporter = Mock(spec=Statistics)
    reporter.get_failed_logins.return_value = [entry]
    Statistics.print_failed_logins(reporter)
    text = re.sub(r"\x1b\[[0-9;]*m", "", capsys.readouterr().out)
    row, = [
        line for line in text.splitlines()
        if entry.ip in line
    ]
    assert row.split()[-2:] == [
        str(code)
        if code is not None else "-",
        severity
    ]


@pytest.mark.parametrize("method, path, code, expected", [
    (None, None, None, ("-", "-", "-")),
    ("", "", 0, ("-", "-", 0)),
    ("GET", "/", "200", ("GET", "/", "200")),
    ("POST", "/login", 401, ("POST", "/login", 401)),
    (None, "/account", 302, ("-", "/account", 302)),
])
def test_http_display_values(
    method,
    path,
    code,
    expected
):
    """
    Check missing HTTP fields independently and preserve supplied status codes.

    Args:
        method (str | None): Recorded request method.
        path (str | None): Recorded request path.
        code (int | str | None): Status supplied by the log entry.
        expected (tuple): Expected values before table formatting.

    Returns:
        None: Checks the exact values and status code type.
    """
    values = http_display_values(method, path, code)
    assert values == expected
    assert type(values[2]) is type(expected[2])
