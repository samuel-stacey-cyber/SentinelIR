"""Print a reproducible development summary of explicitly selected saved runs."""
import argparse
import hashlib
import json
from pathlib import Path

from ctf.evaluation.batch import load_runs
from ctf.evaluation.paired import score_window
from ctf.evaluation.window_changes import window_changes


def fingerprints(
    root: Path,
    manifest: Path,
    runs: list
) -> dict:
    """
    Hash the selection and each source without embedding absolute paths.

    Args:
        root (Path): Directory containing the saved development runs.
        manifest (Path): JSON file listing the selected run folders.
        runs (list): Folder and label pairs returned by load_runs.

    Returns:
        dict: SHA-256 digests keyed by selection name or relative source path.

    Raises:
        OSError: A selected file cannot be read.
        ValueError: A run folder lies outside the resolved root.
    """
    files = {"selection": manifest}
    for folder, _ in runs:
        for item in (
            "inputs/access.jsonl",
            "inputs/auth.jsonl",
            "evaluation/labels.jsonl"
        ):
            path = folder / item
            files[str(path.relative_to(root.resolve()))] = path
    return {
        name: hashlib.sha256(path.read_bytes()).hexdigest()
        for name, path in files.items()
    }


def main() -> None:
    """
    Validate and replay twice, then emit one JSON document.

    Returns:
        None: Prints the development report as JSON.

    Raises:
        SystemExit: Argument parsing or rehearsal validation stops the command.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        runs = load_runs(args.root, args.manifest)
        before = fingerprints(args.root, args.manifest, runs)
        windows = [score_window(runs, seconds) for seconds in (10, 20)]
        changes = window_changes(*windows)
        if before != fingerprints(args.root, args.manifest, runs):
            raise ValueError(
                "Source changed during replay"
            )
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.error(str(error))
    report = dict(
        partition="development",
        runs=len(runs),
        sha256=before,
        windows=windows,
        changes=changes
    )
    print(
        json.dumps(
            report,
            sort_keys=True,
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
