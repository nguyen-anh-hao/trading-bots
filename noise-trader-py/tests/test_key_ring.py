"""Permission-aware key selection."""
from noise_trader.key_ring import KeyCredential, KeyRing


def make_ring() -> KeyRing:
    return KeyRing(
        [
            KeyCredential("primary", "k0", "s0", ("read_only", "trade", "withdraw")),
            KeyCredential("trader", "k1", "s1", ("read_only", "trade")),
            KeyCredential("treasury", "k2", "s2", ("read_only", "withdraw")),
            KeyCredential("reader", "k3", "s3", ("read_only",)),
        ]
    )


def test_trade_pick_requires_trade_permission():
    ring = make_ring()
    for _ in range(50):
        assert ring.pick("trade").has("trade")


def test_withdraw_pick_requires_withdraw_permission():
    ring = make_ring()
    for _ in range(50):
        assert ring.pick("withdraw").has("withdraw")


def test_full_pick_requires_both_permissions():
    ring = make_ring()
    for _ in range(50):
        key = ring.pick("full")
        assert key.has("trade") and key.has("withdraw")


def test_without_returns_key_missing_permission():
    ring = make_ring()
    for _ in range(50):
        assert not ring.without("trade").has("trade")
        assert not ring.without("withdraw").has("withdraw")
