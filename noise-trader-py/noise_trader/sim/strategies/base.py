from __future__ import annotations

from typing import Protocol, TYPE_CHECKING

if TYPE_CHECKING:
    from ..persona import Persona

class Strategy(Protocol):
    name: str
    weight: int

    def __call__(self, persona: "Persona", symbol: str) -> None:
        ...
