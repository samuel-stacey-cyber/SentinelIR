"""Generates offline development captures. Runs from the repository root."""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4


from ctf.development.fixtures.capture import Session, submit_login


A = "test_account"
HISTORIES = {
    "S01": [(A, True)],
    "S02": [(A, False), (A, True)],
    "S03": [(A, False)] * 5,
    "S04": [(A, False)] * 5 + [(A, True)],
    "S05": [(f"account-{i}", False) for i in range(5)],
    "S06": [(f"account-{i}", False) for i in range(5)],
}


def capture_variant(
        root: Path,
        scenario: str,
        variant: str,
        gap: int,
        background: int,
        account_shift: int = 0
) -> None:
    """
    Generates access records, authentication records and episode labels for one run.

    Args:
        root (Path): New output directory for this capture.
        scenario (str): Scenario identifier from HISTORIES.
        variant (str): Configuration identifier stored with the evaluation label.
        gap (int): Positive interval in seconds between login submissions.
        background (int): Number of synthetic GET requests to add to the access log.
        account_shift (int): Offset applied to numbered fictional accounts.
            Defaults to 0.

    Returns:
        None
    """

    history = HISTORIES[scenario]
    if gap <= 0 or background < 0:
        raise ValueError("Invalid fixture timing or background count.")

    root.mkdir(parents=True, exist_ok=False)
    inputs = root / "inputs"
    evaluation = root / "evaluation"
    inputs.mkdir()
    evaluation.mkdir()

    run = uuid4().hex
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)

    access, auth, observations = [], [], []
    session = Session()

    for i, (account, expected_signed_in) in enumerate(history):

        if account.startswith("account-"):
            account = f"account-{i + account_shift}"

        common = dict(
            run_id=run,
            request_id=f"r{i+1:03}",
            timestamp=(start + timedelta(seconds=i * gap)).isoformat()
        )
        secret = "fixture_password" if expected_signed_in else "invalid"
        status, outcome = submit_login(session, account, secret)
        access.append(dict(
            common,
            source="source-01",
            method="POST",
            path="/login",
            status=status
        ))
        auth.append(dict(
            common,
            event="login",
            account=account,
            outcome=outcome
        ))
        observations.append(dict(
            common,
            target_account=account,
            signed_in_account=session.account
        ))

    for j in range(background):
        access.append(dict(
            run_id=run,
            request_id=f"b{j+1:03}",
            timestamp=start.isoformat(),
            source="source-02",
            method="GET",
            path="/help",
            status=200
        ))

    label = dict(
        run_id=run,
        episode_id="e001",
        scenario_id=scenario,
        variant_id=variant,
        observations=observations
    )

    for path, rows in [
        (inputs / "access.jsonl", access),
        (inputs / "auth.jsonl", auth),
        (evaluation / "labels.jsonl", [label])
    ]:
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("scenario", choices=HISTORIES)

    args = parser.parse_args()
    gap = 20 if args.scenario == "S06" else 2
    capture_variant(
        args.output,
        args.scenario,
        f"{args.scenario}-D01",
        gap,
        0
    )


if __name__ == "__main__":
    main()
