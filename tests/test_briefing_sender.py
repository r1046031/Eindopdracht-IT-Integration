import logging
from contextlib import nullcontext

import pytest
from azure.core.exceptions import ServiceRequestError

from src.sender import briefing_sender
from src.shared.blob_storage import BlobStorage
from src.shared.errors import ExternalServiceError, MissingSettingError, PayloadValidationError
from src.shared.models.message import BriefingFailure, BriefingMessage, BriefingStep
from src.shared.payload_store import PayloadStore
from src.shared.settings import GMAIL_APP_PASSWORD_VARIABLE
from tests.conftest import TEST_DAY
from tests.fake_container import FakeContainer
from tests.test_html_email_formatter import make_briefing
from tests.test_message import BRIEFING_KEY, RUN_TIME
from tests.test_settings import AZURE_ENVIRONMENT, ENVIRONMENT

SENDER = "dummy-sender@example.com"
EMAIL_KEY = "emails/2026-11-30/054500.html"
MESSAGE = BriefingMessage(day=TEST_DAY, run_time=RUN_TIME, briefing_key=BRIEFING_KEY)
FAILURE_MESSAGE = BriefingMessage(
    day=TEST_DAY,
    run_time=RUN_TIME,
    failure=BriefingFailure(step=BriefingStep.GATHERING_DATA, reason="RuntimeError"),
)


class FakeChannel:
    def __init__(self, error: Exception | None = None) -> None:
        self.mails = []
        self._error = error

    def send(self, email, recipients) -> None:
        if self._error:
            raise self._error
        self.mails.append((email, recipients))


@pytest.fixture(autouse=True)
def dummy_settings(monkeypatch):
    for variable, value in (ENVIRONMENT | AZURE_ENVIRONMENT).items():
        monkeypatch.setenv(variable, value)


@pytest.fixture(autouse=True)
def restore_log_formatters():
    handlers = list(logging.getLogger().handlers)
    formatters = [handler.formatter for handler in handlers]
    yield
    for handler, formatter in zip(handlers, formatters):
        handler.setFormatter(formatter)


@pytest.fixture
def container() -> FakeContainer:
    return FakeContainer()


@pytest.fixture
def payloads(container) -> PayloadStore:
    """A store in which the fetcher already put the briefing."""
    store = PayloadStore(BlobStorage(container))
    assert store.save_briefing(make_briefing(), RUN_TIME) == BRIEFING_KEY
    return store


def test_stored_briefing_is_mailed_and_a_copy_is_kept(payloads, container):
    channel = FakeChannel()

    briefing_sender.send_once(MESSAGE, payloads, channel, [SENDER])

    [(email, recipients)] = channel.mails
    assert recipients == [SENDER]
    assert "<!-- Weather -->" in email.html
    stored_html = container.blobs[EMAIL_KEY].decode("utf-8")
    assert "<!-- Weather -->" in stored_html
    assert "data:image/webp;base64," in stored_html


def test_failure_message_gives_the_fallback_email(payloads, container):
    channel = FakeChannel()

    briefing_sender.send_once(FAILURE_MESSAGE, payloads, channel, [SENDER])

    [(email, _)] = channel.mails
    assert "Got this error: RuntimeError while gathering the data." in email.html
    assert EMAIL_KEY in container.blobs


def test_message_that_is_delivered_again_is_not_mailed_twice(payloads):
    channel = FakeChannel()

    briefing_sender.send_once(MESSAGE, payloads, channel, [SENDER])
    briefing_sender.send_once(MESSAGE, payloads, channel, [SENDER])

    assert len(channel.mails) == 1


def test_failed_mail_raises_and_can_be_tried_again(payloads, container):
    broken_channel = FakeChannel(ExternalServiceError("Sending the e-mail", "SMTP 421", 3))

    with pytest.raises(ExternalServiceError):
        briefing_sender.send_once(MESSAGE, payloads, broken_channel, [SENDER])

    assert EMAIL_KEY not in container.blobs
    channel = FakeChannel()
    briefing_sender.send_once(MESSAGE, payloads, channel, [SENDER])
    assert len(channel.mails) == 1


def test_missing_briefing_raises_without_sending():
    channel = FakeChannel()
    empty_store = PayloadStore(BlobStorage(FakeContainer()))

    with pytest.raises(PayloadValidationError):
        briefing_sender.send_once(MESSAGE, empty_store, channel, [SENDER])

    assert channel.mails == []


def test_sent_mail_without_a_stored_copy_does_not_raise(payloads, container, monkeypatch, caplog):
    def fail(*_arguments, **_options):
        raise ServiceRequestError("no connection")

    monkeypatch.setattr(container, "upload_blob", fail)
    channel = FakeChannel()

    briefing_sender.send_once(MESSAGE, payloads, channel, [SENDER])

    assert len(channel.mails) == 1
    assert "The mail was sent, but its copy was not stored" in caplog.text


def test_run_mails_the_briefing_to_the_gmail_account(monkeypatch, payloads, container):
    channel = FakeChannel()

    class FakeContainerClient:
        @staticmethod
        def from_connection_string(_connection_string, container_name):
            assert container_name == "payloads"
            return nullcontext(container)

    monkeypatch.setattr(briefing_sender, "ContainerClient", FakeContainerClient)
    monkeypatch.setattr(briefing_sender, "EmailChannel", lambda _settings: channel)

    briefing_sender.run_sender(MESSAGE.model_dump_json())

    [(_, recipients)] = channel.mails
    assert recipients == [SENDER]


def test_run_without_a_gmail_setting_names_it(monkeypatch):
    monkeypatch.delenv(GMAIL_APP_PASSWORD_VARIABLE)

    with pytest.raises(MissingSettingError, match=GMAIL_APP_PASSWORD_VARIABLE):
        briefing_sender.run_sender(MESSAGE.model_dump_json())
