"""Thin Locust entrypoint.

Run from this directory:

    locust -f locustfile.py --host http://localhost:8080

Locust discovers both user classes. Use ``--class-picker`` to run only the
REST trader or only the WebSocket subscriber.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from loadtest.preflight import gateway_preflight  # noqa: F401,E402
from loadtest.rest_user import TradingUser  # noqa: E402
from loadtest.ws_user import MarketDataWsUser  # noqa: F401,E402

__all__ = ["TradingUser", "MarketDataWsUser"]
