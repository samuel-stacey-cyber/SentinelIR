"""Execute development activity and keep independent observations separate."""

import argparse
import math
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from time import sleep
from urllib.request import OpenerDirector
from uuid import uuid4

from ctf.development.episodes import EPISODES
from ctf.development.http_client import fresh_client, send
from ctf.development.labels import append_label
from ctf.development.validation import (
    CaptureError,
    checked_id,
    expected_redirect,
    local_origin,
    page_field
)

BASE_URL = "http://127.0.0.1:5000"
DEFAULT_RUNS = Path(__file__).resolve().parents[2] / "instance" / "runs"


def now() -> str:
    """
    Returns the current UTC timestmap for a development observation.

    Returns:
        str: an ISO-formatted timestamp with its UTC offset.
    """
    return datetime.now(timezone.utc).isoformat()


@dataclass(repr=False)
class _EpisodeCapture:
    """Track verified server identity and activity across one episode's clients."""

    origin: str
    observer_key: str
    run_id: str | None = field(default=None, init=False)
    epoch: str | None = field(default=None, init=False)
    request_ids: list[str] = field(default_factory=list, init=False)

    def bind_run(
            self,
            headers: Mapping[str, str]
    ) -> None:
        """
        Validate the response run ID and keep the epsiode bound to one server run.

        Args:
            headers (Mapping[str, str]): Response headers containing the server run identifier.

        Returns:
            None: Retains the verified run identifier.

        Raises:
            CaptureError: If the run is invalid or changes during the episode.
        """
        received = checked_id(headers.get("X-Run-ID"), "run")
        if self.run_id is not None and received != self.run_id:
            raise CaptureError(
                "Server run changed during the episode."
            )

        self.run_id = received

    def observe(
            self,
            opener: OpenerDirector
    ) -> str | None:
        """
        Check the observer acknowledgement and inspect the protected page.

        Args:
            opener (OpenerDirector): Client whose session is being checked.

        Returns:
            str | None: The signed-in account, or None for a verified signed-out redirect.

        Raises:
            CaptureError: The observations, run identity or reset epoch is invalid.
        """
        status, headers, page = send(
            opener,
            self.origin + "/account",
            headers={"X-CTF-Observer": self.observer_key}
        )
        if (
                headers.get("X-CTF-Observation") != "protected-page-v1"
                or headers.get("X-Request-ID") is not None
        ):
            raise CaptureError(
                "Observer not acknowledged; check the server key."
            )

        self.bind_run(headers)
        observed_epoch = headers.get("X-CTF-Epoch")
        if not observed_epoch:
            raise CaptureError(
                "Observer response lacks a reset epoch."
            )
        if self.epoch is not None and observed_epoch != self.epoch:
            raise CaptureError(
                "Database reset during the episode."
            )

        self.epoch = observed_epoch
        if status == 200:
            return page_field(page, "accounts")
        if (status == 302
            and expected_redirect(
                headers.get("Location", ""),
                "/login",
                self.origin)):
            return None

        raise CaptureError(
            "Protected-page observation returned an unexpected response."
        )

    def activity(
            self,
            opener: OpenerDirector,
            path: str,
            data: dict[str, str] | None = None
    ) -> tuple[int, Mapping[str, str], str]:
        """
        Send an activity request and record its unique request ID.

        Args:
            opener (OpenerDirector): Client for the current request.
            path (str): Local route to request, beginning with a slash.
            data (dict[str, str] | None): Form fields;
                a non-None value makes the request a POST.
                Defaults to None.

        Returns:
            tuple[int, Mapping[str, str], str]: Status, response headers and page text.

        Raises:
            CaptureError: If response identifiers are invalid, duplicated or from another run.
        """
        status, headers, page = send(opener, self.origin + path, data)
        self.bind_run(headers)
        request_id = checked_id(headers.get("X-Request-ID"), "request")
        if request_id in self.request_ids:
            raise CaptureError(
                "Duplicate request identifier in the episode."
            )

        self.request_ids.append(request_id)
        return status, headers, page


