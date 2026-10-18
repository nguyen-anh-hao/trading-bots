"""Order Execution & Lifecycle endpoints (proxied to order-service)."""
from __future__ import annotations

from typing import Any

import requests

from ..http_client import HttpTransport
from ..key_ring import KeyCredential


class OrdersAPI:
    def __init__(self, transport: HttpTransport) -> None:
        self.t = transport

    def place(
        self,
        credential: KeyCredential,
        *,
        symbol: str,
        side: str,
        order_type: str = "LIMIT",
        quantity: str | int | float,
        price: str | float | None = None,
        time_in_force: str = "GTC",
        client_order_id: str | None = None,
    ) -> requests.Response:
        body: dict[str, Any] = {
            "symbol": symbol.upper(),
            "side": side.upper(),
            "type": order_type.upper(),
            "quantity": str(quantity),
            "time_in_force": time_in_force.upper(),
        }
        if price is not None:
            body["price"] = f"{float(price):.2f}"
        if client_order_id:
            body["client_order_id"] = client_order_id
        return self.t.request(
            "POST",
            "/orders",
            credential=credential,
            body=body,
            endpoint="POST /orders",
        )

    def cancel(self, credential: KeyCredential, order_id: int, symbol: str) -> requests.Response:
        return self.t.request(
            "DELETE",
            "/orders",
            credential=credential,
            params={"id": order_id, "symbol": symbol},
            endpoint="DELETE /orders",
        )

    def bulk_cancel(
        self,
        credential: KeyCredential,
        *,
        symbol: str | None = None,
        side: str | None = None,
    ) -> requests.Response:
        body: dict[str, Any] = {}
        if symbol:
            body["symbol"] = symbol.upper()
        if side:
            body["side"] = side.upper()
        return self.t.request(
            "POST",
            "/orders/bulk-cancel",
            credential=credential,
            body=body,
            endpoint="POST /orders/bulk-cancel",
        )

    def modify(
        self,
        credential: KeyCredential,
        *,
        order_id: int,
        new_price: str | float | None = None,
        new_quantity: str | int | float | None = None,
    ) -> requests.Response:
        body: dict[str, Any] = {"order_id": int(order_id)}
        if new_price is not None:
            body["new_price"] = f"{float(new_price):.2f}"
        if new_quantity is not None:
            body["new_quantity"] = str(new_quantity)
        return self.t.request(
            "POST",
            "/orders/modify",
            credential=credential,
            body=body,
            endpoint="POST /orders/modify",
        )

    def open_orders(
        self, credential: KeyCredential, symbol: str | None = None
    ) -> requests.Response:
        params = {"symbol": symbol.upper()} if symbol else None
        return self.t.request(
            "GET",
            "/orders/open",
            credential=credential,
            params=params,
            endpoint="GET /orders/open",
        )

    def history(
        self,
        credential: KeyCredential,
        *,
        symbol: str | None = None,
        status: str | None = None,
    ) -> requests.Response:
        params: dict[str, str] = {}
        if symbol:
            params["symbol"] = symbol.upper()
        if status:
            params["status"] = status.upper()
        return self.t.request(
            "GET",
            "/orders/history",
            credential=credential,
            params=params or None,
            endpoint="GET /orders/history",
        )

    def trades(
        self,
        credential: KeyCredential,
        *,
        symbol: str | None = None,
        order_id: int | None = None,
    ) -> requests.Response:
        params: dict[str, Any] = {}
        if symbol:
            params["symbol"] = symbol.upper()
        if order_id:
            params["order_id"] = int(order_id)
        return self.t.request(
            "GET",
            "/trades",
            credential=credential,
            params=params or None,
            endpoint="GET /trades",
        )
