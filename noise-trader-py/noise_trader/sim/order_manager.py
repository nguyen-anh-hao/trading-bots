"""Per-persona open-order and spoof bookkeeping."""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Iterable


@dataclass
class OpenOrder:
    order_id: int
    symbol: str
    side: str
    price: float | None = None
    client_order_id: str | None = None


class OrderManager:
    def __init__(self) -> None:
        self._open: dict[str, list[OpenOrder]] = {}
        self._recent: list[OpenOrder] = []

    def remember(self, order: OpenOrder) -> None:
        self._open.setdefault(order.symbol, []).append(order)
        self._recent.append(order)
        if len(self._recent) > 300:
            del self._recent[:100]

    def forget(self, symbol: str, order_id: int) -> None:
        bucket = self._open.get(symbol, [])
        self._open[symbol] = [order for order in bucket if order.order_id != order_id]
        if not self._open[symbol]:
            self._open.pop(symbol, None)

    def get(self, symbol: str, order_id: int) -> OpenOrder | None:
        for order in self._open.get(symbol, []):
            if order.order_id == order_id:
                return order
        return None

    def pick(self, symbol: str | None = None) -> OpenOrder | None:
        if symbol:
            candidates = self._open.get(symbol, [])
        else:
            candidates = [order for bucket in self._open.values() for order in bucket]
        return random.choice(candidates) if candidates else None

    def all_for(self, symbol: str | None = None) -> list[OpenOrder]:
        if symbol:
            return list(self._open.get(symbol, []))
        return [order for bucket in self._open.values() for order in bucket]

    def recent(self, limit: int = 20) -> Iterable[OpenOrder]:
        return self._recent[-limit:]

    def clear_symbol(self, symbol: str) -> None:
        self._open.pop(symbol, None)

    def clear_all(self) -> None:
        self._open.clear()

    def __len__(self) -> int:
        return sum(len(bucket) for bucket in self._open.values())
