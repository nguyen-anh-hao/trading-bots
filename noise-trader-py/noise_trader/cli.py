"""Command-line arguments and Settings overrides."""
from __future__ import annotations

import argparse
from dataclasses import replace

from .settings import Settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="noise-trader",
        description="Drive every api-gateway REST endpoint and the /ws priceboard with fresh accounts and keys.",
    )
    parser.add_argument("--gateway", help="Gateway base URL (default: GATEWAY_URL or http://localhost:8080)")
    parser.add_argument("--ws-url", help="Explicit /ws URL; derived from --gateway when omitted")
    parser.add_argument("--symbols", help="Comma-separated symbols (default: AAPL,MSFT,TSLA,NVDA,AMD,GOOG)")
    parser.add_argument("--bots", type=int, help="Number of concurrent personas/accounts")
    parser.add_argument("--rate", type=float, help="Poisson arrivals per second per persona")
    parser.add_argument("--duration", type=float, help="Run time in seconds; 0 means forever")
    parser.add_argument("--smoke", action="store_true", help="Run a short API+WS coverage check and exit")
    parser.add_argument("--no-ws", action="store_true", help="Disable WebSocket listeners")
    parser.add_argument("--ws-connections", type=int, help="WebSocket connections per persona")
    parser.add_argument("--no-sign", action="store_true", help="Do not send X-Signature headers")
    parser.add_argument("--sweep-interval", type=float, help="Seconds between full API sweeps")
    parser.add_argument("--account-rotate", type=float, help="Seconds before rotating to a new account; 0 disables")
    parser.add_argument("--log-level", help="DEBUG, INFO, WARNING, ERROR")
    return parser


def build_settings(args: argparse.Namespace) -> Settings:
    overrides: dict = {}
    if args.gateway:
        overrides["gateway_url"] = args.gateway
    if args.ws_url:
        overrides["ws_url"] = args.ws_url
    if args.symbols:
        symbols = tuple(part.strip().upper() for part in args.symbols.split(",") if part.strip())
        if symbols:
            overrides["symbols"] = symbols
            base = dict(Settings.from_env().base_prices)
            for symbol in symbols:
                base.setdefault(symbol, 100.0)
            overrides["base_prices"] = base
    if args.bots is not None:
        overrides["num_bots"] = max(1, args.bots)
    if args.rate is not None:
        overrides["trade_rate"] = max(0.01, args.rate)
    if args.duration is not None:
        overrides["duration"] = max(0.0, args.duration)
    if args.smoke:
        overrides["smoke"] = True
    if args.no_ws:
        overrides["ws_enabled"] = False
    if args.ws_connections is not None:
        overrides["ws_connections_per_bot"] = max(1, args.ws_connections)
    if args.no_sign:
        overrides["sign_requests"] = False
    if args.sweep_interval is not None:
        overrides["sweep_interval"] = max(1.0, args.sweep_interval)
    if args.account_rotate is not None:
        overrides["account_rotate_seconds"] = max(0.0, args.account_rotate)
    if args.log_level:
        overrides["log_level"] = args.log_level.upper()

    settings = Settings.from_env()
    smoke = bool(overrides.get("smoke", settings.smoke))
    duration = float(overrides.get("duration", settings.duration))
    if smoke and duration == 0:
        overrides["duration"] = 30.0
    return replace(settings, **overrides) if overrides else settings
