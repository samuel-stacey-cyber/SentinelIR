"""Bind fictional rating returns to the exact assessor batch."""
import argparse
import json
from pathlib import Path

from ctf.evaluation.assessor_batch import read_batch
from ctf.evaluation.response_summary import summarise


def linked_summary(
        folder: Path,
        returned: dict
) -> dict:
    """
    Reject a mismatched return before scoring completed slots.

    Args:
        folder (Path): Original private export root.
        returned (dict): Rating sheet with its original batch digest.

    Returns:
        dict: Aggregate results with missing assessments kept separate.

    Raises:
        ValueError: The batch digest, slot membership or ratings are invalid.
        OSError: The private export cannot be read.
        KeyError: A required export field is absent.
        TypeError: The input has an incompatible structure.
    """
    private, slots, digest = read_batch(folder)
    if set(returned) != {"batch_sha256", "ratings"} or returned["batch_sha256"] != digest:
        raise ValueError(
            "Wrong batch"
        )
    ratings = returned["ratings"]
    if not isinstance(ratings, dict) or set(ratings) != set(slots):
        raise ValueError(
            "Rating slots changed"
        )
    completed = {
        key: row for key, row in ratings.items()
        if row is not None
    }
    return summarise(private, completed)


def main() -> None:
    """
    Create an exclusive blank return or print the matched summary.

    Returns:
        None: Writes a template or emits one aggregate JSON report.

    Raises:
        SystemExit: Arguments, file access or validation fail.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--create", type=Path)
    choice.add_argument("--check", type=Path)
    args = parser.parse_args()
    try:
        if args.create:
            _, slots, digest = read_batch(args.folder)
            with args.create.open("x", encoding="utf-8") as output:
                json.dump(dict(batch_sha256=digest, ratings=slots), output, indent=2)
        else:
            result = linked_summary(args.folder, json.loads(args.check.read_bytes()))
            print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        parser.error("Check export, rating return and destination")


if __name__ == "__main__":
    main()
