import json
import logging
from contextlib import nullcontext
from datetime import datetime, timezone

import pytest
from azure.core.exceptions import ServiceRequestError

from src.fetcher import briefing_fetcher
from src.shared.blob_storage import BlobStorage
from src.shared.errors import ExternalServiceError, MissingSettingError
from src.shared.models.message import BriefingFailure, BriefingStep
from src.shared.payload_store import PayloadStore
from src.shared.set_snapshot_store import BlobSetSnapshotStore
from src.shared.settings import QUEUE_NAME_VARIABLE, WEATHERAPI_KEY_VARIABLE
from tests.conftest import TEST_DAY
from tests.fake_container import BrokenContainer, FakeContainer
from tests.test_briefing_email import SECRETS
from tests.test_html_email_formatter import make_briefing
from tests.test_message_publisher import FakeServiceBusClient
from tests.test_settings import AZURE_ENVIRONMENT, STORAGE_KEY

RUN_TIME = datetime(2026, 11, 30, 5, 45, tzinfo=timezone.utc)
BRIEFING_KEY = "briefings/2026-11-30/054500.json"


@pytest.fixture(autouse=True)
def dummy_settings(monkeypatch):
    for variable, value in (SECRETS | AZURE_ENVIRONMENT).items():
        monkeypatch.setenv(variable, value)


@pytest.fixture(autouse=True)
def restore_log_formatters():
    handlers = list(logging.getLogger().handlers)
    formatters = [handler.formatter for handler in handlers]
    yield
    for handler, formatter in zip(handlers, formatters):
        handler.setFormatter(formatter)


@pytest.fixture(autouse=True)
def gathered(monkeypatch) -> list:
    """Replace the real sources, and remember what was asked."""
    calls = []

    def fake_gather(_settings, day, set_snapshots):
        calls.append((day, set_snapshots))
        return make_briefing()

    monkeypatch.setattr(briefing_fetcher, "gather_briefing", fake_gather)
    return calls


def use_azure(monkeypatch, container, service_bus) -> None:
    class FakeContainerClient:
        @staticmethod
        def from_connection_string(connection_string, container_name):
            assert (STORAGE_KEY in connection_string, container_name) == (True, "payloads")
            return nullcontext(container)

    class FakeBusClient:
        @staticmethod
        def from_connection_string(_connection_string):
            return service_bus

    monkeypatch.setattr(briefing_fetcher, "ContainerClient", FakeContainerClient)
    monkeypatch.setattr(briefing_fetcher, "ServiceBusClient", FakeBusClient)


def fail_to_gather(*_arguments):
    raise RuntimeError(f"cannot open {SECRETS[WEATHERAPI_KEY_VARIABLE]}")


def test_briefing_is_stored_and_the_message_refers_to_it(gathered):
    storage = BlobStorage(FakeContainer())

    message = briefing_fetcher.make_message(storage, RUN_TIME)

    assert (message.day, message.run_time) == (TEST_DAY, RUN_TIME)
    assert (message.briefing_key, message.failure) == (BRIEFING_KEY, None)
    assert PayloadStore(storage).load_briefing(BRIEFING_KEY) == make_briefing()
    [(day, set_snapshots)] = gathered
    assert day == TEST_DAY
    assert isinstance(set_snapshots, BlobSetSnapshotStore)


def test_missing_source_setting_is_reported_to_the_sender(monkeypatch):
    monkeypatch.delenv(WEATHERAPI_KEY_VARIABLE)

    message = briefing_fetcher.make_message(BlobStorage(FakeContainer()), RUN_TIME)

    assert message.failure == BriefingFailure(
        step=BriefingStep.READING_SETTINGS, reason="the setting WEATHERAPI_KEY is missing"
    )


def test_failing_build_is_reported_without_secrets(monkeypatch, caplog):
    monkeypatch.setattr(briefing_fetcher, "gather_briefing", fail_to_gather)

    message = briefing_fetcher.make_message(BlobStorage(FakeContainer()), RUN_TIME)

    assert message.failure == BriefingFailure(
        step=BriefingStep.GATHERING_DATA, reason="RuntimeError"
    )
    assert "RuntimeError: cannot open [redacted]" in caplog.text


def test_failing_storage_is_reported_to_the_sender():
    storage = BlobStorage(BrokenContainer(ServiceRequestError("no connection")))

    message = briefing_fetcher.make_message(storage, RUN_TIME)

    assert message.failure.step == BriefingStep.SAVING_BRIEFING
    assert message.failure.reason == "ServiceRequestError after 1 attempt"


@pytest.mark.parametrize("is_failing", [False, True])
def test_run_puts_one_message_on_the_queue(monkeypatch, is_failing):
    service_bus = FakeServiceBusClient()
    use_azure(monkeypatch, FakeContainer(), service_bus)
    if is_failing:
        monkeypatch.setattr(briefing_fetcher, "gather_briefing", fail_to_gather)

    briefing_fetcher.run_fetcher(RUN_TIME)

    [queue_message] = service_bus.sent
    content = json.loads(b"".join(queue_message.body))
    assert service_bus.queue_name == "briefing-ready"
    assert (content["failure"] is not None) == is_failing
    assert (content["briefing_key"] is None) == is_failing


def test_run_without_an_azure_setting_names_it(monkeypatch):
    monkeypatch.delenv(QUEUE_NAME_VARIABLE)

    with pytest.raises(MissingSettingError, match=QUEUE_NAME_VARIABLE):
        briefing_fetcher.run_fetcher(RUN_TIME)


def test_run_fails_when_the_queue_does_not_take_the_message(monkeypatch):
    broken_bus = FakeServiceBusClient(ServiceRequestError("no connection"))
    use_azure(monkeypatch, FakeContainer(), broken_bus)

    with pytest.raises(ExternalServiceError):
        briefing_fetcher.run_fetcher(RUN_TIME)


@pytest.mark.parametrize(
    ("run_time", "expected_delivery"),
    [
        (datetime(2026, 7, 1, 4, 45, tzinfo=timezone.utc), datetime(2026, 7, 1, 5, 0)),
        (datetime(2026, 12, 24, 5, 45, tzinfo=timezone.utc), datetime(2026, 12, 24, 6, 0)),
        (datetime(2026, 3, 29, 4, 45, tzinfo=timezone.utc), datetime(2026, 3, 29, 5, 0)),
        (datetime(2026, 10, 25, 5, 45, tzinfo=timezone.utc), datetime(2026, 10, 25, 6, 0)),
    ],
    ids=["summer", "winter", "first summer day", "first winter day"],
)
def test_sender_gets_the_message_at_seven_belgian_time(monkeypatch, run_time, expected_delivery):
    service_bus = FakeServiceBusClient()
    use_azure(monkeypatch, FakeContainer(), service_bus)

    briefing_fetcher.run_fetcher(run_time)

    [queue_message] = service_bus.sent
    assert queue_message.scheduled_enqueue_time_utc == expected_delivery.replace(
        tzinfo=timezone.utc
    )
