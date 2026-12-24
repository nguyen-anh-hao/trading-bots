from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Iterable

@dataclass(frozen=True)
class KeyCredential:
    label: str
    api_key: str
    secret: str
    permissions: tuple[str, ...] = ()

    def has(self, permission: str) -> bool:
        return permission in self.permissions

@dataclass
class Account:
    account_id: int
    name: str
    primary: KeyCredential
    keys: dict[str, KeyCredential] = field(default_factory=dict)

class KeyRing:

    def __init__(self, keys: Iterable[KeyCredential] | None = None) -> None:
        self._keys: list[KeyCredential] = list(keys or [])

    def add(self, credential: KeyCredential) -> None:
        self._keys.append(credential)

    def all(self) -> list[KeyCredential]:
        return list(self._keys)

    def get(self, label: str) -> KeyCredential | None:
        for key in self._keys:
            if key.label == label:
                return key
        return None

    def matching(self, permission: str) -> list[KeyCredential]:
        return [key for key in self._keys if key.has(permission)]

    def without(self, permission: str) -> KeyCredential | None:
        candidates = [key for key in self._keys if not key.has(permission)]
        return random.choice(candidates) if candidates else None

    def pick(self, required: str = "read") -> KeyCredential:
        """Pick a key satisfying ``required``: ``read`` takes any authenticated key, ``trade``/
        ``withdraw`` filter by permission; an empty filter falls back to the full key set."""
        if not self._keys:
            raise RuntimeError("empty key ring")
        if required in {"", "read", "read_only"}:
            return random.choice(self._keys)
        if required == "full":
            candidates = [
                key
                for key in self._keys
                if key.has("trade") and key.has("withdraw")
            ]
        else:
            candidates = self.matching(required)
        return random.choice(candidates or self._keys)
