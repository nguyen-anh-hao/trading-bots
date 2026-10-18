"""Periodic full-surface API sweep.

Strategies create organic flow; the sweep guarantees that every gateway
endpoint (including rare reads, vouchers and negative-auth paths) is exercised
on a regular cadence.
"""
from __future__ import annotations

import logging
import random
import uuid
from typing import Any, Callable, TYPE_CHECKING

from ..api.market_data import OHLCV_INTERVALS
from .lifecycle import LifecycleSweeper

if TYPE_CHECKING:  # pragma: no cover
    from .persona import Persona

log = logging.getLogger(__name__)


class Sweeper:
    def __init__(self) -> None:
        self.runs = 0
        self.lifecycle = LifecycleSweeper()

    @staticmethod
    def _safe(label: str, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # transport errors should not abort the sweep
            log.debug("sweep step %s failed: %s", label, exc)
            return None

    def run(self, persona: "Persona") -> None:
        self.runs += 1
        api = persona.api
        ring = persona.keyring
        read = ring.pick("read")
        full = ring.pick("full")
        symbol = random.choice(persona.settings.symbols)

        # Public gateway surface.
        self._safe("health", api.public.health)
        self._safe("metrics", api.public.metrics)
        self._safe("swagger", api.public.swagger_doc)

        # Market data: all HTTP endpoints and every supported candle interval.
        self._safe("ticker", api.market_data.ticker, read, symbol)
        self._safe("book", api.market_data.book, read, symbol, 20)
        self._safe("tape-symbol", api.market_data.trades_tape, read, symbol)
        self._safe("tape-all", api.market_data.trades_tape, read)
        for interval in OHLCV_INTERVALS:
            self._safe(
                f"ohlcv-{interval}",
                api.market_data.ohlcv,
                read,
                symbol,
                interval,
                120,
            )

        # Treasury & portfolio.
        self._safe("balances", api.accounts.balances, read)
        self._safe("ledger", api.accounts.ledger, read)
        self._safe("positions", api.portfolio.positions, read)
        self._safe("pnl", api.portfolio.pnl, read)
        self._safe("buying-power", api.portfolio.buying_power, read)

        # Incentives: valid, fee-only and invalid voucher paths.
        self._safe("fee-tiers", api.incentives.fee_tiers, read)
        self._safe("leaderboard", api.incentives.leaderboard, read)
        self._safe("voucher-welcome", api.incentives.redeem_voucher, read, "WELCOME50")
        self._safe("voucher-fee", api.incentives.redeem_voucher, read, "FEE50")
        self._safe("voucher-invalid", api.incentives.redeem_voucher, read, "NOISE-INVALID")

        # Withdraw is intentionally small but exercised on both cash and stock.
        self._safe(
            "withdraw-cash",
            api.accounts.withdraw,
            full,
            "CASH",
            persona.settings.withdraw_cash,
        )
        self._safe(
            "withdraw-stock",
            api.accounts.withdraw,
            full,
            f"STOCK:{symbol}",
            persona.settings.withdraw_stock,
        )

        self.lifecycle.run(persona, symbol)

        # Permission matrix: authenticated but insufficient permission -> 403.
        reader = ring.get("reader") or ring.without("trade") or read
        trader = ring.get("trader") or ring.without("withdraw")
        self._safe(
            "neg-deposit-reader",
            api.accounts.deposit,
            reader,
            "CASH",
            "1",
        )
        self._safe(
            "neg-order-reader",
            api.orders.place,
            reader,
            symbol=symbol,
            side="BUY",
            order_type="LIMIT",
            quantity="1",
            price=persona.mid(symbol) * 0.9,
        )
        if trader is not None:
            self._safe(
                "neg-withdraw-trader",
                api.accounts.withdraw,
                trader,
                "CASH",
                "1",
            )

        # Unknown key -> 401 unauthorized.
        self._safe(
            "neg-unknown-key",
            persona.transport.request,
            "GET",
            "/balances",
            api_key="invalid-" + uuid.uuid4().hex,
            signed=False,
            endpoint="NEG /balances unknown-key",
        )
        # Valid key with a deliberately wrong secret -> 401 bad_signature.
        self._safe(
            "neg-bad-signature",
            persona.transport.request,
            "GET",
            "/balances",
            api_key=full.api_key,
            secret="definitely-not-the-secret",
            signed=True,
            endpoint="NEG /balances bad-signature",
        )
