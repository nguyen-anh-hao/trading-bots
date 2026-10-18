"""Incentives action helpers used by Locust tasks."""
from __future__ import annotations

import random

from noise_trader.sim.persona import Persona


def run(persona: Persona) -> None:
    read = persona.credential("read")
    persona.api.incentives.fee_tiers(read)
    persona.api.incentives.leaderboard(read)
    persona.api.incentives.redeem_voucher(
        read, random.choice(("WELCOME50", "FEE50", "NOISE-INVALID"))
    )
