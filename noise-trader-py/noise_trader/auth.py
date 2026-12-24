"""API-key HMAC signing matching the api-gateway auth middleware: the exact request-body bytes
for POST/PUT, ``r.URL.RequestURI()`` for GET/DELETE. Re-serialising yields a 401 bad_signature."""
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

def encode_json(payload: Any) -> bytes:
    return json.dumps(
        payload,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")

def sign_payload(secret: str, payload: bytes | str) -> str:
    if isinstance(payload, str):
        payload = payload.encode("utf-8")
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
