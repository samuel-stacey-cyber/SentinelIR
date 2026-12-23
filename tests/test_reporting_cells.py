"""Check visible failed-login values independently of log parsing."""
import re
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.reporting.statistics import Statistics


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
