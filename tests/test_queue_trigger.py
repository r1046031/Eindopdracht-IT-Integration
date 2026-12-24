import pytest

from src.sender import queue_trigger
from src.shared.errors import BriefingError


class FakeMessage:
    def get_body(self) -> bytes:
        return b'{"day": "2026-11-30"}'


def test_message_text_is_passed_to_the_sender(monkeypatch):
    received = []
    monkeypatch.setattr(queue_trigger, "run_sender", received.append)

    queue_trigger.briefing_dispatch(FakeMessage())

    assert received == ['{"day": "2026-11-30"}']


def test_failing_run_raises_an_error_without_details(monkeypatch):
    def fail(_message_text):
        raise RuntimeError("dummy-secret")

    monkeypatch.setattr(queue_trigger, "run_sender", fail)

    with pytest.raises(BriefingError) as raised:
        queue_trigger.briefing_dispatch(FakeMessage())

    assert "dummy-secret" not in str(raised.value)


def test_trigger_names_the_settings_instead_of_holding_their_values():
    [function] = queue_trigger.sender_blueprint._function_builders
    trigger = function.build().get_trigger()

    assert trigger.queue_name == "%SERVICE_BUS_QUEUE_NAME%"
    assert trigger.connection == "SERVICE_BUS_CONNECTION_STRING"
