"""Portfolio action helpers used by Locust tasks."""
from __future__ import annotations

from noise_trader.sim.persona import Persona


def run(persona: Persona) -> None:
    read = persona.credential("read")
    persona.api.portfolio.positions(read)
    persona.api.portfolio.pnl(read)
    persona.api.portfolio.buying_power(read)
