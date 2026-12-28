"""Domain exceptions shared by the fetcher and the sender.

The exception text is meant for the logs and can quote response data. The public reason uses
fixed wording only, so it is safe to show in an e-mail.
"""


class BriefingError(Exception):
    """Base class for every error raised by the briefing system."""

    @property
    def public_reason(self) -> str:
        return "something unexpected went wrong"


class MissingSettingError(BriefingError):
    """A required environment variable is not set."""

    def __init__(self, variable_name: str) -> None:
        super().__init__(f"Required environment variable '{variable_name}' is not set")
        self.variable_name = variable_name

    @property
    def public_reason(self) -> str:
        return f"the setting {self.variable_name} is missing"


class InvalidSettingError(BriefingError):
    """An environment variable is set, but to a value that is not allowed."""

    def __init__(self, variable_name: str, allowed_values: str) -> None:
        super().__init__(f"Environment variable '{variable_name}' must be {allowed_values}")
        self.variable_name = variable_name

    @property
    def public_reason(self) -> str:
        return f"the setting {self.variable_name} has a wrong value"


class ExternalServiceError(BriefingError):
    """An external API could not deliver a usable response.

    The reason is shown in the e-mail; text written by the service belongs in log_details.
    """

    def __init__(
        self, operation: str, reason: str, attempts: int = 1, log_details: str = ""
    ) -> None:
        logged_reason = f"{reason}: {log_details}" if log_details else reason
        super().__init__(f"{operation} failed after {attempts} attempt(s): {logged_reason}")
        self.operation = operation
        self.reason = reason
        self.attempts = attempts

    @property
    def public_reason(self) -> str:
        attempt_noun = "attempt" if self.attempts == 1 else "attempts"
        return f"{self.reason} after {self.attempts} {attempt_noun}"


class ServiceUnreachableError(ExternalServiceError):
    """An external API gave no answer at all, for example after a timeout or connection error."""


class PayloadValidationError(BriefingError):
    """An external API responded, but not in the expected shape."""

    def __init__(self, operation: str, reason: str) -> None:
        super().__init__(f"{operation} returned an unexpected payload: {reason}")
        self.operation = operation

    @property
    def public_reason(self) -> str:
        return "the service sent an unexpected answer"


def describe_for_reader(error: Exception) -> str:
    """What the e-mail may say about an error: never its text, because that can hold secrets."""
    return error.public_reason if isinstance(error, BriefingError) else type(error).__name__
