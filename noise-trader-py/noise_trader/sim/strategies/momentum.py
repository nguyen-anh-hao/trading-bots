"""Trend following on the local rolling price history."""
from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from ..persona import Persona


def run(persona: "Persona", symbol: str) -> None:
    recent = persona.recent(symbol, 3)
    if len(recent) < 2:
        return
    side = "BUY" if recent[-1] >= recent[0] else "SELL"
    mid = persona.mid(symbol)
    factor = 1 + random.uniform(0.002, 0.02) * (1 if side == "SELL" else -1)
    persona.place_limit(symbol, side, random.randint(1, 25), mid * factor)
