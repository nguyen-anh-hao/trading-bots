"""HMAC signing must exactly match the gateway's auth middleware."""
from noise_trader.auth import encode_json, sign_payload


def test_known_hmac_sha256_vector():
    # Standard test vector: HMAC-SHA256("key", "The quick brown fox ...").
    payload = "The quick brown fox jumps over the lazy dog"
    expected = "f7bc83f430538424b13298e6aa6fb143ef4d59a14946175997479dbc2d1a3cd8"
    assert sign_payload("key", payload) == expected


def test_sign_payload_accepts_bytes():
    assert sign_payload("secret", b'{"a":1}') == sign_payload("secret", '{"a":1}')


def test_encode_json_is_compact_and_stable():
    assert encode_json({"a": 1, "b": "x"}) == b'{"a":1,"b":"x"}'
