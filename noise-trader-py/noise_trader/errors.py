class NoiseTraderError(Exception):
    pass

class GatewayError(NoiseTraderError):
    pass

class ProvisionError(NoiseTraderError):
    pass

class StreamError(NoiseTraderError):
    pass
