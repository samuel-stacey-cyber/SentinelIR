"""Summarise matched development episodes outside the detector."""
from collections import Counter

from ctf.evaluation.matching import match_episodes


def scores(
        outcomes: list[str]
) -> dict:
    """
    Calculate episode counts and ratios.

    Args:
        outcomes (list[str]): Eligible TP, FP, TN or FN outcomes.

    Returns:
        dict: Counts and ratios with None for undefined denominators.
    """
    counts = Counter(outcomes)
    if counts.keys() - {"TP", "FP", "TN", "FN"}:
        raise ValueError("Unexpected outcome")
    alerts = counts["TP"] + counts["FP"]
    positives = counts["TP"] + counts["FN"]
    return {
        **{key: counts[key] for key in ("TP", "FP", "TN", "FN")},
        "precision": counts["TP"] / alerts if alerts else None,
        "recall": counts["TP"] / positives if positives else None,
    }


def compare(
        access: dict,
        combined: dict,
        labels: list[dict]
) -> dict:
    """
    Compare decisions from the same saved access activity.

    Args:
        access (dict): Access-only replay with decisions enabled.
        combined (dict): Combined replay with decisions enabled.
        labels (list[dict]): Complete label set for the supplied runs.

    Returns:
        dict: Paired results, exclusions and pre-exclusion diagnostics.

    Raises:
        ValueError: If modes, candidates or decision counts disagree.
    """
    reports = {"access_only": access, "combined": combined}
    candidates = {}
    matched = {}
    for mode, report in reports.items():
        if report["mode"] != mode:
            raise ValueError("Wrong replay mode")
        candidates[mode] = Counter(
            (f["run_id"], f["signal"], tuple(sorted(f["request_ids"])))
            for f in report["findings"]
        )
        matched[mode] = match_episodes(report, labels)
    if candidates["access_only"] != candidates["combined"]:
        raise ValueError("Candidate membership differs")
    if any(f["decision"]["counted_alerts"] != 1 for f in access["findings"]):
        raise ValueError("Access-only must count each candidate")

    pooled = {mode: [] for mode in reports}
    scenarios = {}
    excluded = []
    cells = ("both_correct", "both_wrong", "access_only_correct", "combined_only_correct")
    paired = {group: dict.fromkeys(cells, 0) for group in ("positive", "benign")}

    for label in labels:
        key = (label["run_id"], label["episode_id"])
        scenario = label["scenario"]
        pair = {mode: result["episodes"][key] for mode, result in matched.items()}
        reasons = sorted(set(pair.values()) & {"ambiguous", "unverified"})
        if scenario == "below_threshold":
            reasons.append("development_only")
        if reasons:
            excluded.append({"key": key, "reasons": reasons, "outcomes": pair})
            continue

        bucket = scenarios.setdefault(scenario, {mode: [] for mode in reports})
        for mode, outcome in pair.items():
            pooled[mode].append(outcome)
            bucket[mode].append(outcome)
        left = pair["access_only"] in ("TP", "TN")
        right = pair["combined"] in ("TP", "TN")
        cell = {
            (True, True): "both_correct",
            (False, False): "both_wrong",
            (True, False): "access_only_correct",
            (False, True): "combined_only_correct",
        }[left, right]
        group = "benign" if label["actor"] == "legitimate_user" else "positive"
        paired[group][cell] += 1

    return {
        "eligible": len(pooled["access_only"]),
        "pooled": {mode: scores(rows) for mode, rows in pooled.items()},
        "scenarios": {
            name: {mode: scores(rows) for mode, rows in bucket.items()}
            for name, bucket in scenarios.items()
        },
        "paired": paired,
        "excluded": excluded,
        "issues": {mode: result["issues"] for mode, result in matched.items()},
    }
