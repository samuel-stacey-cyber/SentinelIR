"""Export private development materials from two saved replay reports."""
import argparse
import hashlib
import json
from pathlib import Path

from app.cli.case import PROMPTS, sheet_pair


def export_pair(
    first: Path,
    second: Path,
    destination: Path
) -> dict:
    """
    Validate both inputs before creating a private operator directory.

    Args:
        first (Path): Saved replay for case A.
        second (Path): Saved replay for case B.
        destination (Path): New directory under a private operator location.

    Returns:
        dict: Per-case digests of the source, evidence and guided sheet.

    Raises:
        ValueError: A report is invalid or both visible cases are identical.
        KeyError: A report omits a required field.
        TypeError: A report contains an incompatible structure.
        OSError: Reading inputs or creating exclusive outputs fails.
    """
    sheets = {}
    records = {}
    for name, path in (("A", first), ("B", second)):
        raw = path.read_bytes()
        plain, guided = sheet_pair(json.loads(raw))
        if guided != plain + PROMPTS.encode("utf-8"):
            raise ValueError(
                "Guidance changed the evidence"
            )
        sheets[f"{name}-plain.txt"] = plain
        sheets[f"{name}-guided.txt"] = guided
        records[name] = {
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "evidence_sha256": hashlib.sha256(plain).hexdigest(),
            "guided_sha256": hashlib.sha256(guided).hexdigest(),
        }
    if sheets["A-plain.txt"] == sheets["B-plain.txt"]:
        raise ValueError(
            "Identical visible cases"
        )
    destination.mkdir(mode=0o700)
    for filename, data in sheets.items():
        with (destination / filename).open("xb") as output:
            output.write(data)
    with (destination / "operator.json").open("x", encoding="utf-8") as output:
        json.dump(
            records,
            output,
            indent=2,
            sort_keys=True
        )
    return records


def main() -> None:
    """
    Export two saved development cases for private review.

    Returns:
        None: Writes the operator files and prints a completion message.

    Raises:
        SystemExit: Argument parsing or export validation fails.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        export_pair(
            args.first,
            args.second,
            args.destination
        )
    except (
        ValueError, TypeError,
        KeyError, OSError
    ) as error:
        parser.error(str(error))
    print("Development materials exported")


if __name__ == "__main__":
    main()
