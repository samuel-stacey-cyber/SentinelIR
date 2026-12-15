import argparse
import json
from pathlib import Path

from app.detection.http_replay import replay


def main() -> None:
    """
    Parses input paths and prints the replay results.

    Returns:
        None: Writes JSON to standard output.
    """

    parser = argparse.ArgumentParser(description="Replay saved CTF login activity.")
    parser.add_argument("--access", required=True, type=Path)
    parser.add_argument("--auth", type=Path)
    parser.add_argument(
        "--decisions",
        action="store_true",
        help="Include the counted decision for each candidate.",
    )
    args = parser.parse_args()

    try:
        result = replay(
            args.access,
            args.auth,
            include_decisions=args.decisions,
        )
    except (OSError, ValueError) as error:
        parser.exit(1, f"Replay failed: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
