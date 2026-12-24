"""Set up logging so that it never shows a secret."""

import logging
from collections.abc import Iterable

from src.shared.redacting_formatter import RedactingFormatter

LOG_FORMAT = "%(levelname)s %(name)s: %(message)s"

# httpx logs full request URLs at INFO level, and those carry the API key and calendar links.
# The Azure packages log every request and its headers, which only hides our own messages.
NOISY_LOGGERS = ("httpx", "azure")


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
    for name in NOISY_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)


def hide_secrets_in_logs(secrets: Iterable[str]) -> None:
    """Redact these secrets from now on, next to the ones that were hidden before."""
    new_secrets = list(secrets)
    for handler in logging.getLogger().handlers:
        if isinstance(handler.formatter, RedactingFormatter):
            handler.formatter.add_secrets(new_secrets)
        else:
            handler.setFormatter(RedactingFormatter(LOG_FORMAT, new_secrets))
