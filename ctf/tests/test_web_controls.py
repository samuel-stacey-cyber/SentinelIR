"""Check benign activity, shared sessions and rehearsal output."""
import json
import subprocess
import sys

import pytest

from ctf.development.runner import run_episode
from ctf.evaluation.matching import match_episodes
from ctf.tests.web_samples import capture_pair, rows


@pytest.mark.parametrize("episode,last_account,state,count", [
    ("benign_burst", "test_account", "contradicted", 0),
    ("forgotten_credential", None, "confirmed", 1),
])
def test_benign_controls(
    episode,
    last_account,
    state,
    count,
    server_url,
    tmp_path
):
    """
    Compare two legitimate development cases against protected-page observations.

    Args:
        episode (str): Local development case.
        last_account (str | None): Expected final signed-in identity.
        state (str): Expected combined evidence state.
        count (int): Expected combined alert count.
        server_url (str): Isolated server URL supplied by pytest.
        tmp_path (Path): Fresh test directory.

    Returns:
        None: Assertions check independent observations and paired decisions.
    """
    label, _, baseline, combined = capture_pair(
        episode,
        server_url,
        tmp_path
    )
    assert label["scenario"] == episode
    assert label["actor"] == "legitimate_user"
    assert label["verification_status"] == "verified"
    assert label["initial_signed_in_account"] is None
    observations = label["observations"]
    assert [o["signed_in_account"] for o in observations] == (
        [None] * 4 + [last_account]
    )
    ids = [o["request_id"] for o in observations]
    assert len(set(ids)) == 5
    for report in (baseline, combined):
        finding, = report["findings"]
        assert finding["run_id"] == label["run_id"]
        assert set(finding["request_ids"]) == set(ids)
    assert baseline["findings"][0]["decision"]["counted_alerts"] == 1
    decision = combined["findings"][0]["decision"]
    assert combined["match_counts"]["matched"] == 5
    assert decision["evidence_state"] == state
    assert decision["counted_alerts"] == count
    assert decision["fallback"] is False
    key = (
        label["run_id"],
        label["episode_id"]
    )
    assert match_episodes(
        baseline,
        [label]
    )["episodes"][key] == "FP"
    expected = "FP" if count else "TN"
    assert match_episodes(
        combined,
        [label]
    )["episodes"][key] == expected


def test_shared_kiosk(
        server_url,
        tmp_path
):
    """
    Verify distinct reader sessions behind one shared source alias.

    Args:
        server_url (str): Local server fixture.
        tmp_path (Path): Isolated capture directory.

    Returns:
        None: Checks identity isolation, paired alerts and matched outcomes.
    """
    label, access, baseline, combined = capture_pair(
        "shared_kiosk",
        server_url,
        tmp_path
    )
    reports = (baseline, combined)
    observations = label["observations"]
    assert label["actor"] == "legitimate_user"
    assert label["verification_status"] == "verified"
    assert [o["session_index"] for o in observations] == list(range(5))
    assert all(o["initial_signed_in_account"] is None for o in observations)
    assert [o["signed_in_account"] for o in observations] == [
        "test_account", "alex_demo", "sam_demo", "casey_demo", "jordan_demo"
    ]
    submissions = [
        r for r in rows(access)
        if r["method"] == "POST"
    ]
    assert len(submissions) == 5
    assert len({r["source"] for r in submissions}) == 1
    ids = {
        o["request_id"]
        for o in observations
    }
    assert ids == {r["request_id"] for r in submissions}
    assert reports[1]["match_counts"]["matched"] == 5
    for report, state, count in zip(
        reports, ("access_only", "contradicted"), (1, 0)
    ):
        finding, = report["findings"]
        assert set(finding["request_ids"]) == ids
        assert finding["run_id"] == label["run_id"]
        assert finding["decision"]["evidence_state"] == state
        assert finding["decision"]["counted_alerts"] == count
        result = match_episodes(report, [label])
        key = (label["run_id"], label["episode_id"])
        assert result["episodes"][key] == ("FP" if count else "TN")


@pytest.mark.parametrize("scenario,expected_fp", [
    ("benign_burst", 0),
    ("forgotten_credential", 1),
    ("shared_kiosk", 0),
])
def test_benign_rehearsal(
    scenario,
    expected_fp,
    server_url,
    tmp_path
):
    """
    Rehearse one isolated benign capture through the public command.

    Args:
        scenario (str): Development control to capture.
        expected_fp (int): Expected combined false alerts.
        server_url (str): Local Flask origin supplied by the test fixture.
        tmp_path (Path): Isolated directory shared with the test server.

    Returns:
        None: Assertions check source preservation, exclusions and false alerts.
    """
    root = tmp_path / "runs"
    path = run_episode(scenario, "test-observer", root, server_url)
    label, = rows(path)
    assert label["scenario"] == scenario
    assert label["verification_status"] == "verified"
    names = [label["run_id"]]
    selection = tmp_path / "selection.json"
    spec = dict(partition="development", runs=names)
    selection.write_text(json.dumps(spec), encoding="utf-8")
    saved = {
        path: path.read_bytes()
        for path in root.rglob("*.jsonl")
    }
    cmd = [
        sys.executable,
        "-m",
        "ctf.evaluation.rehearse",
        str(root),
        str(selection)
    ]
    first = subprocess.check_output(cmd)
    assert first == subprocess.check_output(cmd)
    assert saved == {
        path: path.read_bytes()
        for path in root.rglob("*.jsonl")
    }
    report = json.loads(first)
    assert len(report["sha256"]) == 4
    assert [
        item["window_seconds"]
        for item in report["windows"]
    ] == [10, 20]
    for item in report["windows"]:
        assert item["eligible"] == 1
        assert item["excluded"] == []
        assert item["pooled"]["access_only"]["FP"] == 1
        assert item["pooled"]["combined"]["FP"] == expected_fp
        assert item["pooled"]["combined"]["TN"] == 1 - expected_fp
        assert item["pooled"]["combined"]["recall"] is None
        assert item["scenarios"][scenario]["combined"]["FP"] == expected_fp
