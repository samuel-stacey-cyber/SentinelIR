"""Score the same saved development activity at two shared windows."""
from datetime import timedelta

from app.detection.http_replay import replay
from ctf.evaluation.matching import match_episodes
from ctf.evaluation.metrics import compare


def score_window(
    runs: list,
    seconds: int
) -> dict:
    """
    Pool findings across independent runs and reconcile eligible fallback episodes.

    Args:
        runs (list): Folder and label pairs returned by load_runs.
        seconds (int): Inclusive replay window shared by both modes.

    Returns:
        dict: Paired metrics, window duration and eligible fallback episode count.

    Raises:
        ValueError: The window, replay inputs or paired reports are invalid.
        OSError: A replay input cannot be read.
    """
    access = dict(mode="access_only", findings=[])
    combined = dict(mode="combined", findings=[])
    labels = []
    fallbacks = set()
    options = dict(window=timedelta(seconds=seconds), include_decisions=True)
    for folder, label in runs:
        inputs = folder / "inputs"
        web = inputs / "access.jsonl"
        auth = inputs / "auth.jsonl"
        labels.append(label)
        for report, stream in ((access, None), (combined, auth)):
            result = replay(web, stream, **options)
            if result["mode"] != report["mode"]:
                raise ValueError(
                    "Replay mode mismatch"
                )
            report["findings"].extend(result["findings"])
            if stream is None:
                continue
            for finding in result["findings"]:
                decision = finding["decision"]
                if decision["counted_alerts"] and decision["fallback"]:
                    fallbacks.add((label["run_id"], label["episode_id"]))

    summary = compare(access, combined, labels)
    excluded = {row["key"] for row in summary["excluded"]}
    summary["episodes"] = episode_rows(labels, access, combined, excluded)
    summary["eligible_fallback_episodes"] = len(fallbacks - excluded)
    summary["window_seconds"] = seconds
    return summary


def episode_rows(
    labels: list,
    access: dict,
    combined: dict,
    excluded: set
) -> list:
    """
    Preserve eligible outcomes and candidate evidence for each isolated run.

    Args:
        labels (list): Independent episode labels validated by load_runs.
        access (dict): Pooled access-only replay report.
        combined (dict): Pooled combined replay report.
        excluded (set): Run and episode keys removed by paired scoring.

    Returns:
        list: Eligible episode summaries in selection order.

    Raises:
        ValueError: A finding has invalid decision data or an unknown evidence state.
    """
    left = match_episodes(access, labels)["episodes"]
    right = match_episodes(combined, labels)["episodes"]
    by_run = {}
    for finding in combined["findings"]:
        state = finding["decision"]["evidence_state"]
        if state not in ("confirmed", "contradicted", "unavailable"):
            raise ValueError("Unknown evidence state")
        by_run.setdefault(finding["run_id"], []).append(state)

    output = []
    for label in labels:
        key = (label["run_id"], label["episode_id"])
        if key in excluded:
            continue
        states = by_run.get(key[0], [])
        output.append({
            "key": list(key),
            "scenario": label["scenario"],
            "access_only": left[key],
            "combined": right[key],
            "confirmed": states.count("confirmed"),
            "contradicted": states.count("contradicted"),
            "unavailable": states.count("unavailable"),
        })
    return output
