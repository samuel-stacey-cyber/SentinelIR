"""Regression tests for private fictional lookup records."""
import json
import subprocess
import sys

import pytest

from ctf.evaluation.retrieval import build_index, locate


def fixture():
    """
    Prepare two adjacent sessions with the same local episode label.

    Returns:
        dict: Independent example records, expected links and a target code.
    """
    return dict(
        entries=[
            dict(code="x1", run="r1", episode="e", responses={"A": "a", "B": "b"}),
            dict(code="x2", run="r2", episode="e", responses={"B": "c"}),
        ],
        assignments=[
            dict(code="x1", run="r1"),
            dict(code="x2", run="r2")
        ],
        inventory={
            "r1": dict(episode="e", responses={"A": "a", "B": "b"}),
            "r2": dict(episode="e", responses={"B": "c"}),
        },
        target="x2",
    )


@pytest.mark.parametrize("target", ["x1", "x2"])
def test_swapped_codes(
    target
):
    """
    Reject complete bundles exchanged between valid codes.

    Args:
        target (str): Fictional code selected after the exchange.

    Returns:
        None: Both lookups must fail despite matching run inventories.
    """
    data = fixture()
    left, right = data["entries"]
    left["code"], right["code"] = right["code"], left["code"]
    with pytest.raises(ValueError, match="Assignment mismatch"):
        locate(data["entries"], target, data["inventory"], data["assignments"])


@pytest.mark.parametrize("change", [
    dict(code="x1"), dict(run="r1"), dict(responses={"A": "b"}),
    dict(responses={"C": "z"}), dict(name="extra"), dict(code=" "),
])
def test_invalid_index(
    change
):
    """
    Reject duplicate ownership and accidental extra fields.

    Args:
        change (dict): Replacement fields for the second fictional record.

    Returns:
        None: The whole batch must be rejected.
    """
    rows = fixture()["entries"]
    rows[1].update(change)
    with pytest.raises(ValueError):
        build_index(rows)


def test_isolation():
    """
    Check partial membership and detect a crossed reference.

    Returns:
        None: Verifies the exact response and independent inventory check.
    """
    data = fixture()
    rows = data["entries"]
    expected = data["inventory"]
    result = locate(rows, "x2", expected, data["assignments"])
    assert result == dict(run="r2", episode="e", responses={"B": "c"})
    result["responses"].clear()
    assert rows[1]["responses"] == {"B": "c"}
    with pytest.raises(ValueError, match="Unknown"):
        locate(rows, "x", expected, data["assignments"])
    expected["r2"]["responses"]["B"] = "a"
    with pytest.raises(ValueError, match="mismatch"):
        locate(rows, "x2", expected, data["assignments"])


def test_command(
    tmp_path
):
    """
    Verify aggregate-only output and unchanged source bytes.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.

    Returns:
        None: The command reveals no individual record or code.
    """
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(fixture()))
    before = path.read_bytes()
    cmd = [sys.executable, "-m", "ctf.evaluation.retrieval", str(path)]
    assert json.loads(subprocess.check_output(cmd)) == {"matched": 1, "plans": 1}
    assert path.read_bytes() == before


@pytest.mark.parametrize("case, plans", [
    ("complete", 2), ("stopped", 1), ("empty", 0),
    ("missing", None), ("duplicate", None), ("unknown", None),
    ("crossed", None), ("unconfirmed", None), ("absent", None),
])
def test_rehearsal(
    tmp_path,
    case,
    plans
):
    """
    Check retrieval outcomes without disclosing or editing private references.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.
        case (str): Fictional session or discrepancy to exercise.
        plans (int | None): Expected submission count or None for rejection.

    Returns:
        None: Source bytes stay intact on success and failure.
    """
    data = fixture()
    if case == "complete":
        data["target"] = "x1"
    elif case == "empty":
        data["entries"][1]["responses"] = {}
        data["inventory"]["r2"]["responses"] = {}
    elif case == "missing":
        del data["assignments"]
    elif case == "duplicate":
        data["assignments"][1] = data["assignments"][0]
    elif case == "unknown":
        data["assignments"][1]["code"] = "unknown"
    elif case == "crossed":
        data["entries"][1]["episode"] = "other"
    elif case == "unconfirmed":
        data["entries"][1]["responses"] = {}
    elif case == "absent":
        del data["inventory"]["r2"]

    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    before = path.read_bytes()
    cmd = [sys.executable, "-m", "ctf.evaluation.retrieval", str(path)]
    result = subprocess.run(cmd, capture_output=True)
    assert path.read_bytes() == before
    if plans is None:
        assert result.returncode == 2
        assert not result.stdout
        assert result.stderr.endswith(b"error: Unable to verify fictional retrieval\n")
        assert all(key not in result.stderr for key in (b"x1", b"x2", b"r1", b"r2"))
    else:
        assert result.returncode == 0
        assert not result.stderr
        assert json.loads(result.stdout) == {"matched": 1, "plans": plans}
