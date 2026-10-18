"""Order action helpers used by Locust tasks."""
from __future__ import annotations

import random
import uuid

from noise_trader.sim.persona import Persona


def _symbol(persona: Persona) -> str:
    return random.choice(persona.settings.symbols)


def place_limit(persona: Persona) -> None:
    symbol = _symbol(persona)
    mid = persona.refresh(symbol)
    side = random.choice(("BUY", "SELL"))
    offset = mid * random.uniform(0.001, 0.05)
    price = mid + offset if side == "SELL" else mid - offset
    persona.place_limit(
        symbol,
        side,
        random.choice((1, 5, 20, 50, 150, 400)),
        price,
        tif=random.choice(("GTC", "IOC", "FOK")),
    )


def place_market(persona: Persona) -> None:
    symbol = _symbol(persona)
    persona.refresh(symbol)
    persona.place_market(
        symbol,
        random.choice(("BUY", "SELL")),
        random.choice((1, 5, 20, 50, 150, 400)),
    )


def modify(persona: Persona) -> None:
    symbol = _symbol(persona)
    pending = persona.open_orders.pick(symbol)
    if pending is None:
        place_limit(persona)
        pending = persona.open_orders.pick(symbol)
    if pending is None:
        return
    mid = persona.mid(symbol)
    delta = random.uniform(0.001, 0.02)
    price = mid * (1 + delta) if pending.side == "SELL" else mid * (1 - delta)
    persona.modify(symbol, pending.order_id, new_price=price)


def cancel(persona: Persona) -> None:
    symbol = _symbol(persona)
    pending = persona.open_orders.pick(symbol) or persona.open_orders.pick()
    if pending is None:
        place_limit(persona)
        pending = persona.open_orders.pick(symbol) or persona.open_orders.pick()
    if pending is not None:
        persona.cancel(pending.symbol, pending.order_id)


def bulk_cancel(persona: Persona) -> None:
    persona.bulk_cancel(random.choice((None, _symbol(persona))))


def read_orders(persona: Persona) -> None:
    read = persona.credential("read")
    symbol = _symbol(persona)
    persona.api.orders.open_orders(read, symbol)
    persona.api.orders.history(read, symbol=symbol)
    persona.api.orders.trades(read, symbol=symbol)


def idempotent_replay(persona: Persona) -> None:
    symbol = _symbol(persona)
    mid = persona.refresh(symbol)
    cid = f"lt-idem-{uuid.uuid4().hex[:16]}"
    order_id = persona.place_limit(
        symbol,
        "BUY",
        random.randint(1, 5),
        mid * 0.95,
        client_order_id=cid,
    )
    # Same client_order_id: the service must return the original order or 409.
    persona.place_limit(
        symbol,
        "BUY",
        random.randint(1, 5),
        mid * 0.95,
        client_order_id=cid,
    )
    if order_id:
        persona.cancel(symbol, order_id)


def lifecycle(persona: Persona) -> None:
    from noise_trader.sim.lifecycle import LifecycleSweeper

    LifecycleSweeper().run(persona, _symbol(persona))
