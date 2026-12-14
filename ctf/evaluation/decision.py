"""Counts candidate findings without treating evidence gaps as confirmation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AlertDecision:
    """
    Records how one candidate contributes to alert counting.

    Attributes:
        counted_alerts (int): Number added to primary alert counts.
        evidence_state (str): Access-only, confirmed, contradicted or unavailable.
        fallback (bool): Whether the counted alert is an unconfirmed fallback.
    """
    counted_alerts: int
    evidence_state: str
    fallback: bool



ACCESS_ONLY_DECISION = AlertDecision(
    counted_alerts=1,
    evidence_state="access_only",
    fallback=False
)

COMBINED_DECISION = {
    "confirmed": AlertDecision(
        counted_alerts=1,
        evidence_state="confirmed",
        fallback=False
    ),
    "contradicted": AlertDecision(
        counted_alerts=0,
        evidence_state="contradicted",
        fallback=False
    ),
    "unavailable": AlertDecision(
        counted_alerts=1,
        evidence_state="unavailable",
        fallback=True
    )
}


def decide_candidate(
        mode: str,
        evidence_state: str | None = None
) -> AlertDecision:
    """
    Apply the development decision table to one candidate.

    Access-only counts the candidate once. Combined requires a
    detector evidence state for the specific claim being tested.

    Args:
        mode (str): `access_only` or `combined`.
        evidence_state (str | None): Combined evidence state:
            `confirmed`, `contradicted` or `unavailable`.

    Returns:
        AlertDecision: Count and reporting treatment for the candidate.

    Raises:
        ValueError: If the mode or evidence state is not defined by the table.
    """
    if mode == "access_only":
        if evidence_state is not None:
            raise ValueError(
                "Access-only candidates do not accept an auth evidence state."
            )

        return ACCESS_ONLY_DECISION

    if mode != "combined":
        raise ValueError(
            f"Unknown evaluation mode: {mode}"
        )

    try:

        return COMBINED_DECISION[evidence_state]

    except KeyError as error:
        raise ValueError(
            "Combined candidates require confirmed, contradicted "
            "or unavailable evidence."
        ) from error
