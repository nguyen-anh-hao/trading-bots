"""Noise-trader package.

The package is intentionally split by responsibility:

* ``settings`` / ``auth`` / ``http_client`` - transport and configuration.
* ``api`` - one wrapper per API-gateway business group.
* ``market`` - price cache and the public WebSocket stream.
* ``sim`` - personas, strategies, seeding and full-API coverage sweeps.
* ``runner`` / ``cli`` - process orchestration and command line entrypoint.
"""

__version__ = "2.0.0"
