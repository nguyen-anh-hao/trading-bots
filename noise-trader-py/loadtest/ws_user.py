"""WebSocket Locust user: many subscriptions, reconnect and live metrics."""
from __future__ import annotations

import time

import gevent
from locust import between, task

from loadtest.base import GatewayUserBase
from noise_trader.bootstrap import subscription
from noise_trader.market.websocket import MarketStream


class MarketDataWsUser(GatewayUserBase):
    """Owns one or more public ``/ws`` connections and reports per-type metrics."""

    abstract = False
    weight = 1
    wait_time = between(0.5, 2.0)
    seed_on_start = False

    def on_start(self) -> None:
        super().on_start()
        self._streams: list[tuple[MarketStream, gevent.Greenlet]] = []
        self._started_at = time.monotonic()
        self._last_rotate = time.monotonic()
        self._next_index = 0
        for _ in range(self.settings.ws_connections_per_bot):
            self._add_stream()

    def _add_stream(self) -> None:
        index = self._next_index
        self._next_index += 1
        stream = MarketStream(
            self.settings.websocket,
            subscription(self.settings, index),
            api_key=self.persona.keyring.pick("read").api_key,
            stats=self.persona.stats,
            reconnect_min=self.settings.ws_reconnect_min,
            reconnect_max=self.settings.ws_reconnect_max,
            connect_timeout=self.settings.request_timeout,
            on_message=self._on_message,
        )
        greenlet = gevent.spawn(stream.run_forever)
        self._streams.append((stream, greenlet))

    def _on_message(self, msg_type: str, size: int, latency_ms: float) -> None:
        self.environment.events.request.fire(
            request_type="WS",
            name=f"ws_{msg_type}",
            response_time=max(0.0, latency_ms),
            response_length=size,
            exception=None,
            context={},
        )

    @task(4)
    def check_stream_health(self) -> None:
        snap = self.persona.stats.snapshot()
        if snap["ws_malformed"] > 0:
            self.environment.events.request.fire(
                request_type="WS",
                name="ws_malformed",
                response_time=0.0,
                response_length=0,
                exception=Exception(f"{snap['ws_malformed']} malformed frames"),
            )
        if time.monotonic() - self._started_at > 10 and snap["ws_connects"] == 0:
            self.environment.events.request.fire(
                request_type="WS",
                name="ws_connect",
                response_time=0.0,
                response_length=0,
                exception=Exception("no WebSocket connection established"),
            )

    @task(1)
    def rotate_subscription(self) -> None:
        if time.monotonic() - self._last_rotate < 20.0 or not self._streams:
            return
        self._last_rotate = time.monotonic()
        stream, greenlet = self._streams.pop(0)
        stream.stop()
        greenlet.join(timeout=2.0)
        self._add_stream()

    def on_stop(self) -> None:
        for stream, greenlet in self._streams:
            stream.stop()
            greenlet.join(timeout=2.0)
        self._streams.clear()
        super().on_stop()
