"""Rehearse optional feedback decisions without retaining personal content."""
import argparse
import json
from pathlib import Path


def handover(
        record: dict
) -> dict:
    """
    Determine the next permitted step in a fictional post-task rehearsal.

    Args:
        record (dict): Explicit progress and separate optional choices.

    Returns:
        dict: Next step, permission status and private debrief wording.

    Raises:
        ValueError: Fields are missing, unexpected or inconsistent.
    """
    options = {
        "questionnaire": ("pending", "completed", "declined"),
        "permission": ("pending", "granted", "declined"),
        "debrief": ("pending", "requested", "declined"),
        "observation": ("verified", "unverified"),
    }
    required = set(options) | {"plans", "stopped"}
    if not isinstance(record, dict) or set(record) != required:
        raise ValueError(
            "Unexpected rehearsal fields"
        )
    for key, values in options.items():
        if record[key] not in values:
            raise ValueError(
                f"Invalid {key}"
            )
    if type(record["plans"]) is not int or record["plans"] not in (0, 1, 2):
        raise ValueError(
            "Invalid plan count"
        )
    if type(record["stopped"]) is not bool:
        raise ValueError(
            "Invalid stop indicator"
        )

    result = dict(next_step="end", report_allowed=False, wording=None)
    if record["stopped"]:
        return result
    if record["plans"] < 2:
        result["next_step"] = "await_plans"
        return result
    if record["questionnaire"] == "pending":
        result["next_step"] = "offer_questionnaire"
        return result

    result["report_allowed"] = record["permission"] == "granted"
    if record["debrief"] == "pending":
        result["next_step"] = "offer_private_debrief"
    elif record["debrief"] == "requested":
        result["next_step"] = "private_debrief"
        if record["observation"] == "verified":
            result["wording"] = (
                "The activity was independently checked. A recorded pattern alone "
                "cannot establish intent or grade your work."
            )
        else:
            result["wording"] = (
                "We could not independently verify this activity. "
                "We cannot draw a conclusion about your actions."
            )
    return result


def main() -> None:
    """
    Read one fictional rehearsal record and print the next step.

    Returns:
        None: Prints a status object without storing the record.

    Raises:
        SystemExit: Arguments, file access or validation fail.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        result = handover(json.loads(args.record.read_bytes()))
    except (OSError, ValueError):
        parser.error(
            "Invalid rehearsal record"
        )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
