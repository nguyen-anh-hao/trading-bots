"""Order-lifecycle coverage: place, modify, cancel, replay, bulk cancel, reads."""
from __future__ import annotations

import logging
import random
import uuid
from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from .persona import Persona

log = logging.getLogger(__name__)


class LifecycleSweeper:
    @staticmethod
    def _safe(label: str, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            log.debug("lifecycle step %s failed: %s", label, exc)
            return None

    def run(self, persona: "Persona", symbol: str) -> None:
        api = persona.api
        ring = persona.keyring
        read = ring.pick("read")
        trade = ring.pick("trade")
        mid = persona.mid(symbol)

        # Place -> modify.
        order_id = persona.place_limit(
            symbol, "BUY", random.randint(1, 10), mid * 0.93, credential=trade
        )
        if order_id:
            self._safe(
                "modify",
                persona.modify,
                symbol,
                order_id,
                new_price=mid * 0.92,
            )

        # Place -> cancel (DELETE /orders).
        cancel_id = persona.place_limit(
            symbol, "SELL", random.randint(1, 10), mid * 1.07, credential=trade
        )
        if cancel_id:
            self._safe("cancel", persona.cancel, symbol, cancel_id)

        # Idempotent replay: the same client_order_id must resolve to one order.
        client_order_id = f"sweep-{uuid.uuid4().hex[:16]}"
        replay_id = persona.place_limit(
            symbol,
            "BUY",
            random.randint(1, 5),
            mid * 0.95,
            credential=trade,
            client_order_id=client_order_id,
        )
        if replay_id:
            self._safe(
                "idempotent-replay",
                persona.place_limit,
                symbol,
                "BUY",
                random.randint(1, 5),
                mid * 0.95,
                credential=trade,
                client_order_id=client_order_id,
            )
            self._safe("cancel-replay", persona.cancel, symbol, replay_id)

        # Market order (IOC) and bulk-cancel coverage.
        self._safe(
            "market-order",
            persona.place_market,
            symbol,
            "BUY",
            1,
            credential=trade,
        )
        self._safe("bulk-cancel", persona.bulk_cancel, symbol)

        # Order read models and executed trades.
        self._safe("open-orders", api.orders.open_orders, read, symbol)
        self._safe("history", api.orders.history, read, symbol=symbol)
        self._safe("trades", api.orders.trades, read, symbol=symbol)
