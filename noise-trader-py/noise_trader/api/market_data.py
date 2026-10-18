"""Market Data HTTP endpoints (proxied to market-data-service)."""
from __future__ import annotations

import requests

from ..http_client import HttpTransport
from ..key_ring import KeyCredential

OHLCV_INTERVALS = ("1s", "1m", "5m", "1h", "1d")


class MarketDataAPI:
    def __init__(self, transport: HttpTransport) -> None:
        self.t = transport

    def ticker(self, credential: KeyCredential, symbol: str) -> requests.Response:
        return self.t.request(
            "GET",
            "/ticker",
            credential=credential,
            params={"symbol": symbol.upper()},
            endpoint="GET /ticker",
        )

    def book(
        self, credential: KeyCredential, symbol: str, depth: int = 10
    ) -> requests.Response:
        return self.t.request(
            "GET",
            "/book",
            credential=credential,
            params={"symbol": symbol.upper(), "depth": depth},
            endpoint="GET /book",
        )

    def trades_tape(
        self, credential: KeyCredential, symbol: str | None = None
    ) -> requests.Response:
        params = {"symbol": symbol.upper()} if symbol else None
        return self.t.request(
            "GET",
            "/trades-tape",
            credential=credential,
            params=params,
            endpoint="GET /trades-tape",
        )

    def ohlcv(
        self,
        credential: KeyCredential,
        symbol: str,
        interval: str = "1m",
        limit: int = 100,
    ) -> requests.Response:
        return self.t.request(
            "GET",
            "/ohlcv",
            credential=credential,
            params={"symbol": symbol.upper(), "interval": interval, "limit": limit},
            endpoint="GET /ohlcv",
        )
