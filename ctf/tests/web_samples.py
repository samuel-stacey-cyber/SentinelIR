"""Read fictional records and replay copies of disposable captures."""
import json
import shutil

from app.detection.http_replay import replay
from ctf.development.runner import run_episode


def capture_pair(
    episode,
    server_url,
    tmp_path
):
    """
    Capture one isolated development case and replay both modes.

    Args:
        episode (str): Development scenario name.
        server_url (str): Temporary local Flask server.
        tmp_path (Path): Unique directory for this test case.

    Returns:
        tuple: Independent label, access path, baseline and combined reports.
    """
    labels = run_episode(
        episode,
        "test-observer",
        tmp_path / "runs",
        server_url
    )
    folder = tmp_path / "replay-inputs"
    shutil.copytree(labels.parent.parent / "inputs", folder)
    access = folder / "access.jsonl"
    auth = folder / "auth.jsonl"
    saved = access.read_bytes()
    baseline = replay(
        access,
        include_decisions=True
    )
    assert access.read_bytes() == saved
    combined = replay(
        access,
        auth,
        include_decisions=True
    )
    assert access.read_bytes() == saved
    label, = rows(labels)
    assert label["scenario"] == episode
    assert label["verification_status"] == "verified"
    return label, access, baseline, combined


def rows(
        path
):
    """
    Reads JSON Lines records from a file.

    Args:
        path (Path): File or route being inspected.

    Returns:
        list[dict]: The decoded records in file order.
    """
    return [
        json.loads(line)
        for line in path.read_text().splitlines()
    ]
