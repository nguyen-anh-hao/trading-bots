"""Public gateway endpoints used by smoke checks and coverage sweeps."""
from __future__ import annotations

import requests

from ..http_client import HttpTransport


class PublicAPI:
    def __init__(self, transport: HttpTransport) -> None:
        self.t = transport

    def health(self) -> requests.Response:
        return self.t.request(
            "GET",
            "/health",
            signed=False,
            endpoint="GET /health",
        )

    def metrics(self) -> requests.Response:
        return self.t.request(
            "GET",
            "/metrics",
            signed=False,
            endpoint="GET /metrics",
        )

    def swagger_doc(self) -> requests.Response:
        return self.t.request(
            "GET",
            "/swagger/doc.yaml",
            signed=False,
            endpoint="GET /swagger/doc.yaml",
        )
