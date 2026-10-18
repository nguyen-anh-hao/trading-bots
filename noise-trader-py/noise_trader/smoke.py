"""Smoke-mode acceptance checks for REST coverage and WebSocket activity."""
from __future__ import annotations

from .settings import Settings
from .stats import Stats

REQUIRED_SMOKE_ENDPOINTS = (
    "POST /accounts",
    "POST /accounts/api-keys",
    "POST /deposit",
    "POST /withdraw",
    "GET /balances",
    "GET /ledger",
    "POST /orders",
    "DELETE /orders",
    "POST /orders/bulk-cancel",
    "POST /orders/modify",
    "GET /orders/open",
    "GET /orders/history",
    "GET /trades",
    "GET /ticker",
    "GET /book",
    "GET /trades-tape",
    "GET /ohlcv",
    "GET /positions",
    "GET /pnl",
    "GET /buying-power",
    "GET /fee-tiers",
    "GET /leaderboard",
    "POST /redeem-voucher",
    "GET /health",
    "GET /metrics",
    "GET /swagger/doc.yaml",
)


def smoke_result(settings: Settings, stats: Stats) -> int:
    snap = stats.snapshot()
    missing = [
        endpoint
        for endpoint in REQUIRED_SMOKE_ENDPOINTS
        if endpoint not in snap["endpoints"]
    ]
    failures: list[str] = []
    if missing:
        failures.append("missing endpoints: " + ", ".join(missing))
    if settings.ws_enabled and snap["ws_messages"] == 0:
        failures.append("WebSocket received zero messages")
    if settings.ws_enabled and snap["ws_connects"] == 0:
        failures.append("WebSocket never connected")
    if snap["http_failures"]:
        failures.append(f"{snap['http_failures']} HTTP 5xx/transport failures")

    print(stats.summary())
    print("endpoint coverage:")
    print(stats.endpoint_table())
    if failures:
        print("SMOKE FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print("SMOKE PASSED: REST surface and WebSocket stream are reachable.")
    return 0
