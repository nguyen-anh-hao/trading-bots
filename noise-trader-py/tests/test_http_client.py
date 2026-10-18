"""Transport URL/signature tests using an in-memory fake session."""
from __future__ import annotations

from noise_trader.auth import encode_json, sign_payload
from noise_trader.http_client import HttpTransport
from noise_trader.key_ring import KeyCredential
from noise_trader.stats import Stats


class FakeResponse:
    status_code = 200
    content = b"{}"
    text = "{}"

    def json(self):
        return {}


class FakeSession:
    def __init__(self) -> None:
        self.last = None
        self.closed = False

    def request(self, method, url, data=None, headers=None, timeout=None):
        self.last = {
            "method": method,
            "url": url,
            "data": data,
            "headers": dict(headers or {}),
            "timeout": timeout,
        }
        return FakeResponse()

    def close(self):
        self.closed = True


def make_transport() -> tuple[HttpTransport, FakeSession]:
    session = FakeSession()
    return HttpTransport(
        "http://gateway.test",
        sign_requests=True,
        session=session,
        stats=Stats(),
        timeout=3.0,
    ), session


def test_get_signs_exact_request_uri():
    transport, session = make_transport()
    credential = KeyCredential("reader", "key-1", "secret-1", ("read_only",))
    response = transport.request(
        "GET",
        "/ticker",
        credential=credential,
        params={"symbol": "AAPL"},
    )

    assert response.status_code == 200
    assert session.last["url"] == "http://gateway.test/ticker?symbol=AAPL"
    assert session.last["headers"]["X-API-Key"] == "key-1"
    assert session.last["headers"]["X-Signature"] == sign_payload(
        "secret-1", "/ticker?symbol=AAPL"
    )


def test_post_signs_compact_body_bytes():
    transport, session = make_transport()
    credential = KeyCredential("trader", "key-2", "secret-2", ("trade",))
    body = {"side": "BUY", "quantity": "5", "symbol": "MSFT"}
    transport.request("POST", "/orders", credential=credential, body=body)

    expected_body = encode_json(body)
    assert session.last["data"] == expected_body
    assert session.last["headers"]["Content-Type"] == "application/json"
    assert session.last["headers"]["X-Signature"] == sign_payload("secret-2", expected_body)


def test_unsigned_public_request_has_no_signature():
    transport, session = make_transport()
    transport.request("GET", "/health", signed=False)
    assert "X-Signature" not in session.last["headers"]
    assert "X-API-Key" not in session.last["headers"]


def test_explicit_wrong_secret_is_signed_with_wrong_secret():
    transport, session = make_transport()
    transport.request(
        "GET",
        "/balances",
        api_key="key-3",
        secret="wrong",
        signed=True,
    )
    assert session.last["headers"]["X-Signature"] == sign_payload("wrong", "/balances")
