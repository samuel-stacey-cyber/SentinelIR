"""Match saved decisions to independent development labels after replay."""


def match_episodes(
        report: dict,
        labels: list[dict]
) -> dict:
    """
    Assign counted alerts to verified episodes using run and request IDs.

    Args:
        report (dict): Replay output with decisions enabled.
        labels (list[dict]): Independent labels for this capture.

    Returns:
        dict: Episode outcomes and separate coverage diagnostics.

    Raises:
        ValueError: If labels repeat or a candidate lacks a valid count.
    """
    owners = {}
    episodes = {}
    alerts = set()
    uncertain = set()
    issues = {
        "duplicates": 0,
        "ambiguous": 0,
        "unmatched": 0,
        "fallbacks": 0,
    }

    for label in labels:
        key = (
            label["run_id"],
            label["episode_id"],
        )
        if key in episodes or not label["request_ids"]:
            raise ValueError(
                "Duplicate episode or empty membership."
            )
        episodes[key] = label
        for request in label["request_ids"]:
            owners.setdefault((key[0], request), set()).add(key)

    for finding in report["findings"]:
        decision = finding.get("decision", {})
        count = decision.get("counted_alerts")
        if type(count) is not int or count not in (0, 1):
            raise ValueError(
                "Replay with --decisions and check the count."
            )
        if not count:
            continue
        issues["fallbacks"] += int(decision["fallback"])
        groups = [
            owners.get((finding["run_id"], request), set())
            for request in finding["request_ids"]
        ]
        hits = set().union(*groups)
        if not hits:
            issues["unmatched"] += 1
        elif len(hits) != 1 or not all(groups):
            issues["ambiguous"] += 1
            uncertain.update(hits)
        else:
            key = hits.pop()
            if key in alerts:
                issues["duplicates"] += 1
            alerts.add(key)

    results = {}
    for key, label in episodes.items():
        actor = label["actor"]
        if label["verification_status"] != "verified":
            result = "unverified"
        elif key in uncertain:
            result = "ambiguous"
        elif actor == "legitimate_user":
            result = "FP" if key in alerts else "TN"
        elif actor == "simulated_attacker":
            result = "TP" if key in alerts else "FN"
        else:
            result = "unverified"
        results[key] = result
    return {
        "episodes": results,
        "issues": issues
    }
