"""Thin HTTP transport for the api-gateway.

The transport knows nothing about business endpoints. It builds exact request
URIs, serializes JSON once, optionally signs it, applies API-key headers and
records metrics. Using one ``requests.Session`` per persona keeps TCP/HTTP
connection reuse high.
"""
from __future__ import annotations

import time
from typing import Any, Callable, Mapping
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter

from .auth import encode_json, sign_payload
from .errors import GatewayError
from .key_ring import KeyCredential
from .stats import Stats

RequestHook = Callable[[str, str, float, int, Exception | None, int], None]


class HttpTransport:
    def __init__(
        self,
        base_url: str,
        *,
        timeout: float = 5.0,
        sign_requests: bool = True,
        stats: Stats | None = None,
        session: requests.Session | None = None,
        on_request: RequestHook | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.sign_requests = sign_requests
        self.stats = stats or Stats()
        self.session = session or self._new_session()
        self.on_request = on_request

    @staticmethod
    def _new_session() -> requests.Session:
        session = requests.Session()
        session.trust_env = False
        adapter = HTTPAdapter(pool_connections=32, pool_maxsize=128, max_retries=0)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def request(
        self,
        method: str,
        path: str,
        *,
        credential: KeyCredential | None = None,
        api_key: str | None = None,
        secret: str | None = None,
        body: Any = None,
        params: Mapping[str, Any] | None = None,
        signed: bool | None = None,
        endpoint: str | None = None,
        timeout: float | None = None,
    ) -> requests.Response:
        """Execute one request and return the raw response.

        ``signed`` defaults to the transport setting. Pass ``secret`` explicitly
        to exercise the bad-signature path. Network failures become
        :class:`GatewayError` so callers do not have to handle ``requests``
        exceptions in every strategy.
        """
        if credential is not None:
            api_key = credential.api_key
            secret = credential.secret

        method = method.upper()
        query = urlencode(params or {}, doseq=True)
        request_uri = path + (("?" + query) if query else "")
        url = self.base_url + request_uri

        body_bytes: bytes | None = None
        headers = {"Accept": "application/json"}
        if body is not None:
            body_bytes = encode_json(body)
            headers["Content-Type"] = "application/json"
        if api_key:
            headers["X-API-Key"] = api_key

        should_sign = self.sign_requests if signed is None else signed
        if should_sign and api_key and secret:
            payload = body_bytes if method in {"POST", "PUT"} and body_bytes is not None else request_uri
            headers["X-Signature"] = sign_payload(secret, payload)

        label = endpoint or f"{method} {path}"
        started = time.perf_counter()
        try:
            response = self.session.request(
                method,
                url,
                data=body_bytes,
                headers=headers,
                timeout=timeout or self.timeout,
            )
        except requests.RequestException as exc:
            elapsed = (time.perf_counter() - started) * 1000.0
            self.stats.record_http(label, method, 0, elapsed, error=str(exc))
            self._notify(method, label, elapsed, 0, exc, 0)
            raise GatewayError(
                f"{method} {request_uri}: {exc}. Is api-gateway running at "
                f"{self.base_url}? If this runs in WSL against Docker Desktop "
                "on Windows, use the Windows host IP instead of localhost."
            ) from exc

        elapsed = (time.perf_counter() - started) * 1000.0
        self.stats.record_http(label, method, response.status_code, elapsed)
        try:
            size = len(response.content)
        except Exception:
            size = 0
        self._notify(method, label, elapsed, response.status_code, None, size)
        return response

    def _notify(
        self,
        method: str,
        endpoint: str,
        elapsed_ms: float,
        status: int,
        error: Exception | None,
        size: int,
    ) -> None:
        if self.on_request is None:
            return
        try:
            self.on_request(method, endpoint, elapsed_ms, status, error, size)
        except Exception:
            # Metrics hooks must never break trading traffic.
            pass

    def close(self) -> None:
        self.session.close()
