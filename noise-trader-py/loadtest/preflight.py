"""Fail fast with a readable message when the gateway is not reachable.

Without this, every Locust user fails in ``on_start`` and prints a large
connection traceback. This listener runs once at test start and stops the run
with an actionable message instead.
"""
from __future__ import annotations

import os

import requests
from locust import events
from locust.exception import StopTest


def _gateway(environment) -> str:
    return (
        getattr(environment, "host", None)
        or os.environ.get("GATEWAY_URL")
        or "http://localhost:8080"
    ).rstrip("/")


@events.test_start.add_listener
def gateway_preflight(environment, **_kwargs) -> None:
    gateway = _gateway(environment)
    try:
        response = requests.get(f"{gateway}/health", timeout=5)
    except requests.RequestException as exc:
        raise StopTest(
            f"api-gateway preflight failed for {gateway}/health: {exc}. "
            "Start the stack and check the host. If Locust runs in WSL while "
            "Docker Desktop runs on Windows, localhost may not be forwarded; "
            "use the Windows host IP (see `ip route | grep default` in WSL) "
            "such as --host http://192.168.208.1:8080."
        ) from exc
    if response.status_code != 200:
        raise StopTest(
            f"api-gateway preflight returned HTTP {response.status_code} for "
            f"{gateway}/health; refusing to start the load test."
        )
