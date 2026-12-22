"""Exercise the exact offline replay thresholds without a server."""
import json
from datetime import datetime, timedelta, timezone

import pytest


@pytest.mark.parametrize("seconds, count, expected", [
    (10, 5, 1), (10.001, 5, 0), (9, 4, 0), (9, 6, 1),
])
def test_exact_rule_boundaries(
        seconds,
        count,
        expected,
        tmp_path
):
    """
    Check threshold and window boundaries using
        explicitly synthetic timestamps.

    Args:
        seconds (float): Total interval between the first
            and last synthetic submissions.
        count (int): Number of synthetic login submissions.
        expected (int): Expected number of findings at this boundary.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Asserts the expected number of replay findings.
    """
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    access = tmp_path / "access.jsonl"
    events = [dict(
        run_id="synthetic-boundary",
        request_id=f"r{i}",
        timestamp=(
            start + timedelta(seconds=i * seconds / (count-1))
        ).isoformat(),
        source="source-01",
        method="POST",
        path="/login",
        status=200)
        for i in range(count)
    ]
    access.write_text("".join(json.dumps(
        row) + "\n"
        for row in events
    ))
