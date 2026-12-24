from __future__ import annotations

import random
import uuid

from noise_trader.sim.persona import Persona

def run(persona: Persona) -> None:
    read = (
        persona.keyring.get("reader")
        or persona.keyring.without("trade")
        or persona.credential("read")
    )
    full = persona.credential("full")
    trader = persona.keyring.get("trader") or persona.keyring.without("withdraw")
    symbol = random.choice(persona.settings.symbols)
    mid = persona.mid(symbol)

    persona.api.orders.place(
        read,
        symbol=symbol,
        side="BUY",
        order_type="LIMIT",
        quantity="1",
        price=mid * 0.9,
    )
    persona.api.accounts.deposit(read, "CASH", "1")

    if trader is not None:
        persona.api.accounts.withdraw(trader, "CASH", "1")

    persona.transport.request(
        "GET",
        "/balances",
        api_key="invalid-" + uuid.uuid4().hex,
        signed=False,
        endpoint="NEG /balances unknown-key",
    )
    persona.transport.request(
        "GET",
        "/balances",
        api_key=full.api_key,
        secret="wrong-secret",
        signed=True,
        endpoint="NEG /balances bad-signature",
    )
