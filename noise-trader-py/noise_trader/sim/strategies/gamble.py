"""Random retail flow: mix of aggressive market orders and far limits."""
from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from ..persona import Persona


def run(persona: "Persona", symbol: str) -> None:
    side = random.choice(("BUY", "SELL"))
    mid = persona.mid(symbol)
    quantity = random.choice((1, 5, 20, 50, 150, 400))
    if random.random() < 0.55:
        persona.place_market(symbol, side, quantity)
        return
    offset = mid * random.uniform(0.001, 0.12)
    price = mid + offset if side == "SELL" else mid - offset
    persona.place_limit(
        symbol,
        side,
        quantity,
        price,
        tif=random.choice(("GTC", "IOC", "FOK")),
    )
