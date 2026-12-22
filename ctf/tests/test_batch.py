"""Check selection and membership of development captures."""
import json

import pytest

from ctf.evaluation.batch import load_runs
from ctf.tests.batch_samples import manifest, sample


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
