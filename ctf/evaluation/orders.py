"""Generate fictional rehearsal orders without allocating people."""
import argparse
import hashlib
import json
import random
from pathlib import Path

from app.cli.case import PROMPTS


ORDERS = (
    ("A-plain.txt", "B-guided.txt"),
    ("A-guided.txt", "B-plain.txt"),
    ("B-plain.txt", "A-guided.txt"),
    ("B-guided.txt", "A-plain.txt"),
)


def schedule(
        blocks: int,
        seed: int
) -> list:
    """
    Shuffle complete blocks with a dedicated development random generator.

    Args:
        blocks (int): Number of four-slot blocks to generate.
        seed (int): Reproducible development seed.

    Returns:
        list: Ordered fictional slots with two sheet names per slot.

    Raises:
        ValueError: The requested block count is invalid.
    """
    if type(blocks) is not int or blocks < 1:
        raise ValueError(
            "Expected a positive block count"
        )
    generator = random.Random(seed)
    slots = []
    for number in range(1, blocks + 1):
        orders = list(ORDERS)
        generator.shuffle(orders)
        for first, second in orders:
            slots.append({
                "block": number,
                "slot": len(slots) + 1,
                "first": first,
                "second": second,
            })
    return slots


def verify_pack(
        folder: Path
) -> None:
    """
    Check saved sheets against the operator record and current prompts.

    Args:
        folder (Path): Private export created by the materials command.

    Returns:
        None: Successful completion indicates that both pairs agree.

    Raises:
        OSError: A required file cannot be read.
        ValueError: Saved sheet bytes or prompts disagree with the export.
        KeyError: A digest is missing from the record.
        TypeError: The record has an incompatible shape.
    """
    records = json.loads(
        (folder / "operator.json")
        .read_text(encoding="utf-8")
    )
    for case in ("A", "B"):
        plain = (folder / f"{case}-plain.txt").read_bytes()
        guided = (folder / f"{case}-guided.txt").read_bytes()
        if (
            guided != plain + PROMPTS.encode("utf-8")
            or hashlib.sha256(plain).hexdigest() != records[case]["evidence_sha256"]
            or hashlib.sha256(guided).hexdigest() != records[case]["guided_sha256"]
        ):
            raise ValueError(
                "Case sheet changed"
            )


def main() -> None:
    """
    Check the private pack and write a development order file once.

    Returns:
        None: Saves a separate operator-only schedule.

    Raises:
        SystemExit: Arguments, pack contents or the output locations are invalid.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--blocks", type=int, default=1)
    parser.add_argument("--seed", required=True, type=int)
    args = parser.parse_args()
    try:
        verify_pack(args.folder)
        slots = schedule(
            args.blocks,
            args.seed,
        )
        record = dict(
            purpose="development",
            seed=args.seed,
            slots=slots
        )
        with (args.folder / "orders.json").open("x", encoding="utf-8") as output:
            json.dump(
                record,
                output,
                indent=2,
                sort_keys=True
            )
    except (
        ValueError, OSError,
        KeyError, TypeError
    ) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
