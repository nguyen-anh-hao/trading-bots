"""Local mid-price cache and rolling history used by the strategies."""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Deque

from ..api.market_data import MarketDataAPI
from ..key_ring import KeyCredential
from ..settings import Settings


class PriceCache:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.last_prices: dict[str, float] = dict(settings.base_prices)
        self.history: defaultdict[str, Deque[float]] = defaultdict(lambda: deque(maxlen=120))
        for symbol, price in self.last_prices.items():
            self.history[symbol].append(price)

    def mid(self, symbol: str) -> float:
        return self.last_prices.get(
            symbol, float(self.settings.base_prices.get(symbol, 100.0))
        )

    def record(self, symbol: str, price: float) -> None:
        if price > 0:
            self.last_prices[symbol] = price
            self.history[symbol].append(price)

    def refresh(
        self,
        market_data: MarketDataAPI,
        credential: KeyCredential,
        symbol: str,
    ) -> float:
        """Refresh from /ticker, falling back to the last known mid."""
        try:
            response = market_data.ticker(credential, symbol)
        except Exception:  # transport failures must not stop a persona
            return self.mid(symbol)
        if response.status_code != 200:
            return self.mid(symbol)
        try:
            ticker = (response.json() or {}).get("ticker", {})
        except ValueError:
            return self.mid(symbol)
        last = float(ticker.get("last_price") or 0)
        bid = float(ticker.get("best_bid") or 0)
        ask = float(ticker.get("best_ask") or 0)
        if last > 0:
            price = last
        elif bid > 0 and ask > 0:
            price = (bid + ask) / 2.0
        else:
            price = self.mid(symbol)
        self.record(symbol, price)
        return price

    def sma(self, symbol: str, window: int = 6) -> float:
        values = list(self.history[symbol])
        if not values:
            return self.mid(symbol)
        sample = values[-window:]
        return sum(sample) / len(sample)

    def recent(self, symbol: str, count: int = 3) -> list[float]:
        values = list(self.history[symbol])
        return values[-count:] if len(values) >= count else []
