"""Weighted strategy registry.

Weights intentionally favour irrational retail flow so the priceboard moves,
while still keeping enough market making and mean reversion to create fills.
"""
from __future__ import annotations

import random
from typing import Callable

from . import fomo_panic, gamble, market_making, mean_reversion, momentum, order_churn, spoof

StrategyFn = Callable[[object, str], None]

STRATEGIES: tuple[tuple[str, int, StrategyFn], ...] = (
    ("gamble", 26, gamble.run),
    ("market_make", 16, market_making.run),
    ("momentum", 14, momentum.run),
    ("mean_revert", 12, mean_reversion.run),
    ("fomo", 10, fomo_panic.fomo),
    ("panic", 10, fomo_panic.panic),
    ("spoof", 7, spoof.run),
    ("order_churn", 5, order_churn.run),
)

_NAMES = [name for name, _, _ in STRATEGIES]
_WEIGHTS = [weight for _, weight, _ in STRATEGIES]


def pick() -> StrategyFn:
    return random.choices(STRATEGIES, weights=_WEIGHTS, k=1)[0][2]


def names() -> list[str]:
    return list(_NAMES)
