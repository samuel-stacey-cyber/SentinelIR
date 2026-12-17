"""Check the boundary between scorer copies and private rehearsal metadata."""
import json
import subprocess
import sys
from copy import deepcopy

import pytest

from ctf.evaluation.copies import prepare_batch, scoring_copies


def test_copies():
    """
    Preserve copied questions inside answers while omitting supplied prompts.

    Returns:
        None: Assertions check the allowlist, lookup and untouched originals.
    """
    rows = [
        dict(response_id="p1", case="A", condition="guided", prompt="PRIVATE",
             answer="  What else might explain these observations?\n"),
        dict(response_id="p2", case="B", condition="plain", answer="Check the log."),
    ]
    before = deepcopy(rows)
    copies, lookup = scoring_copies(rows, 17)
    assert rows == before
    assert (copies, lookup) == scoring_copies(rows, 17)
    assert len(copies) == len(lookup) == 2
    assert set(lookup.values()) == {"p1", "p2"}
    originals = {row["response_id"]: row for row in rows}
    for copy in copies:
        assert set(copy) == {"code", "case", "answer"}
        original = originals[lookup[copy["code"]]]
        assert copy["answer"] == original["answer"]
        assert copy["case"] == original["case"]


@pytest.mark.parametrize("change", [
    {"answer": " "}, {"case": "Z"}, {"response_id": "p1"},
])
def test_bad_copy(
    change
):
    """
    Reject incomplete records and ambiguous identifiers.

    Args:
        change (dict): Invalid replacement fields for the second answer.

    Returns:
        None: The whole conversion must fail before any release.
    """
    first = dict(response_id="p1", case="A", answer="Check the log.")
    second = dict(first, response_id="p2", case="B")
    second.update(change)
    with pytest.raises(ValueError):
        scoring_copies([first, second], 17)


def sample_rows():
    """
    Create a complete pair and a single unpaired development response.

    Returns:
        list: Fresh fictional records with a private marker.
    """
    return [
        dict(pair_id="p", response_id="a", case="A", condition="plain", answer="First"),
        dict(pair_id="p", response_id="b", case="B", condition="guided", answer="Second"),
        dict(pair_id="q", response_id="c", case="A", condition="guided",
             answer="  Third\n", prompt="PRIVATE"),
    ]


@pytest.mark.parametrize("field,value", [
    ("pair_id", ""), ("condition", "plain"), ("case", "A"), ("condition", "unknown"),
])
def test_allocation(
    field,
    value
):
    """
    Reject malformed or duplicated allocations.

    Args:
        field (str): Allocation field to replace.
        value (str): Invalid replacement for the second record.

    Returns:
        None: The batch must fail validation.
    """
    rows = sample_rows()
    rows[1][field] = value
    with pytest.raises(ValueError):
        prepare_batch(rows, 17)


def test_export(
    tmp_path
):
    """
    Verify separation, incomplete membership and overwrite protection.

    Args:
        tmp_path (Path): Disposable directory supplied by pytest.

    Returns:
        None: Checks that only the operator can infer the allocation from metadata.
    """
    source = tmp_path / "input.json"
    target = tmp_path / "output"
    source.write_text(json.dumps(sample_rows()))
    before = source.read_bytes()
    cmd = [sys.executable, "-m", "ctf.evaluation.copies", str(source), str(target),
           "--seed", "17"]
    subprocess.run(cmd, check=True)
    public = target / "assessor/batch.json"
    private = json.loads((target / "operator/batch.json").read_bytes())
    assert private["pairs"]["q"] == {"A": "c"}
    assert private["conditions"]["b"] == "guided"
    assert b"PRIVATE" not in public.read_bytes()
    assert all(set(row) == {"code", "case", "answer"} for row in json.loads(public.read_bytes()))
    saved = public.read_bytes()
    assert subprocess.run(cmd, capture_output=True).returncode == 2
    assert public.read_bytes() == saved
    assert source.read_bytes() == before
