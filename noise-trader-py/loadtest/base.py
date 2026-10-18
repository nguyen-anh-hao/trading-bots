"""Shared Locust user base: account/key provisioning and custom metrics.

Locust's automatic HTTP instrumentation is bypassed on purpose: a plain
``requests.Session`` is used and :class:`HttpTransport` fires one Locust event
per request. That lets negative-auth probes (401/403) stay green while real
5xx/transport errors are reported as failures.
"""
from __future__ import annotations

import random
import uuid

from locust import HttpUser

from noise_trader.account_factory import AccountFactory
from noise_trader.api import ApiBundle
from noise_trader.http_client import HttpTransport
from noise_trader.settings import Settings
from noise_trader.sim.persona import Persona
from noise_trader.sim.seeder import Seeder
from noise_trader.stats import Stats


class GatewayUserBase(HttpUser):
    abstract = True
    seed_on_start = True
    weight = 1

    def on_start(self) -> None:
        self.settings = Settings.from_env(gateway_url=self.host or "http://localhost:8080")
        self.stats = Stats()
        self.transport = HttpTransport(
            self.settings.gateway,
            timeout=self.settings.request_timeout,
            sign_requests=self.settings.sign_requests,
            stats=self.stats,
            session=HttpTransport._new_session(),
            on_request=self._fire_http,
        )
        self.api = ApiBundle.from_transport(self.transport)
        factory = AccountFactory(self.settings, self.api.accounts)
        account, ring = factory.create(f"lt-{uuid.uuid4().hex[:8]}")
        self.persona = Persona(
            index=random.randint(1, 1_000_000),
            settings=self.settings,
            account=account,
            keyring=ring,
            api=self.api,
            transport=self.transport,
            stats=self.stats,
            factory=factory,
            seeder=Seeder(self.settings),
        )
        if self.seed_on_start:
            self.persona.seed()

    def on_stop(self) -> None:
        try:
            self.persona.cleanup()
        except Exception:
            pass

    def _fire_http(
        self,
        method: str,
        endpoint: str,
        elapsed_ms: float,
        status: int,
        error: Exception | None,
        size: int,
    ) -> None:
        if error is None and (status == 0 or status >= 500):
            error = Exception(f"HTTP {status}")
        self.environment.events.request.fire(
            request_type=method,
            name=endpoint,
            response_time=elapsed_ms,
            response_length=size,
            exception=error,
            context={"status": status},
        )
