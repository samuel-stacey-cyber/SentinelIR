"""Compare paired episode classifications across development windows."""


def window_changes(
        short: dict,
        long: dict,
) -> dict:
    """
    Count outcome transitions for the same eligible episodes across two winddows.

    Args:
        short (dict): Baseline summary returned by score_window.
        long (dict): Summary for the longer duration on the same inputs.

    Returns:
        dict: Window durations, matched total and transition counts by mode.

    Raises:
        ValueError: Durations, eligible keys or episode classifications disagree.
    """
    if short["window_seconds"] >= long["window_seconds"]:
        raise ValueError(
            "Expected increasing durations"
        )
    indexed = []
    for report in (short, long):
        rows = report["episodes"]
        index = {
            tuple(row["key"]):
            row for row in rows
        }
        if len(index) != len(rows) or len(index) != report["eligible"]:
            raise ValueError(
                "Duplicate or incomplete episode rows"
            )
        indexed.append(index)
    left, right = indexed
    if left.keys() != right.keys():
        raise ValueError(
            "Eligible episodes differ between windows"
        )
    groups = {
        "TP": "positive",
        "FN": "positive",
        "FP": "benign",
        "TN": "benign",
    }
    counts = {
        "access_only": {},
        "combined": {},
    }
    for key, first in left.items():
        second = right[key]
        if first["scenario"] != second["scenario"]:
            raise ValueError(
                "Scenario changed between windows"
            )
        classes = {
            groups.get(row[mode])
            for row in (first, second)
            for mode in counts
        }
        if None is classes or len(classes) != 1:
            raise ValueError(
                "Inconsistent episode classification"
            )
        for mode, bucket in counts.items():
            change = f"{first[mode]}_to_{second[mode]}"
            bucket[change] = bucket.get(change, 0) + 1
    return {
        "from_seconds": short["window_seconds"],
        "to_seconds": long["window_seconds"],
        "eligible": len(left),
        "transitions": counts,
    }
