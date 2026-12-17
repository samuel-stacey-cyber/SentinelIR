"""Select complete fictional pairs and compare two sets of assessor ratings."""
from datetime import date, timedelta
from random import Random

from ctf.evaluation.scoring import CRITERIA, MEASURES, score_plan


def select_pairs(
        pairs: dict,
        seed: int
) -> dict:
    """
    Sample a quarter of complete pairs, rounding upwards.

    Args:
        pairs (dict): Private pair IDs mapped to case letters and response IDs.
        seed (int): Recorded development seeds.

    Returns:
        dict: Selected complete pairs and a separate list of incomplete IDs.

    Raises:
        ValueError: A case is unknown or a response identifier is invalid or reused.
    """
    complete = {}
    incomplete = []
    seen = set()
    for key, cases in pairs.items():
        if not isinstance(cases, dict) or set(cases) - {"A", "B"}:
            raise ValueError(
                "Invalid case mapping"
            )
        for response in cases.values():
            if not isinstance(response, str) or not response.strip() or response in seen:
                raise ValueError(
                    "Invalid or repeated response ID"
                )
            seen.add(response)
        if set(cases) == {"A", "B"}:
            complete[key] = dict(cases)
        else:
            incomplete.append(key)
    count = (len(complete) + 3) // 4
    chosen = Random(seed).sample(sorted(complete), count)
    return {
        "selected": {
            key: complete[key]
            for key in chosen
        },
        "incomplete": sorted(incomplete)
    }


def differences(
        initial: dict,
        repeat: dict
) -> list:
    """
    Compare both sets of raw criterion ratings for one response.

    Args:
        initial (dict): Original human ratings in score_plan input format.
        repeat (dict): Independently entered repeat ratings in the same format.

    Returns:
        list: Changed criteria with both ratings retained.

    Raises:
        ValueError: Either rating set fails score_plan validation.
    """
    first = score_plan(initial)
    second = score_plan(repeat)
    changes = []
    for measure in MEASURES:
        for criterion in CRITERIA:
            old = first[measure]["ratings"][criterion]
            new = second[measure]["ratings"][criterion]
            if old != new:
                changes.append(dict(
                    measure=measure,
                    criterion=criterion,
                    initial=old,
                    repeat=new
                ))
    return changes


def reconcile(
        selected: dict,
        initial: dict,
        repeat: dict,
        method: str,
        first_day: date,
        repeat_day: date,
) -> dict:
    """
    Compare every selected plan after the second assessment is complete.

    Args:
        selected (dict): Frozen pair mapping returned under selected by select_pairs.
        initial (dict): Initial raw ratings keyed by original response ID.
        repeat (dict): Repeat ratings for exactly the selected responses.
        method (str): Either second_assessor or delayed_self.
        first_day (date): Latest initial assessment date in this batch.
        repeat_day (date): Earliest repeat assessment date in this batch.

    Returns:
        dict: Per-response changes, number checked and number with differences.

    Raises:
        ValueError: Timing, method, pair coverage or ratings are invalid.
    """
    if method not in ("second_assessor", "delayed_self"):
        raise ValueError(
            "Unknown review method"
        )
    delay = 7 if method == "delayed_self" else 0
    if repeat_day < first_day + timedelta(days=delay):
        raise ValueError(
            "Review date too early"
        )
    ids = []
    for cases in selected.values():
        if set(cases) != {"A", "B"}:
            raise ValueError(
                "Incomplete selected pair"
            )
        ids.extend((cases["A"], cases["B"]))
    if len(ids) != len(set(ids)) or set(ids) != set(repeat) or not set(ids) <= set(initial):
        raise ValueError(
            "Response coverage mismatch"
        )
    changes = {key: differences(initial[key], repeat[key]) for key in ids}
    return {
        "method": method,
        "checked": len(ids),
        "changed": sum(bool(items) for items in changes.values()),
        "changes": changes,
    }