def run_episode(
        name: str,
        observer_key: str,
        runs_directory: Path = DEFAULT_RUNS,
        base_url: str = BASE_URL
) -> Path:
    """
    Run one fresh-client development episode and record verified observations.

    Abort if the outcome is unknown, the server run changes or the database resets.
    Partial raw inputs remain on disk; failed episodes receive no verified label.
    Outcomes come from protected-page observations, not detector output or auth logs.

    Args:
        name (str): Development episode key in EPISODES.
        observer_key (str): Observer key matching the server configuration.
        runs_directory (Path): Directory in which the server stores
            captured runs. Defaults to DEFAULT_RUNS.
        base_url (str): HTTP IPv4 loopback origin of the development
            server. Defaults to BASE_URL.

    Returns:
        Path: The evaluation labels file to which the completed episode was appended.

    Raises:
        CaptureError: If activity, observations or run boundaries cannot be verified.
    """
    origin = local_origin(base_url)
    if not observer_key or name not in EPISODES:
        raise CaptureError("Provide a known development episode and observer key.")

    episode = EPISODES[name]
    gap = float(episode.get("gap_seconds", 0))
    if not math.isfinite(gap) or gap < 0:
        raise CaptureError("Episode gap must be finite and non-negative.")

    opener = fresh_client()
    kiosk = episode.get("fresh_sessions", False)
    clients = []

    capture = _EpisodeCapture(origin, observer_key)
    observations = []
    started = now()

    initial_account = capture.observe(opener)

    if initial_account is not None:
        raise CaptureError("A fresh episode must start signed out.")

    for index, (account, password) in enumerate(episode["attempts"]):
        if kiosk:
            if index:
                opener = fresh_client()
                if capture.observe(opener) is not None:
                    raise CaptureError(
                        "New kiosk session inherited an identity."
                        )
            clients.append((opener, account))

        if index and gap:
            sleep(gap)

        status, _, page = capture.activity(opener, "/login")
        if status != 200:
            raise CaptureError("Login form did not return HTTP 200.")

        token = page_field(page, "tokens")
        status, headers, _ = capture.activity(opener, "/login", {
            "csrf_token": token,
            "username": account,
            "password": password
        })
        submission_id = capture.request_ids[-1]
        if (
            status == 302
            and expected_redirect(
                headers.get("Location", ""),
                "/account",
                origin
            )
        ):
            account_status, _, _ = capture.activity(opener, "/account")

            if account_status != 200:
                raise CaptureError(
                    "Redirected account page was unavailable."
                )

        elif status != 200:
            raise CaptureError(
                "Login submission returned an unexpected response."
            )

        observations.append({
            "request_id": submission_id,
            "timestamp": now(),
            "attempted_account": account,
            "signed_in_account": capture.observe(opener)
        })

        if kiosk:
            if observations[-1]["signed_in_account"] != account:
                raise CaptureError(
                    "Unexpected kiosk identity."
                )
            observations[-1]["session_index"] = index
            observations[-1]["initial_signed_in_account"] = None

    for opener, expected_account in clients:
        if capture.observe(opener) != expected_account:
            raise CaptureError(
                "Kiosk identity changed across sessions."
            )

    run_id = capture.run_id
    if run_id is None:
        raise CaptureError(
            "Missing server run identifier."
        )

    run_directory = Path(runs_directory) / run_id

    if not (run_directory / "inputs" / "access.jsonl").is_file():
        raise CaptureError(
            "Captured access stream not found in the selected run directory."
        )

    record = {
        "run_id": run_id, "episode_id": uuid4().hex,
        "scenario": name, "variant": episode["variant"], "actor": episode["actor"],
        "started": started, "ended": now(), "request_ids": capture.request_ids,
        "initial_signed_in_account": initial_account,
        "verification_status": "verified", "observation_method": "protected-page-v1",
        "observations": observations,
    }
    return append_label(run_directory, record)


def main() -> None:
    """
    Parse development-runner arguments and report the capture result.

    Returns:
        None: Prints the labels path or exits with an error.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("episode", choices=EPISODES)
    parser.add_argument("--base-url", default=BASE_URL)
    args = parser.parse_args()
    key = os.environ.get("CTF_OBSERVER_KEY")

    if not key:
        parser.error("Set CTF_OBSERVER_KEY to the same value as the server.")

    try:
        print(run_episode(
            args.episode,
            key,
            Path(os.environ.get("CTF_RUNS_DIR", DEFAULT_RUNS)), args.base_url))

    except (CaptureError, OSError) as error:
        parser.exit(1, f"Capture stopped: {error}\n")


if __name__ == "__main__":
    main()
