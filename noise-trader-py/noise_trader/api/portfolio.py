"""Portfolio & PnL endpoints."""
from __future__ import annotations

import requests

from ..http_client import HttpTransport
from ..key_ring import KeyCredential


class PortfolioAPI:
    def __init__(self, transport: HttpTransport) -> None:
        self.t = transport

    def positions(self, credential: KeyCredential) -> requests.Response:
        return self.t.request(
            "GET",
            "/positions",
            credential=credential,
            endpoint="GET /positions",
        )

    def pnl(self, credential: KeyCredential) -> requests.Response:
        return self.t.request(
            "GET",
            "/pnl",
            credential=credential,
            endpoint="GET /pnl",
        )

    def buying_power(self, credential: KeyCredential) -> requests.Response:
        return self.t.request(
            "GET",
            "/buying-power",
            credential=credential,
            endpoint="GET /buying-power",
        )
