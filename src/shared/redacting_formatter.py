"""Keep secrets out of the logs, also when a library quotes them in an error or traceback."""

import logging
from collections.abc import Iterable
from urllib.parse import quote, quote_plus, urlsplit

REDACTED = "[redacted]"
URL_SCHEME_SEPARATOR = "://"


class RedactingFormatter(logging.Formatter):
    """Format log records, tracebacks included, with every known secret replaced."""

    def __init__(self, log_format: str, secrets: Iterable[str]) -> None:
        super().__init__(log_format)
        self._secret_forms: list[str] = []
        self.add_secrets(secrets)

    def add_secrets(self, secrets: Iterable[str]) -> None:
        new_forms = {form for secret in secrets for form in _list_written_forms(secret)}
        # The longest form goes first, so a full link is replaced before a part of it.
        self._secret_forms = sorted(new_forms.union(self._secret_forms), key=len, reverse=True)

    def format(self, record: logging.LogRecord) -> str:
        text = super().format(record)
        for form in self._secret_forms:
            text = text.replace(form, REDACTED)
        return text


def _list_written_forms(secret: str) -> set[str]:
    """The secret as it is, URL-encoded, and for a link also without its scheme or host."""
    parts = [secret]
    if URL_SCHEME_SEPARATOR in secret:
        link = urlsplit(secret)
        path = link.path + (f"?{link.query}" if link.query else "")
        parts += [secret.split(URL_SCHEME_SEPARATOR, 1)[1], path]
    encoded = {encode(part) for part in parts for encode in (str, quote, quote_plus)}
    return {form for form in encoded if form.strip("/")}
