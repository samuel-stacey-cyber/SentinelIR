"""Independent fictional inputs for the development batch tests."""
import json


def sample(
    root,
    name="one",
    end=11,
    scenario="repeated_failures",
    missing=False
):
    """
    Save an isolated fictional episode and return its label file.

    Args:
        root (Path): Temporary directory for the fictional capture.
        name (str): Run identifier and folder name.
        end (int): Offset of the final submission in seconds.
        scenario (str): Scenario used to set the actor and final outcome.
        missing (bool): Whether to omit the final authentication record.

    Returns:
        Path: Location of the saved episode label.

    Raises:
        OSError: The capture directory or files cannot be created.
    """
    folder = root / name
    inputs = folder / "inputs"
    inputs.mkdir(parents=True)
    labels = folder / "evaluation/labels.jsonl"
    labels.parent.mkdir()
    actor = "legitimate_user" if scenario == "benign_burst" else "simulated_attacker"
    label = dict(
        run_id=name,
        episode_id="e",
        scenario=scenario,
        actor=actor,
        verification_status="verified",
        request_ids=list("01234")
    )
    labels.write_text(json.dumps(label) + "\n", encoding="utf-8")
    with (inputs / "access.jsonl").open("x") as web, (inputs / "auth.jsonl").open("x") as auth:
        for i, second in enumerate((0, 2, 4, 6, end)):
            base = dict(
                run_id=name,
                request_id=str(i),
                timestamp=f"2026-12-15T09:00:{second:02d}+00:00"
            )
            print(json.dumps(dict(
                        base,
                        source="desk",
                        method="POST",
                        path="/login",
                        status=200
                    )
                ), file=web
            )
            if missing and i == 4:
                continue
            accepted = i == 4 and actor == "legitimate_user"
            print(json.dumps(dict(
                    base,
                    account="reader",
                    event="login",
                    outcome="accepted" if accepted else "rejected"
                    )
                ), file=auth
            )
    return labels


def manifest(
    root,
    *names
):
    """
    Write a development selection in the requested order.

    Args:
        root (Path): Directory in which to save the selection.
        *names (str): Run folder names in the requested order.

    Returns:
        Path: Location of the development selection file.

    Raises:
        OSError: The selection file cannot be written.
    """
    path = root / "selection.json"
    spec = dict(partition="development", runs=list(names))
    path.write_text(json.dumps(spec), encoding="utf-8")
    return path
