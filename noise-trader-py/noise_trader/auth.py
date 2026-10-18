"""API-key HMAC signing compatible with the api-gateway auth middleware.

The gateway signs:

* POST/PUT - the exact request-body bytes.
* GET/DELETE - ``r.URL.RequestURI()`` (path plus raw query string).

Keeping the exact bytes is essential: a JSON serializer with different
separators would produce a different signature and a 401 ``bad_signature``.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any


def encode_json(payload: Any) -> bytes:
    """Serialize a JSON body deterministically for signing and sending."""
    return json.dumps(
        payload,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sign_payload(secret: str, payload: bytes | str) -> str:
    """Return the lowercase hex HMAC-SHA256 used by ``X-Signature``."""
    if isinstance(payload, str):
        payload = payload.encode("utf-8")
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
