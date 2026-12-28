import logging

import pytest

from src import send_briefing as command
from src.shared.errors import ExternalServiceError
from src.shared.models.email import EmailContent
from src.shared.settings import (
    BRIEFING_RECIPIENTS_VARIABLE,
    GMAIL_ADDRESS_VARIABLE,
    GMAIL_APP_PASSWORD_VARIABLE,
    WEATHERAPI_KEY_VARIABLE,
)
from tests.conftest import TEST_DAY

SENDER = "dummy-sender@example.com"
RECIPIENTS = ["dummy-one@example.com", "dummy-two@example.com"]
EMAIL = EmailContent(subject="News", html="<p>News</p>", plain_text="News")


@pytest.fixture(autouse=True)
def dummy_settings(monkeypatch):
    monkeypatch.setenv(GMAIL_ADDRESS_VARIABLE, SENDER)
    monkeypatch.setenv(GMAIL_APP_PASSWORD_VARIABLE, "dummy-app-password")
    monkeypatch.setenv(BRIEFING_RECIPIENTS_VARIABLE, ",".join(RECIPIENTS))


@pytest.fixture(autouse=True)
def restore_log_formatters():
    handlers = list(logging.getLogger().handlers)
    formatters = [handler.formatter for handler in handlers]
    yield
    for handler, formatter in zip(handlers, formatters):
        handler.setFormatter(formatter)


@pytest.fixture
def sent_mails(monkeypatch) -> list[tuple[EmailContent, list[str]]]:
    """Replace the real channel, so no test reaches Gmail."""
    mails = []

    class FakeChannel:
        def __init__(self, _settings) -> None:
            pass

        def send(self, email, recipients):
            mails.append((email, recipients))

    monkeypatch.setattr(command, "EmailChannel", FakeChannel)
    return mails


def use_failing_channel(monkeypatch, error: Exception) -> None:
    class FailingChannel:
        def __init__(self, _settings) -> None:
            pass

        def send(self, _email, _recipients):
            raise error

    monkeypatch.setattr(command, "EmailChannel", FailingChannel)
    monkeypatch.setattr(command, "make_email", lambda _day: EMAIL)


def test_briefing_is_sent_to_every_recipient(monkeypatch, sent_mails):
    monkeypatch.setattr(command, "make_email", lambda _day: EMAIL)

    assert command.send_briefing(TEST_DAY)
    assert sent_mails == [(EMAIL, RECIPIENTS)]


def test_fallback_is_sent_when_the_briefing_cannot_be_made(monkeypatch, sent_mails):
    monkeypatch.delenv(WEATHERAPI_KEY_VARIABLE, raising=False)

    assert command.send_briefing(TEST_DAY)
    [(email, _)] = sent_mails
    assert "could not be made" in email.subject


@pytest.mark.parametrize(
    "variable",
    [GMAIL_ADDRESS_VARIABLE, GMAIL_APP_PASSWORD_VARIABLE, BRIEFING_RECIPIENTS_VARIABLE],
)
def test_missing_setting_stops_before_making_the_briefing(
    monkeypatch, sent_mails, caplog, variable
):
    monkeypatch.delenv(variable)
    monkeypatch.setattr(command, "make_email", lambda _day: pytest.fail("made a briefing"))

    assert not command.send_briefing(TEST_DAY)
    assert sent_mails == []
    assert variable in caplog.text


def test_failed_sending_is_logged(monkeypatch, caplog):
    use_failing_channel(monkeypatch, ExternalServiceError("Sending", "the login was rejected"))

    assert not command.send_briefing(TEST_DAY)
    assert "the login was rejected" in caplog.text


def test_unexpected_error_is_logged_without_private_settings(monkeypatch, caplog):
    use_failing_channel(monkeypatch, RuntimeError(f"{SENDER} dummy-app-password {RECIPIENTS[0]}"))

    assert not command.send_briefing(TEST_DAY)
    assert "RuntimeError: [redacted] [redacted] [redacted]" in caplog.text
    assert "dummy" not in caplog.text


def test_failure_gives_a_non_zero_exit_code(monkeypatch):
    monkeypatch.setattr("sys.argv", ["send_briefing"])
    monkeypatch.setattr(command, "load_dotenv", lambda: None)
    monkeypatch.setattr(command, "send_briefing", lambda _day: False)

    with pytest.raises(SystemExit) as raised:
        command.main()

    assert raised.value.code == 1
