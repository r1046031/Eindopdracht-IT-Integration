import json
from datetime import datetime, timezone

import pytest
from azure.servicebus.exceptions import ServiceBusConnectionError

from src.fetcher.message_publisher import MessagePublisher
from src.shared.errors import ExternalServiceError
from src.shared.models.message import BriefingMessage
from tests.conftest import TEST_DAY, local_time
from tests.test_message import BRIEFING_KEY, RUN_TIME

MESSAGE = BriefingMessage(day=TEST_DAY, run_time=RUN_TIME, briefing_key=BRIEFING_KEY)


class FakeServiceBusClient:
    """Acts as the client and as the queue sender it hands out."""

    def __init__(self, error: Exception | None = None) -> None:
        self.sent = []
        self.queue_name = None
        self.is_closed = False
        self._error = error

    def get_queue_sender(self, queue_name):
        self.queue_name = queue_name
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_error_details) -> None:
        self.is_closed = True

    def send_messages(self, message) -> None:
        if self._error:
            raise self._error
        self.sent.append(message)


def test_message_on_the_queue_holds_only_the_reference_to_the_briefing():
    client = FakeServiceBusClient()

    MessagePublisher(client, "briefing-ready").publish(MESSAGE, local_time(7))

    [queue_message] = client.sent
    assert client.queue_name == "briefing-ready"
    assert client.is_closed
    assert json.loads(b"".join(queue_message.body)) == {
        "day": "2026-11-30",
        "run_time": "2026-11-30T05:45:00Z",
        "briefing_key": BRIEFING_KEY,
        "failure": None,
    }


def test_queue_holds_the_message_back_until_the_given_time_in_utc():
    client = FakeServiceBusClient()

    MessagePublisher(client, "briefing-ready").publish(MESSAGE, local_time(7))

    [queue_message] = client.sent
    expected = datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc)
    assert queue_message.scheduled_enqueue_time_utc == expected
    assert queue_message.scheduled_enqueue_time_utc.utcoffset() == expected.utcoffset()


def test_service_bus_error_becomes_a_briefing_error_without_its_text():
    client = FakeServiceBusClient(ServiceBusConnectionError(message="dummy-namespace not found"))

    with pytest.raises(ExternalServiceError) as raised:
        MessagePublisher(client, "briefing-ready").publish(MESSAGE, local_time(7))

    assert raised.value.reason == "ServiceBusConnectionError"
    assert "dummy-namespace" not in str(raised.value)
