"""Checks the exported records and observed session state for each scenario."""
import json
from pathlib import Path

import pytest

from ctf.scenario_fixture import capture_variant


@pytest.mark.parametrize("scenario,states", [
    ("S01", [True]), ("S02", [False, True]), ("S03", [False]*5),
    ("S04", [False]*5 + [True]), ("S05", [False]*5), ("S06", [False]*5),
])
def test_variant(
    tmp_path: Path,
    scenario: str,
    states: list[bool]
) -> None:
    """
    Checks episode membership and the observed login state after each submission.

    Args:
        tmp_path (Path): Temporary directory supplied by pytest.
        scenario (str): Development scenario to capture.
        states (list[bool]): Expected signed-in state after each submission.

    Returns:
        None
    """

    root = tmp_path / "run"
    capture_variant(
        root,
        scenario,
        f"{scenario}-D01",
        20 if scenario == "S06" else 2,
        1
    )

    label = json.loads((root / "evaluation/labels.jsonl").read_text())
    observed = label["observations"]
    assert [x["signed_in_account"] is not None for x in observed] == states

    def rows(
            name: str
    ) -> list[dict]:
        """
        Reads an exported input stream in file order.

        Args:
            name (str): JSONL filename in the run's inputs directory.

        Returns:
            list[dict]: Decoded records in their original order.
        """
        return [json.loads(s) for s in (root / "inputs" / name).read_text().splitlines()]

    access, auth = rows("access.jsonl"), rows("auth.jsonl")
    ids = [x["request_id"] for x in observed]

    assert ids == [x["request_id"] for x in auth]
    assert ids == [x["request_id"] for x in access if x["path"] == "/login"]
    assert len(set(ids)) == len(states)
    assert all(x["run_id"] == label["run_id"] for x in access + auth)
    assert all(
        not (
            {
                "variant_id",
                "scenario_id",
                "episode_id",
                "observations"
            }
            & x.keys()) for x in access + auth)

    if scenario in ("S05", "S06"):
        assert len({x["account"] for x in auth}) == 5
