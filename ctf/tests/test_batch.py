"""Offline development rehearsal with fictional records."""
import json
import subprocess
import sys

import pytest

from ctf.evaluation.batch import load_runs
from ctf.evaluation.paired import score_window
from ctf.evaluation.rehearse import window_changes
from ctf.evaluation.audit_report import audit


def test_cli(
    tmp_path
):
    """
    Require identical output and a clean rejection of a formal selection.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check repeatable output and rejection of formal inputs.
    """
    sample(tmp_path)
    path = manifest(tmp_path, "one")
    cmd = [
        sys.executable,
        "-m",
        "ctf.evaluation.rehearse",
        str(tmp_path),
        str(path)
    ]
    first = subprocess.check_output(cmd)
    assert first == subprocess.check_output(cmd)
    result = json.loads(first)
    assert result["changes"]["transitions"]["combined"] == {"FN_to_TP": 1}
    assert len(result["sha256"]) == 4
    assert [
        row["window_seconds"]
        for row in result["windows"]
    ] == [10, 20]
    assert b"reader" not in first
    assert str(tmp_path).encode() not in first
    path.write_text(json.dumps(dict(
        partition="formal",
        runs=["one"]))
    )
    failed = subprocess.run(cmd, capture_output=True)
    assert failed.returncode == 2
    assert not failed.stdout
    assert b"development partition" in failed.stderr


def test_windows(
    tmp_path
):
    """
    Check pooled ratios with one longer positive and one benign contradiction.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check pooled scores and paired outcomes at both windows.
    """
    sample(tmp_path)
    sample(tmp_path, "two", end=10, scenario="benign_burst")
    runs = load_runs(tmp_path, manifest(tmp_path, "one", "two"))
    short = score_window(runs, 10)
    long = score_window(runs, 20)
    assert short["eligible"] == long["eligible"] == 2
    assert short["pooled"]["access_only"]["FP"] == 1
    assert short["pooled"]["combined"]["precision"] is None
    assert short["pooled"]["combined"]["FN"] == 1
    assert long["pooled"]["access_only"]["precision"] == 0.5
    assert long["pooled"]["combined"]["precision"] == 1
    assert long["pooled"]["combined"]["recall"] == 1
    assert long["paired"]["benign"]["combined_only_correct"] == 1


def test_fallbacks(
    tmp_path
):
    """
    Keep the raw diagnostic when one fallback episode is excluded.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions distinguish raw fallback counts from eligible episodes.
    """
    sample(tmp_path, missing=True)
    path = sample(tmp_path, "two", missing=True)
    label = json.loads(path.read_text())
    label["verification_status"] = "unverified"
    path.write_text(json.dumps(label))
    runs = load_runs(tmp_path, manifest(tmp_path, "one", "two"))
    result = score_window(runs, 20)
    assert result["issues"]["combined"]["fallbacks"] == 2
    assert result["eligible_fallback_episodes"] == 1
    assert result["eligible"] == 1
    assert result["excluded"][0]["reasons"] == ["unverified"]


def sample(
    root,
    name="one",
    end=11,
    scenario="repeated_failures",
    missing=False
):
    """
    Save an isolated fictional episode and return its label file.

    Args:
        root (Path): Temporary directory for the fictional capture.
        name (str): Run identifier and folder name.
        end (int): Offset of the final submission in seconds.
        scenario (str): Scenario used to set the actor and final outcome.
        missing (bool): Whether to omit the final authentication record.

    Returns:
        Path: Location of the saved episode label.

    Raises:
        OSError: The capture directory or files cannot be created.
    """
    folder = root / name
    inputs = folder / "inputs"
    inputs.mkdir(parents=True)
    labels = folder / "evaluation/labels.jsonl"
    labels.parent.mkdir()
    actor = "legitimate_user" if scenario == "benign_burst" else "simulated_attacker"
    label = dict(
        run_id=name,
        episode_id="e",
        scenario=scenario,
        actor=actor,
        verification_status="verified",
        request_ids=list("01234")
    )
    labels.write_text(json.dumps(label) + "\n", encoding="utf-8")
    with (inputs / "access.jsonl").open("x") as web, (inputs / "auth.jsonl").open("x") as auth:
        for i, second in enumerate((0, 2, 4, 6, end)):
            base = dict(
                run_id=name,
                request_id=str(i),
                timestamp=f"2026-12-15T09:00:{second:02d}+00:00"
            )
            print(json.dumps(dict(
                        base,
                        source="desk",
                        method="POST",
                        path="/login",
                        status=200
                    )
                ), file=web
            )
            if missing and i == 4:
                continue
            accepted = i == 4 and actor == "legitimate_user"
            print(json.dumps(dict(
                        base,
                        account="reader",
                        event="login",
                        outcome="accepted" if accepted else "rejected"
                    )
                ), file=auth
            )
    return labels


def manifest(
    root,
    *names
):
    """
    Write a development selection in the requested order.

    Args:
        root (Path): Directory in which to save the selection.
        *names (str): Run folder names in the requested order.

    Returns:
        Path: Location of the development selection file.

    Raises:
        OSError: The selection file cannot be written.
    """
    path = root / "selection.json"
    spec = dict(partition="development", runs=list(names))
    path.write_text(json.dumps(spec), encoding="utf-8")
    return path


def test_membership(
    tmp_path
):
    """
    Reject missing access membership even before replay finds a candidate.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check valid membership and rejection of a missing request.
    """
    path = sample(tmp_path)
    selection = manifest(tmp_path, "one")
    assert load_runs(tmp_path, selection)[0][1]["episode_id"] == "e"
    label = json.loads(path.read_text())
    label["request_ids"].pop()
    path.write_text(json.dumps(label))
    with pytest.raises(ValueError, match="Incomplete membership"):
        load_runs(tmp_path, selection)


