"""Execute development activity and keep independent observations separate."""
import argparse
import json
import os
import re
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.request import HTTPCookieProcessor, ProxyHandler, build_opener
from uuid import uuid4
from ctf.development.http_client import NoRedirect, send
from ctf.development.episodes import EPISODES

BASE_URL = "http://127.0.0.1:5000"
# Source-checkout default. Installed deployments must set CTF_RUNS_DIR explicitly.
DEFAULT_RUNS = Path(__file__).resolve().parents[2] / "instance" / "runs"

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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("episode", choices=EPISODES)
    arguments = parser.parse_args()
    key = os.environ.get("CTF_OBSERVER_KEY")

    if not key:
        parser.error("Set CTF_OBSERVER_KEY, as for the server.")

    runs = Path(os.environ.get("CTF_RUNS_DIR", DEFAULT_RUNS))
    print(run_episode(arguments.episode, key, runs))


if __name__ == "__main__":
    main()
