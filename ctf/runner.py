"""Drives development episodes and records what actually happened."""

import argparse
import json
import os
import re
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import (
    HTTPCookieProcessor,
    HTTPRedirectHandler,
    OpenerDirector,
    ProxyHandler,
    Request,
    build_opener
)
from uuid import uuid4



# Loopback only, so the runner cannot be pointed to another system.
BASE_URL = "http://127.0.0.1:5000"
DEFAULT_RUNS = Path(__file__).resolve().parent.parent / "instance" / "runs"


# Development variants only. Formal variants are kept elsewhere.
EPISODES = {
    "successful_login": {
        "variant": "dev-01",
        "actor": "legitimate_user",
        "attempts": [("test_account", "fixture_password")],
    },
    "benign_mistake": {
        "variant": "dev-01",
        "actor": "legitimate_user",
        "attempts": [
            ("test_account", "fixture_passwrod"),
            ("test_account", "fixture_password"),
        ],
    },
}


class NoRedirect(HTTPRedirectHandler):
    """Returns redirects to the caller so every request ID is seen."""

    def redirect_request(
            self,
            *args: object
    ) -> None:
        """
        Stops urllib following a redirect.

        Args:
            *args (object): Redirect details, which are ignored.

        Returns:
            None: Leaves the redirect response for the caller.
        """
        return None


def send(
        opener: OpenerDirector,
        url: str,
        data: dict[str, str] | None = None,
        headers: dict[str, str] | None = None
) -> tuple[int, dict, str]:
    """
    Sends one request without following redirects.

    Args:
        opener (OpenerDirector): Client that holds the cookies.
        url (str): Full local address.
        data (dict[str, str] | None): Form fields. Makes the request a POST.
            Defaults to None.
        headers (dict[str, str] | None): Extra request headers.
            Defaults to None.

    Returns:
        tuple[int, dict, str]: Status, response headers and page text.
    """
    body = urlencode(data).encode() if data else None
    request = Request(url, data=body, headers=headers or {})

    try:
        response = opener.open(request, timeout=10)
    except HTTPError as error:
        response = error

    with response:
        return (
            response.status,
            response.headers,
            response.read().decode()
        )


def run_episode(
        name:str,
        observer_key: str,
        runs_directory: Path = DEFAULT_RUNS,
        base_url: str = BASE_URL
) -> Path:
    """
    Performs one episode and records its label outside the inputs.

    Args:
        name (str): Key in EPISODES.
        observer_key (str): Key that matches the server's observer key.
        runs_directory (Path): Where the server writes its runs.
            Defaults to DEFAULT_RUNS.
        base_url (str): Local address of the CTF.
            Defaults to BASE_URL.

    Returns:
        Path: The labels file.

    Raises:
        RuntimeError: If the observer key is refused or the run is missing.
    """
    episode = EPISODES[name]
    opener = build_opener(
        ProxyHandler({}),
        HTTPCookieProcessor(CookieJar()),
        NoRedirect()
    )
    request_ids: list[str] = []
    observations = []
    run_id = ""
    started = datetime.now(timezone.utc).isoformat()

    def activity(
            path: str,
            data: dict[str, str] | None = None
    ) -> tuple:
        """
        Sends one episode request and records its request ID.

        Args:
            path (str): Route to request.
            data (dict[str, str] | None): Form fields to submit.
                Defaults to None.

        Returns:
            tuple: Status and page text.
        """

        nonlocal run_id
        status, headers, page = send(opener, base_url + path, data)
        run_id = headers["X-Run-ID"]
        request_ids.append(headers["X-Request-ID"])
        return status, page

    for account, password in episode["attempts"]:
        _, page = activity("/login")
        token = re.search(r'name="csrf_token" value="([^"]+)"', page)[1]
        status, _ = activity(
            "/login",
            {
                "csrf_token": token,
                "username": account,
                "password": password
            }
        )
        submission_id = request_ids[-1]

        if status == 302:
            activity("/account")

        status, headers, page = send(
            opener,
            base_url + "/account",
            headers={"X-CTF-Observer": observer_key}
        )

        if "X-Request-ID" in headers:
            raise RuntimeError("Observer key refused: check was logged.")

        signed_in = re.search(r"Signed in as ([^<]+)\.", page)
        observations.append({
            "request_id": submission_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "attempted_account": account,
            "signed_in_account": signed_in[1] if signed_in else None
        })

    run_directory = runs_directory / run_id

    if not (run_directory / "inputs").is_dir():
        raise RuntimeError(f"Server run not found in {runs_directory}")

    labels = run_directory / "evaluation" / "labels.jsonl"
    labels.parent.mkdir(exist_ok=True)

    with labels.open("a", encoding="utf-8") as output:
        print(json.dumps({
            "run_id": run_id,
            "episode_id": uuid4().hex,
            "scenario": name,
            "variant": episode["variant"],
            "actor": episode["actor"],
            "started": started,
            "ended": datetime.now(timezone.utc).isoformat(),
            "request_ids": request_ids,
            "observations": observations,
        }), file=output)

    return labels


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("episode", choices=EPISODES)
    arguments = parser.parse_args()
    key = os.environ.get("CTF_OBSERVER_KEY")

    if not key:
        parser.error("Set CTF_OBSERVER_KEY, as for the server.")

    runs = Path(os.environ.get("CTF_RUNS_DIR", DEFAULT_RUNS))
    print(run_episode(arguments.episode, key, runs))
