"""Summarise a fictional timed rehearsal using elapsed seconds."""
import argparse
import json
from pathlib import Path

PHASES = ("setup", "reservation", "first_plan", "second_plan", "feedback", "debrief")


def timing_summary(
        record: dict
) -> dict:
    """
    Validate ordered elapsed intervals and separate pauses from active time.

    Args:
        record (dict): Ordered phase intervals and an explicit stop indicator.

    Returns:
        dict: Elapsed seconds, phase duration, gaps and outstanding stages.

    Raises:
        ValueError: The sequence contains a gap in required phases or invalid times.
    """
    if not isinstance(record, dict) or set(record) != {"stopped", "intervals"}:
        raise ValueError(
            "Unexpected timing fields"
        )
    stopped = record["stopped"]
    rows = record["intervals"]
    if type(stopped) is not bool or not isinstance(rows, list):
        raise ValueError(
            "Invalid timing record"
        )
    if len(rows) > len(PHASES) or (not stopped and len(rows) != len(PHASES)):
        raise ValueError(
            "Incomplete sequence"
        )
    previous = 0
    durations = {}
    for phase, row in zip(PHASES, rows):
        if not isinstance(row, dict) or set(row) != {"phase", "start", "end", "status"}:
            raise ValueError(
                "Invalid phase fields"
            )
        start, end = row["start"], row["end"]
        if row["phase"] != phase or type(start) is not int or type(end) is not int:
            raise ValueError(
                "Invalid phase or time"
            )
        if start < previous or end < start:
            raise ValueError(
                "Overlapping or reversed time"
            )
        if row["status"] == "declined":
            if phase not in ("feedback", "debrief") or start != end:
                raise ValueError(
                    "Invalid decline"
                )
        elif row["status"] == "completed":
            if end == start:
                raise ValueError(
                    "Empty stage"
                )
        else:
            raise ValueError(
                "Unknown phase status"
            )
        durations[phase] = end - start
        previous = end
    active = sum(durations.values())
    return dict(stopped=stopped, elapsed=previous, active=active, gaps=previous - active,
                durations=durations, outstanding=list(PHASES[len(rows):]))


def main() -> None:
    """
    Read a fictional rehearsal record and print a duration summary.

    Returns:
        None: Emits JSON after input validation.

    Raises:
        SystemExit: The command arguments or rehearsal file are invalid.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        summary = timing_summary(json.loads(args.record.read_bytes()))
    except (OSError, ValueError):
        parser.error("Check rehearsal stages and elapsed seconds")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
