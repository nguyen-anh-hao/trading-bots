"""Market-data action helpers used by Locust tasks."""
from __future__ import annotations

import random

from noise_trader.api.market_data import OHLCV_INTERVALS
from noise_trader.sim.persona import Persona


def run(persona: Persona) -> None:
    read = persona.credential("read")
    symbol = random.choice(persona.settings.symbols)
    persona.api.market_data.ticker(read, symbol)
    persona.api.market_data.book(read, symbol, random.choice((5, 10, 20, 50)))
    persona.api.market_data.trades_tape(read, symbol)
    persona.api.market_data.ohlcv(
        read,
        symbol,
        random.choice(OHLCV_INTERVALS),
        random.choice((60, 120, 240)),
    )
