"""Bootstrap the gateway, provision accounts and start WebSocket listeners."""
from __future__ import annotations

import logging
import random
import threading
import time

from .account_factory import AccountFactory
from .api import ApiBundle
from .http_client import HttpTransport
from .market.price_cache import PriceCache
from .market.websocket import MarketStream, Subscription
from .settings import Settings
from .sim.persona import Persona
from .sim.seeder import Seeder
from .stats import Stats

log = logging.getLogger(__name__)


def wait_for_health(api: ApiBundle, timeout: float = 30.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            response = api.public.health()
            if response.status_code == 200:
                return True
        except Exception as exc:
            log.debug("health probe failed: %s", exc)
        time.sleep(1.0)
    return False


def subscription(settings: Settings, connection_index: int) -> Subscription:
    symbols = list(settings.symbols)
    channels = list(settings.channels)
    if connection_index == 0:
        return Subscription(tuple(symbols), tuple(channels))
    if connection_index == 1:
        chosen = random.sample(symbols, max(1, len(symbols) // 2))
        return Subscription(tuple(chosen), ("ticker",))
    chosen = random.sample(symbols, max(1, min(3, len(symbols))))
    subset = random.choice((("trade",), ("candle",), ("trade", "candle")))
    return Subscription(tuple(chosen), subset)


def start_ws(
    persona: Persona,
    settings: Settings,
    stats: Stats,
    threads: list[threading.Thread],
    streams: list[MarketStream],
) -> None:
    if not settings.ws_enabled:
        return
    for index in range(settings.ws_connections_per_bot):
        stream = MarketStream(
            settings.websocket,
            subscription(settings, index),
            api_key=persona.keyring.pick("read").api_key,
            stats=stats,
            reconnect_min=settings.ws_reconnect_min,
            reconnect_max=settings.ws_reconnect_max,
            connect_timeout=settings.request_timeout,
        )
        thread = threading.Thread(
            target=stream.run_forever,
            name=f"ws-{persona.index}-{index}",
            daemon=True,
        )
        thread.start()
        streams.append(stream)
        threads.append(thread)


def provision(
    settings: Settings, stats: Stats
) -> tuple[list[Persona], list[MarketStream], HttpTransport]:
    bootstrap_transport = HttpTransport(
        settings.gateway,
        timeout=settings.request_timeout,
        sign_requests=settings.sign_requests,
        stats=stats,
    )
    bootstrap_api = ApiBundle.from_transport(bootstrap_transport)
    if not wait_for_health(bootstrap_api, timeout=30.0):
        raise SystemExit(
            f"api-gateway is not healthy at {settings.gateway}/health; start the stack first"
        )

    factory = AccountFactory(settings, bootstrap_api.accounts)
    seeder = Seeder(settings)
    personas: list[Persona] = []
    for index in range(settings.num_bots):
        account, ring = factory.create(f"noise-{index}")
        transport = HttpTransport(
            settings.gateway,
            timeout=settings.request_timeout,
            sign_requests=settings.sign_requests,
            stats=stats,
        )
        api = ApiBundle.from_transport(transport)
        persona = Persona(
            index=index,
            settings=settings,
            account=account,
            keyring=ring,
            api=api,
            transport=transport,
            stats=stats,
            price_cache=PriceCache(settings),
            factory=factory,
            seeder=seeder,
        )
        persona.seed()
        personas.append(persona)
        log.info("persona %s ready with account %s", index, account.account_id)

    # Warm up cross-account matching so WS trade/candle frames have a chance to
    # appear even in a short smoke run.
    if len(personas) >= 2:
        for persona in personas[:2]:
            symbol = settings.symbols[0]
            try:
                persona.refresh(symbol)
                persona.place_market(symbol, "BUY", 2)
            except Exception as exc:
                log.debug("warmup order failed: %s", exc)

    streams: list[MarketStream] = []
    threads: list[threading.Thread] = []
    for persona in personas:
        start_ws(persona, settings, stats, threads, streams)
    return personas, streams, bootstrap_transport
