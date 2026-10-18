"""API-gateway endpoint wrappers grouped by business area."""
from __future__ import annotations

from dataclasses import dataclass

from ..http_client import HttpTransport
from .accounts import AccountsAPI
from .incentives import IncentivesAPI
from .market_data import MarketDataAPI
from .orders import OrdersAPI
from .portfolio import PortfolioAPI
from .public import PublicAPI


@dataclass
class ApiBundle:
    accounts: AccountsAPI
    orders: OrdersAPI
    market_data: MarketDataAPI
    portfolio: PortfolioAPI
    incentives: IncentivesAPI
    public: PublicAPI

    @classmethod
    def from_transport(cls, transport: HttpTransport) -> "ApiBundle":
        return cls(
            accounts=AccountsAPI(transport),
            orders=OrdersAPI(transport),
            market_data=MarketDataAPI(transport),
            portfolio=PortfolioAPI(transport),
            incentives=IncentivesAPI(transport),
            public=PublicAPI(transport),
        )
