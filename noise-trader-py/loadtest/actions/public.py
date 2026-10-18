"""Public endpoints action helpers used by Locust tasks."""
from __future__ import annotations

from noise_trader.sim.persona import Persona


def run(persona: Persona) -> None:
    persona.api.public.health()
    persona.api.public.metrics()
    persona.api.public.swagger_doc()
