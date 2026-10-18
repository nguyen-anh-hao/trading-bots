"""Spoofing: place a large non-marketable order and cancel it shortly after."""
from __future__ import annotations

import random
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from ..persona import Persona


def run(persona: "Persona", symbol: str) -> None:
    mid = persona.mid(symbol)
    side = random.choice(("BUY", "SELL"))
    distance = random.uniform(0.03, 0.12)
    price = mid * (1 - distance) if side == "BUY" else mid * (1 + distance)
    order_id = persona.place_limit(
        symbol, side, random.randint(100, 1200), price, tif="GTC"
    )
    if order_id:
        persona.spoofs[(symbol, order_id)] = time.time() + random.uniform(0.8, 2.0)
