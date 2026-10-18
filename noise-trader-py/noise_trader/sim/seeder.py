"""Seed new accounts with cash, virtual stock, vouchers and initial liquidity."""
from __future__ import annotations

import logging
import random
from typing import TYPE_CHECKING

from ..api.market_data import MarketDataAPI
from ..key_ring import KeyCredential
from ..settings import Settings

if TYPE_CHECKING:  # pragma: no cover - avoids a runtime import cycle
    from ..sim.persona import Persona

log = logging.getLogger(__name__)


class Seeder:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def seed(self, persona: "Persona") -> None:
        api = persona.api
        ring = persona.keyring
        full = ring.pick("full")
        trade = ring.pick("trade")

        self._deposit(api.accounts, full, "CASH", self.settings.seed_cash)
        for symbol in self.settings.symbols:
            self._deposit(api.accounts, full, f"STOCK:{symbol}", self.settings.seed_stock)

        # Valid and fee-only vouchers exercise the promotion service; the
        # invalid code exercises the rejection path.
        for code in ("WELCOME50", "FEE50", "INVALID-NOISE-CODE"):
            try:
                api.incentives.redeem_voucher(ring.pick("read"), code)
            except Exception as exc:  # pragma: no cover - network safety
                log.warning("voucher %s failed: %s", code, exc)

        # Verify the account can actually be read before trading.
        try:
            api.accounts.balances(full)
            api.portfolio.buying_power(full)
        except Exception as exc:  # pragma: no cover - network safety
            log.warning("post-seed balance read failed: %s", exc)

        self._seed_quotes(persona, trade)

    def _deposit(self, accounts_api, credential: KeyCredential, asset: str, amount: str) -> None:
        try:
            response = accounts_api.deposit(credential, asset, amount)
        except Exception as exc:  # pragma: no cover - network safety
            log.warning("deposit %s %s failed: %s", asset, amount, exc)
            return
        if response.status_code != 200:
            log.warning(
                "deposit %s %s -> HTTP %s %s",
                asset,
                amount,
                response.status_code,
                response.text[:120],
            )

    def _seed_quotes(self, persona: "Persona", trade: KeyCredential) -> None:
        if self.settings.seed_quotes <= 0:
            return
        market_data: MarketDataAPI = persona.api.market_data
        for symbol in self.settings.symbols:
            try:
                mid = persona.price_cache.refresh(market_data, persona.credential("read"), symbol)
            except Exception:
                mid = persona.price_cache.mid(symbol)
            for level in range(self.settings.seed_quotes):
                spread = mid * (0.002 + 0.002 * level + random.uniform(0.0, 0.001))
                quantity = random.randint(5, 50)
                persona.place_limit(symbol, "BUY", quantity, mid - spread / 2, credential=trade)
                persona.place_limit(symbol, "SELL", quantity, mid + spread / 2, credential=trade)
