"""Render a practice case from saved replay JSON."""
import argparse
import hashlib
import json
from pathlib import Path

PROMPTS = (
    "\nGuidance\n"
    "What else might explain these observations?\n"
    "What would you check before acting?\n"
    "Which action depends on the result, and how would you follow up?\n"
)


def evidence(
        report: dict
) -> str:
    """
    Render one counted finding using a fixed field list.

    Args:
        report (dict): Saved --decisions output for one case.

    Returns:
        str: Plain evidence shared between conditions.

    Raises:
        ValueError: If there is no unique supported alert.
    """
    finding, = report["findings"]
    decision = finding["decision"]
    state = decision["evidence_state"]
    if (finding["signal"] != "repeated_login_submissions"
            or decision["claim"] != "five_rejections_in_window"
            or decision["counted_alerts"] != 1):
        raise ValueError("Expected a counted five-rejection candidate")
    descriptions = {
        ("access_only", "access_only", False): "Authentication outcomes unknown.",
        ("combined", "confirmed", False): "Five rejections confirmed within a window.",
        ("combined", "unavailable", True): "Incomplete or ambiguous evidence. Unconfirmed.",
    }
    key = (
        report["mode"],
        state,
        decision["fallback"]
    )
    if key not in descriptions:
        raise ValueError(
            "Inconsistent evidence state"
        )
    ids = finding["request_ids"]
    if len(set(ids)) < 5 or len(ids) != len(set(ids)):
        raise ValueError(
            "Expected distinct request IDS"
        )
    return (
        "Repeated login submissions\n"
        f"Source alias: {finding['source']}\n"
        f"Grouped requests: {len(ids)}\n"
        f"Evidence: {descriptions[key]}\n"
    )


def sheet_pair(
    report: dict
) -> tuple[bytes, bytes]:
    """
    Render both conditions from a single validated evidence block.

    Args:
        report (dict): Saved replay report containing one counted decision.

    Returns:
        tuple[bytes, bytes]: Plain sheet and guided sheet in UTF-8.

    Raises:
        ValueError: The alert, decision types or display fields are invalid.
        KeyError: A required replay field is missing.
        TypeError: The report structure cannot be indexed as expected.
    """
    finding, = report["findings"]
    decision = finding["decision"]
    if type(decision["counted_alerts"]) is not int or type(decision["fallback"]) is not bool:
        raise ValueError(
            "Invalid decision types"
        )
    ids = finding["request_ids"]
    if (
        not isinstance(ids, list)
        or any(
            not isinstance(i, str)
            or not i.strip() for i in ids
        )
    ):
        raise ValueError(
            "Expected a list of request identifiers"
        )
    alias = finding["source"]
    if (
        not isinstance(alias, str)
        or not alias.strip()
        or not alias.isprintable()
    ):
        raise ValueError(
            "Expected a printable single-line alias"
        )
    block = evidence(report).encode("utf-8")
    return block, block + PROMPTS.encode("utf-8")


def main() -> None:
    """
    Write one practice sheet and its comparison digest.

    Returns:
        None: Saves the sheet exclusively and prints the evidence hash.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("report", type=Path)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("--guided", action="store_true")
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        plain, guided = sheet_pair(report)
        with args.sheet.open("xb") as output:
            output.write(guided if args.guided else plain)
    except (OSError, KeyError, ValueError, TypeError) as error:
        parser.error(str(error))
    print(hashlib.sha256(plain).hexdigest())


if __name__ == "__main__":
    main()
