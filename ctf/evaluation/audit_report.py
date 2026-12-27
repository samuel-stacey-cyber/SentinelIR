"""Reconcile a saved development rehearsal independently of its printed totals."""
import argparse
import json
from collections import Counter
from pathlib import Path

from ctf.evaluation.metrics import scores
from ctf.evaluation.window_changes import window_changes


def audit(
    report: dict
) -> list:
    """
    Rebuild pooled scores, scenario scores and transitions from episode rows.

    Args:
        report (dict): JSON-decoded output of the rehearsal command.

    Returns:
        list: Aggregate coverage and error counts per window.

    Raises:
        ValueError: A development invariant fails.
        KeyError: A required report key is absent.
        TypeError: A supplied field has the wrong structure.
    """
    windows = report["windows"]
    if report["partition"] != "development" or [w["window_seconds"] for w in windows] != [10, 20]:
        raise ValueError("Unexpected partition or windows")
    count = report["runs"]
    if type(count) is not int or count < 1 or len(report["sha256"]) != 1 + 3 * count:
        raise ValueError("Check source count")
    summaries = []
    population = None
    for window in windows:
        rows = window["episodes"]
        keys = [tuple(row["key"]) for row in rows + window["excluded"]]
        if len(keys) != count or len({key[0] for key in keys}) != count:
            raise ValueError("Run coverage mismatch")
        if population is not None and population != set(keys):
            raise ValueError("Episode membership changed")
        population = set(keys)
        if len(rows) != window["eligible"]:
            raise ValueError("Eligible count mismatch")
        groups = {}
        states = Counter()
        fallback = 0
        for row in rows:
            groups.setdefault(row["scenario"], []).append(row)
            for field in ("confirmed", "contradicted", "unavailable"):
                if type(row[field]) is not int or row[field] < 0:
                    raise ValueError("Invalid state count")
                states[field] += row[field]
            fallback += int(row["unavailable"] > 0)
            for mode, alerts in (
                ("access_only", row["confirmed"] + row["contradicted"] + row["unavailable"]),
                ("combined", row["confirmed"] + row["unavailable"]),
            ):
                if bool(alerts) != (row[mode] in ("TP", "FP")):
                    raise ValueError("Evidence and outcome disagree")
        if fallback != window["eligible_fallback_episodes"]:
            raise ValueError("Fallback mismatch")
        if set(groups) != set(window["scenarios"]):
            raise ValueError("Scenario coverage mismatch")
        for mode in ("access_only", "combined"):
            if scores([r[mode] for r in rows]) != window["pooled"][mode]:
                raise ValueError("Pooled scores disagree")
            for name, members in groups.items():
                if scores([r[mode] for r in members]) != window["scenarios"][name][mode]:
                    raise ValueError("Scenario scores disagree")
        total = sum(states.values())
        summaries.append(dict(
            seconds=window["window_seconds"], eligible=len(rows), excluded=count - len(rows),
            scenarios=sorted(groups), candidates=total, confirmed=states["confirmed"],
            confirmation_fraction=states["confirmed"] / total if total else None,
            fallback_episodes=fallback, scores=window["pooled"],
        ))
    if window_changes(*windows) != report["changes"]:
        raise ValueError("Transition mismatch")
    return summaries


def main() -> None:
    """
    Read one saved rehearsal and print its reconciled summary.

    Returns:
        None: Emits aggregate JSON on success.

    Raises:
        SystemExit: A file, argument or validation check fails.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        result = audit(json.loads(args.report.read_bytes()))
    except (ValueError, TypeError, KeyError, OSError, IndexError, AttributeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
