"""Create fresh accounts with a ring of permission-scoped API keys."""
from __future__ import annotations

import logging
import uuid
from typing import Any

from .api.accounts import AccountsAPI
from .errors import ProvisionError
from .key_ring import Account, KeyCredential, KeyRing
from .settings import Settings

log = logging.getLogger(__name__)

# Every account receives several genuinely different keys. This lets the bot
# exercise the gateway permission matrix instead of reusing one all-powerful
# demo credential.
KEY_VARIANTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("full", ("read_only", "trade", "withdraw")),
    ("trader", ("read_only", "trade")),
    ("treasury", ("read_only", "withdraw")),
    ("reader", ("read_only",)),
)


def _json(response: Any) -> dict:
    try:
        body = response.json()
        return body if isinstance(body, dict) else {}
    except ValueError:
        return {}


class AccountFactory:
    def __init__(self, settings: Settings, accounts: AccountsAPI) -> None:
        self.settings = settings
        self.accounts = accounts
        self._created = 0

    def create(self, prefix: str = "noise") -> tuple[Account, KeyRing]:
        self._created += 1
        suffix = uuid.uuid4().hex[:12]
        name = f"{prefix}-{self._created}-{suffix}"
        email = f"{name}@example.test"

        response = self.accounts.create_account(name, email)
        if response.status_code != 200:
            raise ProvisionError(
                f"create account failed: HTTP {response.status_code} {response.text[:200]}"
            )
        data = _json(response)
        try:
            account_id = int(data["account_id"])
            api_key = str(data["api_key"])
            secret = str(data.get("secret_key") or data.get("secret") or "")
        except (KeyError, TypeError, ValueError) as exc:
            raise ProvisionError(f"create account response missing fields: {data}") from exc
        if not secret:
            raise ProvisionError("create account response did not include secret_key")

        primary = KeyCredential(
            label="primary",
            api_key=api_key,
            secret=secret,
            permissions=tuple(data.get("permissions") or ("read_only", "trade", "withdraw")),
        )
        account = Account(account_id=account_id, name=name, primary=primary)
        ring = KeyRing([primary])
        account.keys["primary"] = primary

        for label, permissions in KEY_VARIANTS:
            key_response = self.accounts.create_api_key(primary, list(permissions))
            if key_response.status_code != 200:
                log.warning(
                    "account %s: could not create %s key: HTTP %s %s",
                    account_id,
                    label,
                    key_response.status_code,
                    key_response.text[:120],
                )
                continue
            key_data = _json(key_response)
            key_secret = str(key_data.get("secret_key") or key_data.get("secret") or "")
            key_value = str(key_data.get("api_key") or "")
            if not key_value or not key_secret:
                log.warning("account %s: %s key response missing fields", account_id, label)
                continue
            credential = KeyCredential(
                label=label,
                api_key=key_value,
                secret=key_secret,
                permissions=tuple(permissions),
            )
            ring.add(credential)
            account.keys[label] = credential

        log.info(
            "provisioned account=%s name=%s keys=%d",
            account.account_id,
            account.name,
            len(ring.all()),
        )
        return account, ring
