"""Append sanitised events for one application run."""

import json
from pathlib import Path
from threading import Lock
from uuid import uuid4


class EventLog:
    """Holds one run's identifiers and appends its events."""

    def __init__(
            self,
            runs_directory: Path
    ) -> None:
        self.run_id = uuid4().hex
        self.inputs = runs_directory / self.run_id / "inputs"
        self._request_count = 0
        self._sources: dict[str, str] = {}
        self._lock = Lock()

    def next_request_id(self) -> str:
        with self._lock:
            self._request_count += 1
            return f"r{self._request_count:03d}"

    def source_for(
            self,
            address: str
    ) -> str:
        """Replaces an address with a label that lasts for this run."""
        with self._lock:
            label = f"source-{len(self._sources) + 1:02d}"
            return self._sources.setdefault(address, label)

    def write(
            self,
            filename: str,
            row: dict[str, str | int]
    ) -> None:
        with self._lock:
            self.inputs.mkdir(parents=True, exist_ok=True)

            with (self.inputs / filename).open("a", encoding="utf-8") as log:
                print(json.dumps(row), file=log)
