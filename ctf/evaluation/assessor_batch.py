"""Validate paired assessor and operator exports before using ratings."""
import hashlib
import json
from pathlib import Path

from ctf.evaluation.response_summary import summarise


def read_batch(
        folder: Path
) -> tuple[dict, dict, str]:
    """
    Read the two private export components and verify code coverage.

    Args:
        folder (Path): Root of one completed copies export.

    Returns:
        tuple[dict, dict, str]: Operator, record, blank rating slots and assessor file digest.

    Raises:
        OSError: A required file cannot be read.
        ValueError: Codes, cases or records are inconsistent.
        KeyError: Required fields are missing.
        TypeError: The input has an incompatible structure.
    """
    private = json.loads((folder / "operator/batch.json").read_bytes())
    raw = (folder / "assessor/batch.json").read_bytes()
    rows = json.loads(raw)
    if not isinstance(rows, list) or not rows:
        raise ValueError(
            "Empty batch"
        )
    summarise(private, {})
    cases = {
        rid: case for pair in private["pairs"].values()
        for case, rid in pair.items()
    }
    slots = {}
    for row in rows:
        if set(row) != {"code", "case", "answer"}:
            raise ValueError(
                "Unexpected assessor fields"
            )
        code = row["code"]
        if not isinstance(code, str) or not code.strip() or code in slots:
            raise ValueError(
                "Invalid assessor code"
            )
        if not isinstance(row["answer"], str) or not row["answer"].strip():
            raise ValueError(
                "Missing authored text"
            )
        if cases[private["lookup"][code]] != row["case"]:
            raise ValueError(
                "Case mismatch"
            )
        slots[code] = None
    if set(slots) != set(private["lookup"]):
        raise ValueError(
            "Incomplete assessor batch"
        )
    return private, slots, hashlib.sha256(raw).hexdigest()
