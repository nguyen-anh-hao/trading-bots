"""Thread-safe counters used by the simulator and the Locust helpers."""
from __future__ import annotations

import threading
import time
from collections import Counter, deque
from typing import Deque, Dict


class Stats:
    """Collect HTTP latency/status, endpoint coverage and WebSocket activity."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.http_total = 0
        self.http_failures = 0
        self.statuses: Counter[int] = Counter()
        self.endpoints: Counter[str] = Counter()
        self.failed_endpoints: Counter[str] = Counter()
        self._latencies_ms: Deque[float] = deque(maxlen=5000)
        self.ws_connects = 0
        self.ws_disconnects = 0
        self.ws_messages = 0
        self.ws_malformed = 0
        self.ws_by_type: Counter[str] = Counter()
        self.ws_bytes = 0
        self.errors: Deque[str] = deque(maxlen=50)
        self.started_at = time.time()

    def record_http(
        self,
        endpoint: str,
        method: str,
        status: int,
        latency_ms: float,
        error: str | None = None,
    ) -> None:
        with self._lock:
            self.http_total += 1
            self.statuses[status] += 1
            self.endpoints[endpoint] += 1
            self._latencies_ms.append(latency_ms)
            if status == 0 or status >= 500:
                self.http_failures += 1
                self.failed_endpoints[endpoint] += 1
                if error:
                    self.errors.append(f"{method} {endpoint}: {error}")
            elif error:
                self.errors.append(f"{method} {endpoint}: {error}")

    def record_error(self, message: str) -> None:
        with self._lock:
            self.errors.append(message)

    def record_ws_connect(self) -> None:
        with self._lock:
            self.ws_connects += 1

    def record_ws_disconnect(self) -> None:
        with self._lock:
            self.ws_disconnects += 1

    def record_ws_message(self, msg_type: str, size: int) -> None:
        with self._lock:
            self.ws_messages += 1
            self.ws_bytes += size
            self.ws_by_type[msg_type] += 1

    def record_ws_malformed(self) -> None:
        with self._lock:
            self.ws_malformed += 1

    def has_endpoint(self, endpoint: str) -> bool:
        with self._lock:
            return self.endpoints[endpoint] > 0

    def percentiles(self) -> Dict[str, float]:
        with self._lock:
            values = sorted(self._latencies_ms)
        if not values:
            return {"p50": 0.0, "p95": 0.0, "p99": 0.0}

        def pick(q: float) -> float:
            idx = min(len(values) - 1, max(0, int(len(values) * q) - 1))
            return values[idx]

        return {"p50": pick(0.50), "p95": pick(0.95), "p99": pick(0.99)}

    def snapshot(self) -> dict:
        with self._lock:
            statuses = dict(self.statuses)
            endpoints = dict(self.endpoints)
            failed_endpoints = dict(self.failed_endpoints)
            ws_by_type = dict(self.ws_by_type)
            failures = self.http_failures
            total = self.http_total
            errors = list(self.errors)
            ws_bytes = self.ws_bytes
            ws_connects = self.ws_connects
            ws_disconnects = self.ws_disconnects
            ws_messages = self.ws_messages
            ws_malformed = self.ws_malformed
        return {
            "http_total": total,
            "http_failures": failures,
            "statuses": statuses,
            "endpoints": endpoints,
            "failed_endpoints": failed_endpoints,
            "latency_ms": self.percentiles(),
            "ws_connects": ws_connects,
            "ws_disconnects": ws_disconnects,
            "ws_messages": ws_messages,
            "ws_malformed": ws_malformed,
            "ws_by_type": ws_by_type,
            "ws_bytes": ws_bytes,
            "errors": errors,
            "uptime_seconds": round(time.time() - self.started_at, 1),
        }

    def summary(self) -> str:
        snap = self.snapshot()
        latency = snap["latency_ms"]
        lines = [
            "=" * 78,
            "noise-trader report",
            "=" * 78,
            f"uptime              : {snap['uptime_seconds']}s",
            f"http requests       : {snap['http_total']} (failures={snap['http_failures']})",
            f"status codes        : {snap['statuses']}",
            f"latency p50/p95/p99 : {latency['p50']:.1f} / {latency['p95']:.1f} / {latency['p99']:.1f} ms",
            f"endpoints covered   : {len(snap['endpoints'])}",
            f"failed endpoints    : {snap['failed_endpoints']}",
            f"websocket           : connects={snap['ws_connects']} disconnects={snap['ws_disconnects']} "
            f"messages={snap['ws_messages']} malformed={snap['ws_malformed']} bytes={snap['ws_bytes']}",
            f"websocket by type   : {snap['ws_by_type']}",
        ]
        if snap["errors"]:
            lines.append("last errors:")
            lines.extend(f"  - {err}" for err in snap["errors"][-10:])
        lines.append("=" * 78)
        return "\n".join(lines)

    def endpoint_table(self) -> str:
        with self._lock:
            endpoints = sorted(self.endpoints.items())
        width = max((len(name) for name, _ in endpoints), default=10)
        return "\n".join(f"{name:<{width}}  {count}" for name, count in endpoints)
