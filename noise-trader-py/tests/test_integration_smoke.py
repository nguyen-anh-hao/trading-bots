"""Optional live smoke test.

Enable explicitly to avoid creating accounts in CI:

    RUN_GATEWAY_INTEGRATION=1 GATEWAY_URL=http://localhost:8080 pytest -q
"""
from __future__ import annotations

import os

import pytest

from noise_trader.account_factory import AccountFactory
from noise_trader.api import ApiBundle
from noise_trader.http_client import HttpTransport
from noise_trader.settings import Settings
from noise_trader.stats import Stats

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_GATEWAY_INTEGRATION") != "1",
    reason="set RUN_GATEWAY_INTEGRATION=1 to create a real account",
)


def test_health_and_account_provisioning():
    settings = Settings.from_env()
    stats = Stats()
    transport = HttpTransport(
        settings.gateway,
        timeout=settings.request_timeout,
        sign_requests=settings.sign_requests,
        stats=stats,
    )
    api = ApiBundle.from_transport(transport)
    try:
        health = api.public.health()
        assert health.status_code == 200
        account, ring = AccountFactory(settings, api.accounts).create("pytest")
        assert account.account_id > 0
        assert len(ring.all()) >= 2
        assert api.accounts.balances(ring.pick("read")).status_code == 200
    finally:
        transport.close()
