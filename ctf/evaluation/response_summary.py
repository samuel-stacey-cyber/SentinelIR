"""Describe fictional paired response scores without publishing identifiers."""
import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import median, quantiles

from ctf.evaluation.scoring import MEASURES, score_plan


def describe(
        values: list
) -> dict:
    """
    Describe integer scores using inclusive quartiles.

    Args:
        values (list): Scores or paired differences for one measure.

    Returns:
        dict: Sample size, median, interquartile range and observed frequencies.
    """
    spread = None
    if len(values) >= 2:
        lower, _, upper = quantiles(values, n=4, method="inclusive")
        spread = upper - lower
    return {
        "n": len(values),
        "median": median(values) if values else None,
        "iqr": spread,
        "frequencies": {str(k): v for k, v in sorted(Counter(values).items())}
    }


def summarise(
        private: dict,
        ratings: dict
) -> dict:
    """
    Match assessor codes privately and calculate guided minus plain differences.

    Args:
        private (dict): Operator batch from the copies command.
        ratings (dict): Final raw ratings keyed by assessor code.

    Returns:
        dict: Aggregate distributions and mutually exclusive exclusion counts.

    Raises:
        ValueError: Linkage, allocation or supplied scores are inconsistent.
        KeyError: A required operator field is absent.
    """
    lookup = private["lookup"]
    pairs = private["pairs"]
    conditions = private["conditions"]
    ids = [item for cases in pairs.values() for item in cases.values()]
    if (len(ids) != len(set(ids)) or len(ids) != len(lookup)
            or set(ids) != set(lookup.values()) or set(ids) != set(conditions)):
        raise ValueError(
            "Inconsistent operator links"
        )
    if not isinstance(ratings, dict) or set(ratings) - set(lookup):
        raise ValueError(
            "Unknown assessor code"
        )
    scored = {lookup[code]: score_plan(raw) for code, raw in ratings.items()}
    buckets = {m: {"plain": [], "guided": [], "difference": []} for m in MEASURES}
    incomplete = missing = eligible = 0
    for cases in pairs.values():
        modes = {conditions[item]: item for item in cases.values()}
        if (not cases or set(cases) - {"A", "B"} or len(modes) != len(cases)
                or set(modes) - {"plain", "guided"}):
            raise ValueError(
                "Invalid case allocation"
            )
        if len(cases) < 2:
            incomplete += 1
            continue
        if not set(cases.values()) <= set(scored):
            missing += 1
            continue
        eligible += 1
        for measure, row in buckets.items():
            plain = scored[modes["plain"]][measure]["total"]
            guided = scored[modes["guided"]][measure]["total"]
            row["plain"].append(plain)
            row["guided"].append(guided)
            row["difference"].append(guided - plain)
    return {
        "eligible": eligible,
        "incomplete_pairs": incomplete,
        "missing_ratings": missing,
        "measures": {
            measure: {name: describe(values) for name, values in row.items()}
            for measure, row in buckets.items()
        }
    }


def main() -> None:
    """
    Print aggregate rehearsal results from two private JSON files.

    Returns:
        None: Prints one JSON document after successful validation.

    Raises:
        SystemExit: Arguments or input files are invalid.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operator", type=Path)
    parser.add_argument("ratings", type=Path)
    args = parser.parse_args()
    try:
        report = summarise(
            json.loads(args.operator.read_bytes()),
            json.loads(args.ratings.read_bytes())
        )
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        parser.error("Check private batch links and rating fields")
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
