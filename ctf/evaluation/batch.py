"""Load isolated development caputres for offline evaluation."""
import json
from pathlib import Path


def load_runs(
    root: Path,
    manifest: Path
) -> list:
    """
    Validate a development run list and return folders with independent labels.

    Args:
        root (Path): Directory containing the saved development runs.
        manifest (Path): JSON file listing the selected run folders.

    Returns:
        list: Run folders paired with their episode labels in selection order.

    Raises:
        ValueError: The selection, label or request membership is invalid.
        OSError: A required file cannot be read.
    """
    spec = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(spec, dict) or spec.get("partition") != "development":
        raise ValueError(
            "Expected development partition"
        )
    names = spec.get("runs")
    if not isinstance(names, list) or not names:
        raise ValueError(
            "Expected a non-empty run list"
        )

    result = []
    seen = set()
    root = root.resolve()
    for name in names:
        if not isinstance(name, str) or not name or Path(name).name != name:
            raise ValueError(
                "Invalid run name"
            )
        folder = root / name
        if name in seen or folder.resolve().parent != root or folder.is_symlink():
            raise ValueError(
                "Duplicate or invalid run"
            )
        seen.add(name)
        labels = folder / "evaluation/labels.jsonl"
        rows = labels.read_text(encoding="utf-8").splitlines()
        if len(rows) != 1:
            raise ValueError(
                "Expected one episode per run"
            )
        label = json.loads(rows[0])
        for field in (
            "run_id",
            "episode_id",
            "scenario",
            "actor",
            "verification_status"
        ):
            if not isinstance(label.get(field), str) or not label[field]:
                raise ValueError(
                    f"Missing label field {field}"
                )
        if label["run_id"] != name:
            raise ValueError(
                "Label run mismatch"
            )
        ids = label.get("request_ids")
        if not isinstance(ids, list) or not ids or len(ids) != len(set(ids)):
            raise ValueError(
                "Invalid membership"
            )
        for stream in ("access", "auth"):
            path = folder / "inputs" / f"{stream}.jsonl"
            records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            if any(row["run_id"] != name for row in records):
                raise ValueError(
                    "Stream run mismatch"
                )
            if stream == "access" and {
                row["request_id"] for row in records
            } != set(ids):
                raise ValueError(
                    "Incomplete membership"
                )
        result.append((folder, label))
    return result
