"""Order-lifecycle churn: modify, cancel and bulk-cancel paths."""
from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from ..persona import Persona


def run(persona: "Persona", symbol: str) -> None:
    mid = persona.mid(symbol)
    side = random.choice(("BUY", "SELL"))
    price = mid * (1 - 0.02) if side == "BUY" else mid * (1 + 0.02)
    order_id = persona.place_limit(symbol, side, random.randint(1, 20), price)
    if not order_id:
        return

    roll = random.random()
    if roll < 0.45:
        new_price = price * (1 - 0.003) if side == "BUY" else price * (1 + 0.003)
        persona.modify(symbol, order_id, new_price=new_price)
    elif roll < 0.80:
        persona.cancel(symbol, order_id)
    else:
        persona.bulk_cancel(symbol)
