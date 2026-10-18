"""Pure strategy/price-cache tests (no network)."""
from noise_trader.market.price_cache import PriceCache
from noise_trader.settings import Settings
from noise_trader.sim.strategies import registry


def test_registry_exposes_weighted_strategies():
    assert len(registry.STRATEGIES) >= 8
    assert set(registry.names()) >= {
        "gamble",
        "market_make",
        "momentum",
        "mean_revert",
        "fomo",
        "panic",
        "spoof",
        "order_churn",
    }
    for _, weight, fn in registry.STRATEGIES:
        assert weight > 0
        assert callable(fn)
    for _ in range(20):
        assert callable(registry.pick())


def test_price_cache_records_and_averages():
    settings = Settings(symbols=("AAPL",), base_prices={"AAPL": 100.0})
    cache = PriceCache(settings)
    assert cache.mid("AAPL") == 100.0
    cache.record("AAPL", 102.0)
    cache.record("AAPL", 104.0)
    assert cache.mid("AAPL") == 104.0
    assert cache.sma("AAPL", 2) == 103.0
    assert cache.recent("AAPL", 2) == [102.0, 104.0]
