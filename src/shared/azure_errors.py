"""Turn the errors of every Azure package into our own."""

from collections.abc import Generator
from contextlib import contextmanager

from azure.core.exceptions import AzureError

from src.shared.errors import ExternalServiceError


@contextmanager
def translate_azure_errors(operation: str) -> Generator[None, None, None]:
    """Name only the type of the Azure error, because its text can hold details of the account."""
    try:
        yield
    except AzureError as error:
        raise ExternalServiceError(operation, type(error).__name__) from error
