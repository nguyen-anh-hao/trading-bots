"""A single trading persona: state, order helpers and the simulation loop."""
from __future__ import annotations

import logging
import random
import threading
import time
import uuid
from typing import Any

from ..account_factory import AccountFactory
from ..api import ApiBundle
from ..http_client import HttpTransport
from ..key_ring import Account, KeyCredential, KeyRing
from ..market.price_cache import PriceCache
from ..settings import Settings
from ..stats import Stats
from .order_manager import OpenOrder, OrderManager
from .seeder import Seeder
from .strategies import registry
from .sweeper import Sweeper

log = logging.getLogger(__name__)


class Persona:
    def __init__(
        self,
        *,
        index: int,
        settings: Settings,
        account: Account,
        keyring: KeyRing,
        api: ApiBundle,
        transport: HttpTransport,
        stats: Stats,
        price_cache: PriceCache | None = None,
        factory: AccountFactory | None = None,
        seeder: Seeder | None = None,
        sweeper: Sweeper | None = None,
    ) -> None:
        self.index = index
        self.settings = settings
        self.account = account
        self.keyring = keyring
        self.api = api
        self.transport = transport
        self.stats = stats
        self.price_cache = price_cache or PriceCache(settings)
        self.factory = factory
        self.seeder = seeder
        self.sweeper = sweeper or Sweeper()
        self.open_orders = OrderManager()
        self.spoofs: dict[tuple[str, int], float] = {}
        self.started_at = time.monotonic()
        self.next_sweep_at = time.monotonic() + random.uniform(
            1.0, max(2.0, settings.sweep_interval)
        )
        self.orders_placed = 0

    # ------------------------------------------------------------------ state
    def credential(self, required: str = "read") -> KeyCredential:
        return self.keyring.pick(required)

    def refresh(self, symbol: str) -> float:
        return self.price_cache.refresh(
            self.api.market_data, self.credential("read"), symbol
        )

    def mid(self, symbol: str) -> float:
        return self.price_cache.mid(symbol)

    def sma(self, symbol: str, window: int = 6) -> float:
        return self.price_cache.sma(symbol, window)

    def recent(self, symbol: str, count: int = 3) -> list[float]:
        return self.price_cache.recent(symbol, count)

    # ----------------------------------------------------------------- orders
    @staticmethod
    def _parse_order(response: Any) -> tuple[int | None, str, dict]:
        if response is None or response.status_code != 200:
            return None, "", {}
        try:
            data = response.json() or {}
        except ValueError:
            return None, "", {}
        if not isinstance(data, dict):
            return None, "", {}
        order_id = data.get("order_id")
        status = str(data.get("status") or "").upper()
        try:
            numeric_id = int(order_id) if order_id else None
        except (TypeError, ValueError):
            numeric_id = None
        return numeric_id, status, data

    def _place(
        self,
        symbol: str,
        side: str,
        quantity: int | float,
        *,
        order_type: str,
        price: float | None,
        tif: str,
        credential: KeyCredential | None = None,
        client_order_id: str | None = None,
    ) -> int | None:
        credential = credential or self.credential("trade")
        cid = client_order_id or f"nt-{self.account.account_id}-{uuid.uuid4().hex[:16]}"
        response = self.api.orders.place(
            credential,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            time_in_force=tif,
            client_order_id=cid,
        )
        self.orders_placed += 1
        order_id, status, _ = self._parse_order(response)
        if order_id and status in {"NEW", "PARTIALLY_FILLED"}:
            self.open_orders.remember(
                OpenOrder(
                    order_id=order_id,
                    symbol=symbol,
                    side=side,
                    price=price,
                    client_order_id=cid,
                )
            )
        return order_id

    def place_limit(
        self,
        symbol: str,
        side: str,
        quantity: int | float,
        price: float | None,
        *,
        tif: str = "GTC",
        credential: KeyCredential | None = None,
        client_order_id: str | None = None,
    ) -> int | None:
        safe_price = max(0.01, float(price)) if price is not None else None
        return self._place(
            symbol,
            side,
            quantity,
            order_type="LIMIT",
            price=safe_price,
            tif=tif,
            credential=credential,
            client_order_id=client_order_id,
        )

    def place_market(
        self,
        symbol: str,
        side: str,
        quantity: int | float,
        *,
        tif: str = "IOC",
        credential: KeyCredential | None = None,
        client_order_id: str | None = None,
        price: float | None = None,
    ) -> int | None:
        # The matching engine ignores price for MARKET orders, but order-service
        # persists it into a NUMERIC column. Supplying the current mid as a
        # reference price keeps that write path valid.
        reference = price if price is not None else self.mid(symbol)
        return self._place(
            symbol,
            side,
            quantity,
            order_type="MARKET",
            price=reference,
            tif=tif,
            credential=credential,
            client_order_id=client_order_id,
        )

    def cancel(self, symbol: str, order_id: int) -> bool:
        response = self.api.orders.cancel(self.credential("trade"), order_id, symbol)
        self.open_orders.forget(symbol, order_id)
        return response.status_code == 200

    def modify(
        self,
        symbol: str,
        order_id: int,
        *,
        new_price: float | None = None,
        new_quantity: int | float | None = None,
    ) -> bool:
        response = self.api.orders.modify(
            self.credential("trade"),
            order_id=order_id,
            new_price=new_price,
            new_quantity=new_quantity,
        )
        if response.status_code != 200:
            return False
        try:
            data = response.json() or {}
        except ValueError:
            data = {}
        old = self.open_orders.get(symbol, order_id) or self.open_orders.pick(symbol)
        self.open_orders.forget(symbol, order_id)
        if not data.get("success"):
            return False
        new_id = data.get("new_order_id")
        try:
            numeric_id = int(new_id) if new_id else None
        except (TypeError, ValueError):
            numeric_id = None
        if numeric_id:
            self.open_orders.remember(
                OpenOrder(
                    order_id=numeric_id,
                    symbol=symbol,
                    side=old.side if old else "BUY",
                    price=new_price if new_price is not None else (old.price if old else None),
                    client_order_id=old.client_order_id if old else None,
                )
            )
        return True

    def bulk_cancel(self, symbol: str | None = None) -> bool:
        response = self.api.orders.bulk_cancel(self.credential("trade"), symbol=symbol)
        if response.status_code == 200:
            if symbol:
                self.open_orders.clear_symbol(symbol)
            else:
                self.open_orders.clear_all()
            return True
        return False

    def reap_spoofs(self, symbol: str) -> None:
        now = time.time()
        for (spoof_symbol, order_id), expires in list(self.spoofs.items()):
            if spoof_symbol == symbol and now >= expires:
                try:
                    self.cancel(symbol, order_id)
                finally:
                    self.spoofs.pop((spoof_symbol, order_id), None)

    # --------------------------------------------------------------- lifecycle
    def seed(self) -> None:
        if self.seeder is None:
            return
        self.seeder.seed(self)
        self.started_at = time.monotonic()

    def maybe_rotate(self) -> None:
        if self.factory is None or self.settings.account_rotate_seconds <= 0:
            return
        if time.monotonic() - self.started_at < self.settings.account_rotate_seconds:
            return
        self.rotate()

    def rotate(self) -> None:
        if self.factory is None:
            return
        old_id = self.account.account_id
        try:
            self.bulk_cancel()
        except Exception:
            pass
        account, ring = self.factory.create(f"noise-rot-{self.index}")
        self.account = account
        self.keyring = ring
        self.open_orders.clear_all()
        self.spoofs.clear()
        self.seed()
        log.info("persona %s rotated account %s -> %s", self.index, old_id, account.account_id)

    def cleanup(self) -> None:
        try:
            self.bulk_cancel()
        except Exception:
            pass
        try:
            self.transport.close()
        except Exception:
            pass

    # -------------------------------------------------------------------- loop
    def run(self, stop_event: threading.Event) -> None:
        while not stop_event.is_set():
            try:
                symbol = random.choice(self.settings.symbols)
                self.refresh(symbol)
                registry.pick()(self, symbol)
                self.reap_spoofs(symbol)

                if len(self.open_orders) > 150:
                    self.bulk_cancel()

                if random.random() < 0.2:
                    pending = self.open_orders.pick(symbol) or self.open_orders.pick()
                    if pending is not None:
                        self.cancel(pending.symbol, pending.order_id)

                now = time.monotonic()
                if now >= self.next_sweep_at:
                    self.sweeper.run(self)
                    self.next_sweep_at = now + self.settings.sweep_interval * random.uniform(
                        0.8, 1.2
                    )

                self.maybe_rotate()
            except Exception as exc:
                self.stats.record_error(f"persona {self.index}: {exc}")
                log.debug("persona %s iteration failed: %s", self.index, exc)

            stop_event.wait(random.expovariate(self.settings.trade_rate))

