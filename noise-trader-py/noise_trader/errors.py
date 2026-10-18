"""Domain-level exceptions used by the noise trader."""


class NoiseTraderError(Exception):
    """Base error for the bot."""


class GatewayError(NoiseTraderError):
    """Raised when the gateway cannot be reached or returns a transport error."""


class ProvisionError(NoiseTraderError):
    """Raised when an account or API key cannot be provisioned."""


class StreamError(NoiseTraderError):
    """Raised when the WebSocket stream cannot be established."""
