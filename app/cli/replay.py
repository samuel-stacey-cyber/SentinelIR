import argparse
import json
from datetime import timedelta
from pathlib import Path

from app.detection.http_replay import WINDOW, replay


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
    parser.add_argument(
        "--window-seconds",
        type=int,
        default=int(WINDOW.total_seconds()),
        help="Inclusive replay windows in "
        "whole seconds (default: %(default)s).",
    )
    args = parser.parse_args()

    try:
        result = replay(
            args.access,
            args.auth,
            include_decisions=args.decisions,
            window=timedelta(
                seconds=args.window_seconds
            ),
        )
    except (OSError, ValueError, OverflowError) as error:
        parser.exit(1, f"Replay failed: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
