"""Validate human ratings for one fictional development response."""

MEASURES = ("completeness", "appropriateness")
CRITERIA = ("verification", "conditional_actions", "follow_up")


def score_plan(
        ratings: dict
) -> dict:
    """
    Validate the six human ratings and calculate separate ratings each.

    Args:
        ratings (dict): Two measures with three integer ratings each.

    Returns:
        dict: A fresh record of criterion ratings and totals for each measure.
    """

    if not isinstance(ratings, dict) or set(ratings) != set(MEASURES):
        raise ValueError(
            "Expected exactly completeness and appropriateness"
        )

    result = {}
    for measure in MEASURES:
        row = ratings[measure]
        if not isinstance(row, dict) or set(row) != set(CRITERIA):
            raise ValueError(
                f"Expected three named criteria for {measure}"
            )

        checked = {}
        for criterion in CRITERIA:
            value = row[criterion]
            if type(value) is not int or value not in (0, 1, 2):
                raise ValueError(
                    f"Expected 0, 1, or 2 for {measure}.{criterion}"
                )
            checked[criterion] = value

        result[measure] = {
            "ratings": checked,
            "total": sum(checked.values())
        }
    return result
