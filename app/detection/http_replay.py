import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from ctf.evaluation.decision import decide_candidate


COMMON = {"run_id", "request_id", "timestamp"}
ACCESS = COMMON | {"source", "method", "path", "status"}
AUTH = COMMON | {"event", "account", "outcome"}
THRESHOLD = 5
WINDOW = timedelta(seconds=10)


def read_records(
        path: Path,
        fields: set[str]
) -> list[dict]:
    """
    Load JSONL detector records and enforce the exact allowed field set.

    Args:
        path (Path): File or route being inspected.
        fields (set[str]): Exact keys permitted in each input record.

    Returns:
        list[dict]: Validated records in their original file order.

    Raises:
        ValueError: If a record is not an object with exactly the permitted keys.
    """
    records = []

    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, start=1):
            row = json.loads(line)

            if not isinstance(row, dict) or row.keys() != fields:
                raise ValueError(
                    f"{path}, line {number}: unexpected record fields"
                )

            records.append(row)

    return records


def _decision_fields(
        state: str | None
) -> dict:
    """
    Describe the five-rejection claim for one grouped candidate.

    Args:
        state (str | None): Combined evidence state or None for access-only.

    Returns:
        dict: The decision and reason for any fallback.
    """
    mode = "access_only" if state is None else "combined"
    decision = decide_candidate(mode, state)
    return {
        "claim": "five_rejections_in_window",
        "evidence_state": decision.evidence_state,
        "counted_alerts": decision.counted_alerts,
        "fallback": decision.fallback,
        "fallback_reason": (
            "missing_or_ambiguous_auth" if decision.fallback else None
        ),
    }


def replay(
        access_path: Path,
        auth_path: Path | None = None,
        *,
        include_decisions: bool = False,
        window: timedelta = WINDOW
) -> dict:
    """
    Find bounded repeated login submissions and enrich them with auth evidence.

    Args:
        access_path (Path): Saved sanitised access stream.
        auth_path (Path | None): Additional authentication stream for
            combined replay. Defaults to None.
        include_decisions (bool): Add a counted decision per finding.
        window (timedelta): Inclusive duration shared by both modes.

    Returns:
        dict: Replay mode, matching counts and evidence-supported findings.
    """
    if window <= timedelta(0):
        raise ValueError(
            "Window must be positive"
        )
    outcomes = defaultdict(list)

    if auth_path is not None:
        for row in read_records(auth_path, AUTH):
            key = (row["run_id"], row["request_id"])
            outcomes[key].append((
                row["event"],
                row["account"],
                row["outcome"],
            ))

    groups = defaultdict(list)
    seen = set()
    login_keys = set()

    for row in read_records(access_path, ACCESS):
        key = (row["run_id"], row["request_id"])

        if key in seen:
            raise ValueError(f"Duplicate access request: {key}")

        seen.add(key)

        if row["method"] == "POST" and row["path"] == "/login":
            login_keys.add(key)
            time = datetime.fromisoformat(row["timestamp"])

            if time.utcoffset() is None:
                raise ValueError("Expected a timestamp with a UTC offset")

            groups[row["run_id"], row["source"]].append((
                time,
                row["request_id"],
            ))

    counts = dict.fromkeys(
        ("matched", "missing", "duplicate", "conflicting"),
        0,
    )
    confirmed = {}

    if auth_path is not None:
        for key in sorted(login_keys):
            matches = outcomes.get(key, [])

            if not matches:
                category = "missing"
            elif any(row != matches[0] for row in matches[1:]):
                category = "conflicting"
            elif len(matches) > 1:
                category = "duplicate"
            elif (
                matches[0][0] != "login"
                or matches[0][2] not in ("accepted", "rejected")
            ):
                category = "conflicting"
            else:
                category = "matched"
                confirmed[key] = (
                    matches[0][1],
                    matches[0][2],
                )

            counts[category] += 1

        counts["orphan_rows"] = sum(
            len(rows)
            for key, rows in outcomes.items()
            if key not in login_keys
        )

    findings = []

    for (run_id, source), requests in sorted(groups.items()):
        requests.sort()
        previous_end = -1

        for start in range(len(requests) - THRESHOLD + 1):
            end = start + THRESHOLD - 1

            if requests[end][0] - requests[start][0] > window:
                continue

            ids = [
                request_id
                for _, request_id in requests[start:end + 1]
            ]

            if start > previous_end:
                finding = {
                    "run_id": run_id,
                    "source": source,
                    "signal": "repeated_login_submissions",
                    "request_ids": ids,
                    "five_failures_confirmed": None,
                    "success_after_failures_confirmed": None,
                    "success_request_id": None,
                    "multi_account_rejections_confirmed": None,
                    "targeted_accounts": None,
                }
                findings.append(finding)
                evidence_state = "contradicted"
            else:
                finding["request_ids"].extend(
                    request_id
                    for _, request_id
                    in requests[previous_end + 1:end + 1]
                )

            if auth_path is not None:
                rejection_evidence = [
                    confirmed.get((run_id, request_id))
                    for request_id in ids
                ]

                if (
                    evidence_state != "confirmed"
                    and None in rejection_evidence
                ):
                    evidence_state = "unavailable"

                if all(
                    evidence is not None
                    and evidence[1] == "rejected"
                    for evidence in rejection_evidence
                ):
                    evidence_state = "confirmed"
                    finding["five_failures_confirmed"] = True

                    rejected_accounts = {
                        evidence[0]
                        for evidence in rejection_evidence
                        if evidence is not None
                    }

                    if (
                        len(rejected_accounts) == THRESHOLD
                        and all(isinstance(
                            name, str
                        )
                            and name.strip()
                            and name != "unknown_account"
                            for name in rejected_accounts
                        )
                    ):
                        finding[
                            "multi_account_rejections_confirmed"
                        ] = True
                        finding["targeted_accounts"] = sorted(
                            rejected_accounts
                        )

                    if len(rejected_accounts) == 1:
                        rejected_account = next(iter(rejected_accounts))

                        for later_time, later_request_id in requests[end + 1:]:
                            if later_time - requests[start][0] > window:
                                break

                            later_evidence = confirmed.get((
                                run_id,
                                later_request_id,
                            ))

                            if later_evidence == (
                                rejected_account,
                                "accepted",
                            ):
                                finding[
                                    "success_after_failures_confirmed"
                                ] = True
                                finding[
                                    "success_request_id"
                                ] = later_request_id
                                break

            if include_decisions:
                state = evidence_state if auth_path is not None else None
                finding["decision"] = _decision_fields(state)

            previous_end = end

    return {
        "mode": "access_only" if auth_path is None else "combined",
        "match_counts": counts if auth_path is not None else None,
        "findings": findings,
    }
