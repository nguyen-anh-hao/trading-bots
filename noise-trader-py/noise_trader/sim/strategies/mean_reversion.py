"""Mean reversion against the simple moving average."""
from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from ..persona import Persona


def run(persona: "Persona", symbol: str) -> None:
    mid = persona.mid(symbol)
    sma = persona.sma(symbol)
    if sma <= 0:
        return
    deviation = (mid - sma) / sma
    if abs(deviation) < 0.003:
        return
    side = "SELL" if deviation > 0 else "BUY"
    factor = 1 + random.uniform(0.002, 0.02) * (1 if side == "SELL" else -1)
    persona.place_limit(symbol, side, random.randint(1, 20), mid * factor)
