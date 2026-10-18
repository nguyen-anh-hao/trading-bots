"""Two-sided market making around the current mid."""
from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from ..persona import Persona


def run(persona: "Persona", symbol: str) -> None:
    mid = persona.mid(symbol)
    spread = mid * random.uniform(0.002, 0.015)
    persona.place_limit(symbol, "BUY", random.randint(1, 15), mid - spread / 2)
    persona.place_limit(symbol, "SELL", random.randint(1, 15), mid + spread / 2)

    # Keep the local order book bounded so the account does not freeze all of
    # its cash/stock in hundreds of resting orders.
    if len(persona.open_orders) > 60:
        persona.bulk_cancel(symbol)
