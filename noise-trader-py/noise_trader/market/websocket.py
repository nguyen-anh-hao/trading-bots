"""Reconnecting WebSocket client for the gateway's public market-data stream."""
from __future__ import annotations

import json
import logging
import random
import threading
import time
from dataclasses import dataclass
from typing import Callable
from urllib.parse import urlencode

import websocket
from websocket import WebSocketConnectionClosedException, WebSocketTimeoutException

from ..stats import Stats

log = logging.getLogger(__name__)

VALID_TYPES = {"snapshot", "ticker", "candle", "trade"}
MessageHook = Callable[[str, int, float], None]


@dataclass(frozen=True)
class Subscription:
    symbols: tuple[str, ...]
    channels: tuple[str, ...]


class MarketStream:
    """Maintains one ``/ws`` connection and reconnects with jittered backoff."""

    def __init__(
        self,
        url: str,
        subscription: Subscription,
        *,
        api_key: str | None = None,
        stats: Stats | None = None,
        reconnect_min: float = 1.0,
        reconnect_max: float = 30.0,
        connect_timeout: float = 5.0,
        read_timeout: float = 2.0,
        on_message: MessageHook | None = None,
    ) -> None:
        self.url = url
        self.subscription = subscription
        self.api_key = api_key
        self.stats = stats or Stats()
        self.reconnect_min = max(0.2, reconnect_min)
        self.reconnect_max = max(self.reconnect_min, reconnect_max)
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.on_message = on_message
        self._stop = threading.Event()
        self._ws: websocket.WebSocket | None = None

    def _endpoint(self) -> str:
        params = {
            "symbols": ",".join(self.subscription.symbols),
            "channels": ",".join(self.subscription.channels),
        }
        if self.api_key:
            # The gateway keeps /ws public, but the browser sends api_key too.
            # Keeping it here exercises the same URL shape as the frontend.
            params["api_key"] = self.api_key
        query = urlencode(params)
        separator = "&" if "?" in self.url else "?"
        return f"{self.url}{separator}{query}"

    def stop(self) -> None:
        self._stop.set()
        ws = self._ws
        if ws is not None:
            try:
                ws.close()
            except Exception:
                pass

    def _record(self, frame: str, latency_ms: float) -> None:
        try:
            message = json.loads(frame)
        except (ValueError, TypeError):
            self.stats.record_ws_malformed()
            return
        msg_type = message.get("type") if isinstance(message, dict) else None
        if msg_type not in VALID_TYPES:
            self.stats.record_ws_malformed()
            return
        self.stats.record_ws_message(msg_type, len(frame))
        if self.on_message is not None:
            self.on_message(msg_type, len(frame), latency_ms)

    def _connect_once(self) -> float:
        """Run one connection. Returns how long it stayed connected."""
        endpoint = self._endpoint()
        ws = websocket.create_connection(
            endpoint,
            timeout=self.connect_timeout,
            enable_multithread=True,
        )
        ws.settimeout(self.read_timeout)
        self._ws = ws
        self.stats.record_ws_connect()
        connected_at = time.monotonic()
        last_message_at = time.perf_counter()
        try:
            while not self._stop.is_set():
                try:
                    frame = ws.recv()
                except WebSocketTimeoutException:
                    continue
                except (WebSocketConnectionClosedException, OSError):
                    break
                if frame is None or frame == "":
                    break
                if isinstance(frame, bytes):
                    frame = frame.decode("utf-8", errors="replace")
                now = time.perf_counter()
                latency_ms = (now - last_message_at) * 1000.0
                last_message_at = now
                self._record(frame, latency_ms)
        finally:
            self.stats.record_ws_disconnect()
            self._ws = None
            try:
                ws.close()
            except Exception:
                pass
        return time.monotonic() - connected_at

    def run_forever(self) -> None:
        backoff = self.reconnect_min
        while not self._stop.is_set():
            try:
                duration = self._connect_once()
                if duration >= 10.0:
                    backoff = self.reconnect_min
            except Exception as exc:
                log.debug("websocket connect failed for %s: %s", self.subscription, exc)
                if self._stop.is_set():
                    break
                delay = min(self.reconnect_max, backoff) * random.uniform(0.7, 1.3)
                self._stop.wait(delay)
                backoff = min(self.reconnect_max, backoff * 1.7)
                continue
            if self._stop.is_set():
                break
            delay = min(self.reconnect_max, backoff) * random.uniform(0.7, 1.3)
            self._stop.wait(delay)
            backoff = min(self.reconnect_max, backoff * 1.7)
