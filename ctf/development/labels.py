"""Persist independent development labels outside the replay inputs."""
import json
from pathlib import Path


def append_label(
        run_directory: Path,
        record: dict
) -> Path:
    """
    Append a verified development observation to the run's evaluation labels.

    Args:
        run_directory (Path): Directory containing the current development run.
        record (dict): Verified episode label containing the observed activity
            and associated request identifiers.

    Returns:
        Path: Location of the evaluation labels file containing the appended record.

    Raises:
        OSError: The evaluation directory cannot be created or the labels file
            cannot be opened or written.
        TypeError: The record contains values that are not JSON serialisable.
    """
    labels = run_directory / "evaluation" / "labels.jsonl"
    labels.parent.mkdir(exist_ok=True)
    with labels.open("a", encoding="utf-8") as output:
        print(json.dumps(record), file=output)
    return labels
