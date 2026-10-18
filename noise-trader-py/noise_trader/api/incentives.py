"""Incentives & Fees endpoints."""
from __future__ import annotations

import requests

from ..http_client import HttpTransport
from ..key_ring import KeyCredential


class IncentivesAPI:
    def __init__(self, transport: HttpTransport) -> None:
        self.t = transport

    def fee_tiers(self, credential: KeyCredential) -> requests.Response:
        return self.t.request(
            "GET",
            "/fee-tiers",
            credential=credential,
            endpoint="GET /fee-tiers",
        )

    def leaderboard(self, credential: KeyCredential) -> requests.Response:
        return self.t.request(
            "GET",
            "/leaderboard",
            credential=credential,
            endpoint="GET /leaderboard",
        )

    def redeem_voucher(
        self, credential: KeyCredential, voucher_code: str
    ) -> requests.Response:
        return self.t.request(
            "POST",
            "/redeem-voucher",
            credential=credential,
            body={"voucher_code": voucher_code},
            endpoint="POST /redeem-voucher",
        )
