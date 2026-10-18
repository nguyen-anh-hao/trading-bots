"""Treasury & Account endpoints."""
from __future__ import annotations

import requests

from ..http_client import HttpTransport
from ..key_ring import KeyCredential


class AccountsAPI:
    def __init__(self, transport: HttpTransport) -> None:
        self.t = transport

    def create_account(self, name: str, email: str) -> requests.Response:
        """Public registration. No API key is required or used."""
        return self.t.request(
            "POST",
            "/accounts",
            body={"name": name, "email": email},
            signed=False,
            endpoint="POST /accounts",
        )

    def create_api_key(
        self, credential: KeyCredential, permissions: list[str]
    ) -> requests.Response:
        # The gateway derives the account from X-API-Key; account_id in the body
        # is part of the OpenAPI schema but is intentionally ignored by the
        # handler.
        return self.t.request(
            "POST",
            "/accounts/api-keys",
            credential=credential,
            body={"permissions": permissions},
            endpoint="POST /accounts/api-keys",
        )

    def deposit(self, credential: KeyCredential, asset: str, amount: str) -> requests.Response:
        return self.t.request(
            "POST",
            "/deposit",
            credential=credential,
            body={"asset": asset, "amount": str(amount)},
            endpoint="POST /deposit",
        )

    def withdraw(self, credential: KeyCredential, asset: str, amount: str) -> requests.Response:
        return self.t.request(
            "POST",
            "/withdraw",
            credential=credential,
            body={"asset": asset, "amount": str(amount)},
            endpoint="POST /withdraw",
        )

    def balances(self, credential: KeyCredential) -> requests.Response:
        return self.t.request(
            "GET",
            "/balances",
            credential=credential,
            endpoint="GET /balances",
        )

    def ledger(self, credential: KeyCredential) -> requests.Response:
        return self.t.request(
            "GET",
            "/ledger",
            credential=credential,
            endpoint="GET /ledger",
        )
