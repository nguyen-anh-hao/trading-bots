"""Environment-driven configuration for both the simulator and Locust."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, replace
from typing import Any, Mapping

DEFAULT_SYMBOLS = ("AAPL", "MSFT", "TSLA", "NVDA", "AMD", "GOOG")
DEFAULT_BASE_PRICES: Mapping[str, float] = {
    "AAPL": 150.0,
    "MSFT": 300.0,
    "TSLA": 220.0,
    "NVDA": 450.0,
    "AMD": 120.0,
    "GOOG": 140.0,
}
VALID_CHANNELS = ("ticker", "candle", "trade")


def _env_str(key: str, default: str) -> str:
    value = os.environ.get(key)
    return value if value not in (None, "") else default


def _env_int(key: str, default: int) -> int:
    try:
        return int(_env_str(key, str(default)))
    except ValueError:
        return default


def _env_float(key: str, default: float) -> float:
    try:
        return float(_env_str(key, str(default)))
    except ValueError:
        return default


def _env_bool(key: str, default: bool) -> bool:
    raw = os.environ.get(key)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _csv(value: str) -> tuple[str, ...]:
    return tuple(part.strip().upper() for part in value.split(",") if part.strip())


def _base_prices(raw: str, symbols: tuple[str, ...]) -> dict[str, float]:
    """Parse an optional JSON map, otherwise derive prices from defaults."""
    parsed: dict[str, float] = {}
    if raw.strip():
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                parsed = {str(k).upper(): float(v) for k, v in data.items()}
        except (ValueError, TypeError):
            parsed = {}
    if not parsed:
        parsed = {sym: float(DEFAULT_BASE_PRICES.get(sym, 100.0)) for sym in symbols}
    for sym in symbols:
        parsed.setdefault(sym, float(DEFAULT_BASE_PRICES.get(sym, 100.0)))
    return parsed


@dataclass(frozen=True)
class Settings:
    """Immutable configuration snapshot."""

    gateway_url: str = "http://localhost:8080"
    ws_url: str = ""
    symbols: tuple[str, ...] = DEFAULT_SYMBOLS
    base_prices: Mapping[str, float] = field(default_factory=lambda: dict(DEFAULT_BASE_PRICES))
    channels: tuple[str, ...] = VALID_CHANNELS

    request_timeout: float = 5.0
    sign_requests: bool = True

    num_bots: int = 4
    trade_rate: float = 4.0
    ws_enabled: bool = True
    ws_connections_per_bot: int = 1
    ws_reconnect_min: float = 1.0
    ws_reconnect_max: float = 30.0

    seed_cash: str = "20000000"
    seed_stock: str = "100000"
    seed_quotes: int = 2
    withdraw_cash: str = "1000"
    withdraw_stock: str = "10"

    sweep_interval: float = 20.0
    account_rotate_seconds: float = 600.0
    stats_interval: float = 10.0
    duration: float = 0.0
    smoke: bool = False
    log_level: str = "INFO"

    @property
    def gateway(self) -> str:
        """Gateway URL without a trailing slash."""
        return self.gateway_url.rstrip("/")

    @property
    def websocket(self) -> str:
        """WebSocket endpoint derived from GATEWAY_URL when not set."""
        if self.ws_url:
            return self.ws_url
        base = self.gateway
        if base.startswith("https://"):
            base = "wss://" + base[len("https://") :]
        elif base.startswith("http://"):
            base = "ws://" + base[len("http://") :]
        return base.rstrip("/") + "/ws"

    @classmethod
    def from_env(cls, **overrides: Any) -> "Settings":
        symbols = _csv(_env_str("SYMBOLS", ",".join(DEFAULT_SYMBOLS))) or DEFAULT_SYMBOLS
        channels = tuple(
            c
            for c in (part.strip().lower() for part in _env_str("WS_CHANNELS", ",".join(VALID_CHANNELS)).split(","))
            if c in VALID_CHANNELS
        ) or VALID_CHANNELS
        settings = cls(
            gateway_url=_env_str("GATEWAY_URL", "http://localhost:8080"),
            ws_url=_env_str("WS_URL", ""),
            symbols=symbols,
            base_prices=_base_prices(_env_str("BASE_PRICES", ""), symbols),
            channels=channels,
            request_timeout=_env_float("REQUEST_TIMEOUT", 5.0),
            sign_requests=_env_bool("SIGN_REQUESTS", True),
            num_bots=max(1, _env_int("NUM_BOTS", 4)),
            trade_rate=max(0.01, _env_float("TRADE_RATE", 4.0)),
            ws_enabled=_env_bool("WS_ENABLED", True),
            ws_connections_per_bot=max(1, _env_int("WS_CONNECTIONS_PER_BOT", 1)),
            ws_reconnect_min=max(0.2, _env_float("WS_RECONNECT_MIN", 1.0)),
            ws_reconnect_max=max(1.0, _env_float("WS_RECONNECT_MAX", 30.0)),
            seed_cash=_env_str("SEED_CASH", "20000000"),
            seed_stock=_env_str("SEED_STOCK", "100000"),
            seed_quotes=max(0, _env_int("SEED_QUOTES", 2)),
            withdraw_cash=_env_str("WITHDRAW_CASH", "1000"),
            withdraw_stock=_env_str("WITHDRAW_STOCK", "10"),
            sweep_interval=max(1.0, _env_float("SWEEP_INTERVAL", 20.0)),
            account_rotate_seconds=max(0.0, _env_float("ACCOUNT_ROTATE_SECONDS", 600.0)),
            stats_interval=max(1.0, _env_float("STATS_INTERVAL", 10.0)),
            duration=max(0.0, _env_float("RUN_SECONDS", 0.0)),
            smoke=_env_bool("SMOKE", False),
            log_level=_env_str("LOG_LEVEL", "INFO").upper(),
        )
        clean = {key: value for key, value in overrides.items() if value is not None}
        return replace(settings, **clean) if clean else settings
