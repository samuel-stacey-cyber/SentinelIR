"""Compatibility entry point: python -m ctf.runner."""
from ctf.development.runner import BASE_URL, DEFAULT_RUNS, EPISODES, main, run_episode
from ctf.development.http_client import NoRedirect, send

__all__ = ["BASE_URL", "DEFAULT_RUNS", "EPISODES", "NoRedirect", "send", "run_episode", "main"]

if __name__ == "__main__":
    main()
