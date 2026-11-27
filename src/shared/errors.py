"""Domain exceptions shared by the fetcher and the sender."""


class BriefingError(Exception):
    """Base class for every error raised by the briefing system."""


class MissingSettingError(BriefingError):
    """A required environment variable is not set."""

    def __init__(self, variable_name: str) -> None:
        super().__init__(f"Required environment variable '{variable_name}' is not set")
        self.variable_name = variable_name


class ExternalServiceError(BriefingError):
    """An external API could not deliver a usable response."""

    def __init__(self, operation: str, reason: str, attempts: int = 1) -> None:
        super().__init__(f"{operation} failed after {attempts} attempt(s): {reason}")
        self.operation = operation
        self.attempts = attempts


class PayloadValidationError(BriefingError):
    """An external API responded, but not in the expected shape."""

    def __init__(self, operation: str, reason: str) -> None:
        super().__init__(f"{operation} returned an unexpected payload: {reason}")
        self.operation = operation
