"""Rehearse read-only retrieval with fictional operator records."""
import argparse
import json
from pathlib import Path


def build_index(
        entries: list
) -> dict:
    """
    Validate one fictional session per code and disjoint record ownership.

    Args:
        entries (list): Fictional session records from a private rehearsal file.

    Returns:
        dict: Session references indexed by fictional lookup code.

    Raises:
        ValueError: Any record is malformed or reuses a protected reference.
    """
    if not isinstance(entries, list) or not entries:
        raise ValueError(
            "Expected a non-empty list"
        )
    index = {}
    runs = set()
    responses = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"code", "run", "episode", "responses"}:
            raise ValueError(
                "Unexpected session fields"
            )
        for key in ("code", "run", "episode"):
            value = entry[key]
            if not isinstance(value, str) or not value or value != value.strip():
                raise ValueError(
                    "Invalid session reference"
                )
        code = entry["code"]
        if code in index or entry["run"] in runs:
            raise ValueError(
                "Repeated code or run"
            )
        plans = entry["responses"]
        if not isinstance(plans, dict) or set(plans) - {"A", "B"}:
            raise ValueError(
                "Unexpected case"
            )
        for rid in plans.values():
            if not isinstance(rid, str) or not rid or rid != rid.strip() or rid in responses:
                raise ValueError(
                    "Invalid or repeated response"
                )
            responses.add(rid)
        runs.add(entry["run"])
        index[code] = dict(run=entry["run"], episode=entry["episode"], responses=dict(plans))
    return index


def locate(
        entries: list,
        code: str,
        inventory: dict,
        assignments: list
) -> dict:
    """
    Compare a selected session against a separately prepared run inventory.

    Args:
        entries (list): Private fictional lookup records.
        code (str): Exact rehearsal code to resolve.
        inventory (dict): Expected episode and response references per run.
        assignments (list): Independent code and run pairs recorded at issue time.

    Returns:
        dict: Only the matched session references.

    Raises:
        ValueError: The code is unknown or either independent check fails.
    """
    index = build_index(entries)
    if not isinstance(code, str) or code not in index:
        raise ValueError(
            "Unknown rehearsal code"
        )
    if not isinstance(assignments, list) or len(assignments) != len(index):
        raise ValueError(
            "Assignment mismatch"
        )
    remaining = set(index)
    for pair in assignments:
        if (
            not isinstance(pair, dict)
            or set(pair) != {"code", "run"}
            or not isinstance(pair["code"], str)
            or pair["code"] not in remaining
            or index[pair["code"]]["run"] != pair["run"]
        ):
            raise ValueError(
                "Assignment mismatch"
            )
        remaining.remove(pair["code"])
    result = index[code]
    expected = dict(episode=result["episode"], responses=result["responses"])
    if not isinstance(inventory, dict) or inventory.get(result["run"]) != expected:
        raise ValueError(
            "Inventory mismatch"
        )
    return result


def main() -> None:
    """
    Check a fictional retrieval without printing any identifiers.

    Returns:
        None: Prints a match count and the number of linked plans.

    Raises:
        SystemExit: File validation or retrieval fails.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        fixture = json.loads(args.fixture.read_bytes())
        result = locate(
            fixture["entries"],
            fixture["target"],
            fixture["inventory"],
            fixture["assignments"]
        )
    except (KeyError, TypeError, ValueError, OSError):
        parser.error("Unable to verify fictional retrieval")
    print(json.dumps(dict(matched=1, plans=len(result["responses"]))))


if __name__ == "__main__":
    main()