def test_episode_rows(
    tmp_path
):
    """
    Separate suppressed, fallback, absent and excluded cases.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check each eligible outcome and evidence count.
    """
    sample(tmp_path, "one", end=10, scenario="benign_burst")
    sample(tmp_path, "two", end=10, missing=True)
    sample(tmp_path, "three", end=11)
    sample(tmp_path, "four", end=10, scenario="below_threshold")
    path = manifest(tmp_path, "one", "two", "three", "four")
    runs = load_runs(tmp_path, path)
    result = score_window(runs, 10)
    rows = result["episodes"]
    assert len(rows) == result["eligible"] == 3
    assert [row["key"][0] for row in rows] == ["one", "two", "three"]
    assert [row["combined"] for row in rows] == ["TN", "TP", "FN"]
    assert [row["access_only"] for row in rows] == ["FP", "TP", "FN"]
    assert [row["contradicted"] for row in rows] == [1, 0, 0]
    assert [row["unavailable"] for row in rows] == [0, 1, 0]
    assert score_window(runs, 20)["episodes"][2]["confirmed"] == 1


@pytest.mark.parametrize("names", [(), ("one", "one"), ("../other",)])
def test_selection(
    tmp_path,
    names
):
    """
    Reject empty, repeated and out-of-root selections.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.
        names (tuple): Invalid combination of run folder names.

    Returns:
        None: The test checks that the loader raises ValueError.
    """
    sample(tmp_path)
    with pytest.raises(ValueError):
        load_runs(tmp_path, manifest(tmp_path, *names))


def test_changes(
    tmp_path
):
    """
    Track gained detections and new benign alerts despite reordered rows.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions check exact transitions and reject changed membership.
    """
    sample(tmp_path, "one", end=11)
    sample(tmp_path, "two", end=11, scenario="benign_burst")
    sample(tmp_path, "three", end=10, missing=True)
    runs = load_runs(tmp_path, manifest(tmp_path, "one", "two", "three"))
    short = score_window(runs, 10)
    long = score_window(runs, 20)
    long["episodes"].reverse()
    result = window_changes(short, long)
    assert result["transitions"] == {
        "access_only": {"FN_to_TP": 1, "TN_to_FP": 1, "TP_to_TP": 1},
        "combined": {"FN_to_TP": 1, "TN_to_TN": 1, "TP_to_TP": 1},
    }
    long["episodes"][0]["key"] = ["other", "e"]
    with pytest.raises(ValueError, match="Eligible episodes differ"):
        window_changes(short, long)


def test_duplicate_keys(
    tmp_path
):
    """
    Reject duplicates even when the supplied eligible total appears correct.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: The comparison must reject repeated episode keys.
    """
    sample(tmp_path)
    runs = load_runs(tmp_path, manifest(tmp_path, "one"))
    short = score_window(runs, 10)
    long = score_window(runs, 20)
    long["episodes"].append(long["episodes"][0])
    with pytest.raises(ValueError, match="Duplicate"):
        window_changes(short, long)


def rehearsal_fixture(
        tmp_path
) -> dict:
    """
    Rehearse a mixture of positive, benign, fallback and excluded rows.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        dict: Saved command output decoded as JSON.
    """
    sample(tmp_path, "one", end=11)
    sample(tmp_path, "two", end=10, scenario="benign_burst")
    sample(tmp_path, "three", end=10, missing=True)
    sample(tmp_path, "four", end=10, scenario="below_threshold")
    path = manifest(tmp_path, "one", "two", "three", "four")
    cmd = [
        sys.executable,
        "-m",
        "ctf.evaluation.rehearse",
        str(tmp_path),
        str(path)
    ]
    return json.loads(subprocess.check_output(cmd))


def test_audit_cli(
    tmp_path
):
    """
    Check both coverage denominators through the command.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: Assertions verify the aggregate and excluded population.
    """
    path = tmp_path / "report.json"
    path.write_text(json.dumps(rehearsal_fixture(tmp_path)))
    cmd = [
        sys.executable,
        "-m",
        "ctf.evaluation.audit_report",
        str(path)
    ]
    short, long = json.loads(subprocess.check_output(cmd))
    assert short["confirmation_fraction"] == 0
    assert long["confirmation_fraction"] == pytest.approx(1 / 3)
    for row in (short, long):
        assert row["eligible"] == 3
        assert row["excluded"] == 1
        assert row["fallback_episodes"] == 1


@pytest.mark.parametrize("fault", ["pool", "group", "fallback", "transition", "duplicate"])
def test_bad_report(
    tmp_path,
    fault
):
    """
    Reject a changed report even when the JSON remains readable.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.
        fault (str): One deliberate inconsistency in a disposable report.

    Returns:
        None: The audit rejects each corrupted summary.
    """
    report = rehearsal_fixture(tmp_path)
    short = report["windows"][0]
    if fault == "pool":
        short["pooled"]["combined"]["TP"] += 1
    elif fault == "group":
        short["scenarios"]["benign_burst"]["combined"]["TN"] += 1
    elif fault == "fallback":
        short["eligible_fallback_episodes"] = 0
    elif fault == "transition":
        report["changes"]["eligible"] = 99
    else:
        short["episodes"][1]["key"] = short["episodes"][0]["key"]
    with pytest.raises(ValueError):
        audit(report)
