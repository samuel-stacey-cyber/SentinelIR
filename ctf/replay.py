import argparse
import json
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path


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
    Reads a JSONL stream and checks its field names.

    Args:
        path (Path): Saved input file.
        fields (set[str]): Exact keys allowed for this stream.

    Returns:
        list[dict]: Parsed records in file order.
    """

    records = []

    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, start=1):
            row = json.loads(line)
            if not isinstance(row, dict) or row.keys() != fields:
                raise ValueError(f"{path}, line {number}: unexpected record fields")
            records.append(row)

    return records


def replay(
        access_path: Path,
        auth_path: Path | None = None
) -> dict:
    """
    Finds repeated login submissions and qualify them with available evidence.

    Args:
        access_path (Path): Sanintised access stream.
        auth_path (Path | None): Optional application-authentication stream.
            Defaults to None.

    Returns:
        dict: Replay mode and findings for the saved activity.
    """

    outcomes = defaultdict(list)
    if auth_path is not None:
        for row in read_records(auth_path, AUTH):
            key = (row["run_id"], row["request_id"])
            outcomes[key].append((row["event"], row["outcome"]))

    groups = defaultdict(list)
    seen = set()
    for row in read_records(access_path, ACCESS):
        key = (row["run_id"], row["request_id"])

        if key in seen:
            raise ValueError(f"Duplicate access request: {key}")

        seen.add(key)
        if row["method"] == "POST" and row["path"] == "/login":
            time = datetime.fromisoformat(row["timestamp"])

            if time.utcoffset() is None:
                raise ValueError("Expected a timestamp with a UTC offset")

            groups[row["run_id"], row["source"]].append((time, row["request_id"]))

    counts = dict.fromkeys(("matched", "missing", "duplicate", "conflicting"), 0)
    confirmed = {}

    if auth_path is not None:
        for key in seen:
            matches = outcomes.get(key, [])

            if not matches:
                category = "missing"
            elif any(row != matches[0] for row in matches[1:]):
                category = "conflicting"
            elif len(matches) > 1:
                category = "duplicate"
            elif matches[0][0] != "login" or matches[0][1] not in ("accepted", "rejected"):
                category = "conflicting"
            else:
                category = "matched"
                confirmed[key] = matches[0][1]
            counts[category] += 1

        counts["orphan_rows"] = sum(len(rows) for key, rows in outcomes.items() if key not in seen)

    findings = []
    for (run_id, source), requests in sorted(groups.items()):
        requests.sort()
        previous_end = -1

        for start in range(len(requests) - THRESHOLD + 1):
            end = start + THRESHOLD - 1

            if requests[end][0] - requests[start][0] > WINDOW:
                continue

            ids = [request_id for _, request_id in requests[start:end + 1]]

            if start > previous_end:
                finding = {
                    "run_id": run_id,
                    "source": source,
                    "signal": "repeated_login_submissions",
                    "request_ids": ids,
                    "five_failures_confirmed": None,
                }
                findings.append(finding)
            else:
                finding["request_ids"].extend(
                    request_id for _, request_id in requests[previous_end + 1:end + 1]
                )
            if auth_path is not None and all(
                confirmed.get((run_id, request_id)) == "rejected"
                for request_id in ids
            ):
                finding["five_failures_confirmed"] = True

            previous_end = end

    return {
        "mode": "access_only" if auth_path is None else "combined",
        "match_counts": counts if auth_path is not None else None,
        "findings": findings
    }

def main() -> None:
    """
    Parses input paths and prints the replay results.

    Returns:
        None: Writes JSON to standard output.
    """

    parser = argparse.ArgumentParser(description="Replay saved CTF login activity.")
    parser.add_argument("--access", required=True, type=Path)
    parser.add_argument("--auth", type=Path)
    args = parser.parse_args()

    try:
        result = replay(args.access, args.auth)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Replay failed: {error}\n")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
