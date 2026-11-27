from datetime import date

import httpx
import pytest

from src.fetcher.clients.schedule_client import ScheduleClient, ScheduleClientSettings
from src.shared.errors import ExternalServiceError, PayloadValidationError
from tests.conftest import TEST_DAY, create_http_client, local_time, read_fixture

ICS_URL = "https://timetable.example/private-token.ics"


def create_schedule_client(handler, retry_policy) -> ScheduleClient:
    settings = ScheduleClientSettings(ics_url=ICS_URL, retry_policy=retry_policy)
    return ScheduleClient(create_http_client(handler), settings)


def serve_fixture(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, content=read_fixture("schedule.ics"))


def test_fetch_lessons_returns_timed_lessons_sorted_by_start(no_wait_retry_policy):
    lessons = create_schedule_client(serve_fixture, no_wait_retry_policy).fetch_lessons(TEST_DAY)

    assert [lesson.course for lesson in lessons] == ["IT Integration", "Networks"]
    assert lessons[0].start == local_time(8, 45)
    assert lessons[0].end == local_time(11, 45)
    assert lessons[0].room == "Room A.101"


def test_fetch_lessons_returns_empty_list_on_day_without_classes(no_wait_retry_policy):
    lessons = create_schedule_client(serve_fixture, no_wait_retry_policy).fetch_lessons(
        date(2026, 12, 5)
    )

    assert lessons == []


def test_fetch_lessons_rejects_invalid_calendar(no_wait_retry_policy):
    client = create_schedule_client(
        lambda _request: httpx.Response(200, text="<html>login</html>"), no_wait_retry_policy
    )

    with pytest.raises(PayloadValidationError):
        client.fetch_lessons(TEST_DAY)


def test_ics_url_is_not_in_error_message(no_wait_retry_policy):
    client = create_schedule_client(lambda _request: httpx.Response(404), no_wait_retry_policy)

    with pytest.raises(ExternalServiceError) as error:
        client.fetch_lessons(TEST_DAY)
    assert "private-token" not in str(error.value)
