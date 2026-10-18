"""REST Locust user covering every api-gateway business group."""
from __future__ import annotations

from locust import between, task

from loadtest.actions import (
    auth_negative,
    incentives,
    market_data,
    orders,
    portfolio,
    public,
    treasury,
)
from loadtest.base import GatewayUserBase


class TradingUser(GatewayUserBase):
    """Full REST surface: orders, treasury, market data, portfolio, incentives."""

    abstract = False
    weight = 3
    wait_time = between(0.02, 0.2)

    @task(20)
    def market_data_reads(self) -> None:
        market_data.run(self.persona)

    @task(10)
    def place_limit(self) -> None:
        orders.place_limit(self.persona)

    @task(7)
    def place_market(self) -> None:
        orders.place_market(self.persona)

    @task(4)
    def modify_order(self) -> None:
        orders.modify(self.persona)

    @task(4)
    def cancel_order(self) -> None:
        orders.cancel(self.persona)

    @task(2)
    def bulk_cancel(self) -> None:
        orders.bulk_cancel(self.persona)

    @task(4)
    def order_reads(self) -> None:
        orders.read_orders(self.persona)

    @task(3)
    def treasury_ops(self) -> None:
        treasury.run(self.persona)

    @task(3)
    def portfolio_reads(self) -> None:
        portfolio.run(self.persona)

    @task(2)
    def incentive_reads(self) -> None:
        incentives.run(self.persona)

    @task(2)
    def idempotent_replay(self) -> None:
        orders.idempotent_replay(self.persona)

    @task(2)
    def lifecycle_coverage(self) -> None:
        orders.lifecycle(self.persona)

    @task(1)
    def auth_negative(self) -> None:
        auth_negative.run(self.persona)

    @task(1)
    def public_endpoints(self) -> None:
        public.run(self.persona)
