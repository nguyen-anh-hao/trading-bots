"""Treasury action helpers used by Locust tasks."""
from __future__ import annotations

import random

from noise_trader.sim.persona import Persona


def run(persona: Persona) -> None:
    full = persona.credential("full")
    read = persona.credential("read")
    symbol = random.choice(persona.settings.symbols)
    persona.api.accounts.deposit(full, "CASH", "1000")
    persona.api.accounts.withdraw(full, "CASH", "100")
    persona.api.accounts.deposit(full, f"STOCK:{symbol}", "20")
    persona.api.accounts.withdraw(full, f"STOCK:{symbol}", "10")
    persona.api.accounts.balances(read)
    persona.api.accounts.ledger(read)
