"""Prepare separate assessor and operator records for fictional rehearsals."""
import argparse
import json
from pathlib import Path
from random import Random


def scoring_copies(
        rows: list,
        seed: int
) -> tuple[list, dict]:
    """
    Shuffle reviewed answers while preserving authored text exactly.

    Args:
        rows (list): Fictional records with separate answer and metadata fields.
        seed (int): Private rehearsal seed for reproducible ordering.

    Returns:
        tuple[list, dict]: Assessor copies and a separate operator lookup.

    Raises:
        ValueError: A required filed is invalid or a response ID is repeated.
    """
    pending = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(
                "Expected a response record"
            )
        for key in ("response_id", "case", "answer"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(
                    f"Invalid {key}"
                )

        if row["case"] not in ("A", "B") or row["response_id"] in seen:
            raise ValueError(
                "Unknown case or duplicate response"
            )

        seen.add(row["response_id"])
        pending.append(row)

    Random(seed).shuffle(pending)
    copies = []
    lookup = {}
    for index, row in enumerate(pending, start=1):
        code = f"R{index:04d}"
        copies.append({
            "code": code,
            "case": row["case"],
            "answer": row["answer"]
        })
        lookup[code] = row["response_id"]
    return copies, lookup


def prepare_batch(
        rows: list,
        seed: int
) -> tuple[list, dict]:
    """
    Validate fictional allocations and keep incomplete pairs visible privately.

    Args:
        rows (list): Reviewed response records with case, condition and pair ID.
        seed (int): Private seed used to shuffle the scoring batch.

    Returns:
        tuple[list, dict]: Assessor rows and a separate private reconciliation record.

    Raises:
        ValueError: The batch is empty or a response or allocation is invalid.
    """
    if not isinstance(rows, list) or not rows:
        raise ValueError(
            "Expected a non-empty response list"
        )
    copies, lookup = scoring_copies(rows, seed)
    pairs = {}
    conditions = {}
    for row in rows:
        key = row.get("pair_id")
        condition = row.get("condition")
        if not isinstance(key, str) or not key.strip():
            raise ValueError(
                "Invalid pair ID"
            )
        if condition not in ("plain", "guided"):
            raise ValueError(
                "Invalid condition"
            )
        cases = pairs.setdefault(key, {})
        if row["case"] in cases or any(
            conditions[r] == condition
            for r in cases.values()
        ):
            raise ValueError(
                "Repeated case or condition"
            )
        cases[row["case"]] = row["response_id"]
        conditions[row["response_id"]] = condition
    return copies, dict(
        lookup=lookup,
        pairs=pairs,
        conditions=conditions
    )


def main() -> None:
    """
    Export a new fictional rehearsal batch into two separate subdirectories.

    Returns:
        None: Writes assessor copies and a private operator record.

    Raises:
        SystemExit: Invalid arguments, input data or output destination.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    try:
        rows = json.loads(args.source.read_text(encoding="utf-8"))
        copies, private = prepare_batch(rows, args.seed)
        args.folder.mkdir(mode=0o700)
        for name, data in (("operator", private), ("assessor", copies)):
            folder = args.folder / name
            folder.mkdir(mode=0o700)
            with (folder / "batch.json").open("x", encoding="utf-8") as output:
                json.dump(data, output, ensure_ascii=False, indent=2)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
