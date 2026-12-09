"""Build runtime defaults when an application is created."""
import os
import secrets
from pathlib import Path
from typing import Any


def build_defaults(instance_path: str) -> dict[str, Any]:
    """Read environment overrides while preserving per-app fallback secrets."""
    runtime = Path(instance_path)
    return {
        "SECRET_KEY": os.environ.get("CTF_SECRET_KEY") or secrets.token_hex(32),
        "DATABASE": os.environ.get("CTF_DATABASE", str(runtime / "ctf.sqlite3")),
        "RUNS_DIR": os.environ.get("CTF_RUNS_DIR", str(runtime / "runs")),
        "OBSERVER_KEY": os.environ.get("CTF_OBSERVER_KEY"),
        "SESSION_COOKIE_SAMESITE": "Lax",
    }
