import logging
import sys
from dataclasses import fields

import pytest

from src.shared.redacting_formatter import REDACTED, RedactingFormatter
from src.shared.settings import Settings

API_KEY = "dummy key/1"
CALENDAR_LINK = "webcal://calendar.example/dummy-token/feed.ics?user=dummy"


def format_message(message: str, exc_info=None) -> str:
    record = logging.LogRecord("test", logging.ERROR, __file__, 1, message, None, exc_info)
    return RedactingFormatter("%(levelname)s %(message)s", [API_KEY, CALENDAR_LINK]).format(record)


@pytest.mark.parametrize(
    "written_secret",
    [
        API_KEY,
        "dummy%20key/1",
        "dummy+key%2F1",
        CALENDAR_LINK,
        "https://calendar.example/dummy-token/feed.ics?user=dummy",
        "/dummy-token/feed.ics?user=dummy",
    ],
)
def test_secret_is_replaced_in_every_written_form(written_secret):
    text = format_message(f"request to {written_secret} failed")

    assert "dummy" not in text
    assert REDACTED in text
    assert text.endswith("failed")


def test_secret_is_replaced_in_a_traceback():
    try:
        raise ValueError(f"cannot open {CALENDAR_LINK}")
    except ValueError:
        text = format_message("briefing failed", sys.exc_info())

    assert "dummy-token" not in text
    assert "ValueError: cannot open" in text


def test_message_without_secrets_is_unchanged():
    assert format_message("HTTP 503 / retrying") == "ERROR HTTP 503 / retrying"


def test_settings_list_every_secret():
    values = {field.name: f"dummy-{field.name}" for field in fields(Settings)}

    assert set(Settings(**values).list_secrets()) == set(values.values())
