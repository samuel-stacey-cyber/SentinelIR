import argparse
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from ctf.development.fixtures.login import check_login


@dataclass
class Session:
    account: str | None = None


def submit_login(
        session: Session,
        username: str,
        password: str
) -> tuple[int, str]:
    """
    Simulate one login submission.

    Args:
        session (Session): Client session updated on a successful login.
        username (str): Submitted fictional account name.
        password (str): Submitted test password.

    Returns:
        tuple[int, str]: HTTP status code followed by the login outcome ("accepted" or "rejected").
    """
    if check_login(username, password):
        session.account = username
        return 200, "accepted"

    return 200, "rejected"


def capture(
        output: Path
) -> None:
    """
    Runs both development episodes and write their access and authentication records.

    Args:
        output (Path): Run directory in which to create the inputs folders.

    Returns:
        None: Writes two detector input streams and separate evaluation labels.
    """

    inputs = output / "inputs"
    inputs.mkdir(parents=True, exist_ok=False)
    run_id = uuid4().hex
    start = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
    request_number = 0
    evaluation = output / "evaluation"
    evaluation.mkdir(exist_ok=True)
    episodes = [
        ("legitimate_login", "source-01", "fixture_password", (0,)),
        ("simulated_repeated_failures", "source-02", "wrong", (30, 32, 34, 36, 40))
    ]
    with (
        (inputs / "access.jsonl").open("x", encoding="utf-8") as access,
        (inputs / "auth.jsonl").open("x", encoding="utf-8") as auth,
        (evaluation / "labels.jsonl").open("x", encoding="utf-8") as labels,
    ):
        for intent, source, password, offsets in episodes:
            observations = []
            session = Session()
            for seconds in offsets:
                request_number += 1
                common = {
                    "run_id": run_id,
                    "request_id": f"r{request_number:03d}",
                    "timestamp": (start + timedelta(seconds=seconds)).isoformat(),
                }

                username = "test_account"
                status, outcome = submit_login(session, username, password)

                observations.append({
                    "request_id": common["request_id"],
                    "timestamp": common["timestamp"],
                    "signed_in_account": session.account,
                })

                access_row = {
                    **common, "source": source, "method": "POST",
                    "path": "/login", "status": status,
                }

                auth_row = {
                    **common, "event": "login", "account": username,
                    "outcome": outcome,
                }

                print(json.dumps(access_row), file=access)
                print(json.dumps(auth_row), file=auth)

            label = {
                "run_id": run_id,
                "intended_activity": intent,
                "target_account": username,
                "observations": observations,
            }
            print(json.dumps(label), file=labels)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    capture(parser.parse_args().output)


if __name__ == "__main__":
    main()
