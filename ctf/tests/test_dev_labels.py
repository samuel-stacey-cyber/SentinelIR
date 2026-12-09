import json
from pathlib import Path

from ctf.development.fixtures import capture as dev_capture


def test_labels_follow_session_state(
        tmp_path: Path,
        monkeypatch
) -> None:
    """
    Check episode membership and the independence of observed outcomes.

    Args:
        tmp_path (Path): Fresh output directory supplied by pytest.
        monkeypatch: Pytest fixture used to replace the login response.

    Returns:
        None: Assertions check the saved labels.
    """
    original = dev_capture.submit_login

    def misleading_response(session, username, password):
        original(session, username, password)
        return 200, "accepted"

    monkeypatch.setattr(dev_capture, "submit_login", misleading_response)
    dev_capture.capture(tmp_path)

    def rows(relative_path):
        return [json.loads(line) for line in
                (tmp_path / relative_path).read_text().splitlines()]

    labels = rows("evaluation/labels.jsonl")
    auth = rows("inputs/auth.jsonl")
    access = rows("inputs/access.jsonl")
    assert [label["intended_activity"] for label in labels] == [
        "legitimate_login", "simulated_repeated_failures"
    ]
    assert {label["target_account"] for label in labels} == {"test_account"}
    first, second = [label["observations"] for label in labels]
    assert [item["signed_in_account"] for item in first] == ["test_account"]
    assert [item["signed_in_account"] for item in second] == [None] * 5
    assert all(row["outcome"] == "accepted" for row in auth)
    observed = [(label["run_id"], item["request_id"], item["timestamp"])
                for label in labels for item in label["observations"]]
    for stream in (access, auth):
        assert observed == [(r["run_id"], r["request_id"], r["timestamp"])
                            for r in stream]
