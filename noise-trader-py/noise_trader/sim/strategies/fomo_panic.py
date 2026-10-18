"""Irrational behaviour: FOMO chasing and panic dumping."""
from __future__ import annotations

import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from ..persona import Persona


def fomo(persona: "Persona", symbol: str) -> None:
    recent = persona.recent(symbol, 2)
    if len(recent) == 2 and recent[1] > recent[0] * 1.005:
        persona.place_market(symbol, "BUY", random.randint(30, 200))


def panic(persona: "Persona", symbol: str) -> None:
    recent = persona.recent(symbol, 2)
    if len(recent) == 2 and recent[1] < recent[0] * 0.995:
        persona.place_market(symbol, "SELL", random.randint(30, 200))
