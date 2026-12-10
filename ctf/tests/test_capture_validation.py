"""Capture failures must not silently become verified signed-out labels."""
import json
import pytest

from ctf.development import runner
from ctf.development.validation import (
    CaptureError,
    local_origin,
    page_field
)
from ctf.storage.database import reset_db


@pytest.mark.parametrize("url", [
    "https://127.0.0.1",
    "http://example.com",
    "http://localhost:5000",
    "http://127.0.0.1:0",
    "http://127.0.0.1/path",
    "http://user@127.0.0.1",
    "http://127.0.0.1?x=1",
    "http://127.0.0.1:65536",
])
def test_only_explicit_loopback_origins(
    url: str
) -> None:
    """
    Checks that unsupported destinations and invalid local origins are rejected.

    Args:
        url (str): HTTP address under inspection.

    Returns:
        None: Asserts that origin validation raises CaptureError.
    """
    with pytest.raises(CaptureError):
        local_origin(url)


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:1",
        "http://127.0.0.1:65535",
    ],
)
def test_valid_loopback_port_boundaries(
        url: str
) -> None:
    """
    Checks that the inclusive valid TCP port boundaries are accepted.

    Args:
        url (str): Valid loopback origin at a TCP port boundary.

    Returns:
        None: Asserts that the origin is returned unchanged.
    """
    assert local_origin(url) == url


@pytest.mark.parametrize("html", [
    "", '<input name="csrf_token" value="">',
    '<input name="csrf_token" value="a"><input name="csrf_token" value="b">',
])
def test_missing_or_ambiguous_token_is_not_accepted(
    html: str
) -> None:
    """
    Checks that absent, empty or duplicate form tokens are rejected.

    Args:
        html (str): Malformed or ambiguous form markup to test.

    Returns:
        None: Asserts that field parsing raises CaptureError.
    """
    with pytest.raises(CaptureError):
        page_field(html, "tokens")


@pytest.mark.parametrize("fault", [
    "run", "request", "duplicate", "token", "observer", "server_error", "reset",
])
def test_faults_abort_without_success_labels(
    fault: str,
    server_url: str,
    app,
    tmp_path,
    monkeypatch
) -> None:
    """
    Inject a capture fault and check that no verified label is written.

    Args:
        fault (str): Evidence or transport fault to inject.
        server_url (str): Origin supplied by the running local-server fixture.
        app (Flask): Application instance configured for the current operation.
        tmp_path (Path): Temporary directory supplied by pytest.
        monkeypatch (pytest.MonkeyPatch): Fixture for temporarily replacing the runner transport.

    Returns:
        None: Assertions verify failure handling and label absence.
    """
    original, last_id, observations = runner.send, None, 0

    def broken(
            opener,
            url,
            data=None,
            headers=None
    ):
        """
        Inject the selected fault into otherwise real HTTP responses.

        Args:
            opener (OpenerDirector): HTTP client holding cookies and
                redirect behaviour.
            url (str): HTTP address under inspection.
            data (dict[str, str] | None): Optional form fields.
                Defaults to None.
            headers (dict[str, str] | None): Optional request headers.
                Defaults to None.

        Returns:
            tuple[int, Mapping[str, str], str]: Modified response used by
                the test.
        """
        nonlocal last_id, observations
        observing = bool(headers and "X-CTF-Observer" in headers)

        if observing:
            observations += 1

            if fault == "reset" and observations == 2:
                with app.app_context():
                    reset_db()

        status, response_headers, page = original(opener, url, data, headers)

        if not observing:
            if fault == "run":
                response_headers.replace_header("X-Run-ID", "f" * 32)

            if fault == "request":
                del response_headers["X-Request-ID"]

            if fault == "duplicate" and last_id:
                response_headers.replace_header("X-Request-ID", last_id)

            last_id = response_headers.get("X-Request-ID")
            if fault == "token" and data is None:
                page = "<html>missing form</html>"

        elif observations == 2:
            if fault == "observer":
                del response_headers["X-CTF-Observation"]

            if fault == "server_error":
                status, page = 500, "server error"

        return status, response_headers, page

    monkeypatch.setattr(runner, "send", broken)
    with pytest.raises(CaptureError):
        runner.run_episode(
            "successful_login",
            "test-observer",
            tmp_path / "runs",
            server_url
        )
    assert not list(
        (tmp_path / "runs").glob("*/evaluation/labels.jsonl")
    )


def test_reset_between_episodes_keeps_run_but_changes_sessions(
        server_url,
        app,
        tmp_path
):
    """
    Check that separate episodes remain traceable across a database reset.

    Args:
        server_url (str): Origin supplied by the running local-server fixture.
        app (Flask): Application instance configured for the current operation.
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions verify episode IDs, request uniqueness and input separation.
    """
    one = runner.run_episode(
        "successful_login",
        "test-observer",
        tmp_path / "runs",
        server_url
    )
    with app.app_context():
        reset_db()

    two = runner.run_episode(
        "benign_mistake",
        "test-observer",
        tmp_path / "runs",
        server_url
    )
    assert one == two

    rows = [json.loads(line) for line in two.read_text().splitlines()]
    assert len({row["episode_id"] for row in rows}) == 2
    assert all(row["initial_signed_in_account"] is None for row in rows)

    ids = [identifier for row in rows for identifier in row["request_ids"]]
    assert len(ids) == len(set(ids))

    for path in two.parent.parent.glob("inputs/*.jsonl"):
        text = path.read_text()
        assert "verification_status" not in text
        assert "test-observer" not in text
