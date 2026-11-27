from datetime import date

import httpx
import pytest

from src.fetcher.clients.calendar_client import (
    CalendarClient,
    CalendarClientSettings,
    clean_title,
    to_https_url,
)
from src.shared.errors import ExternalServiceError, PayloadValidationError
from src.shared.models.calendar import CalendarLabel
from tests.conftest import TEST_DAY, create_http_client, local_time, read_fixture

ICS_URL = "https://timetable.example/private-token.ics"
WEBCAL_URL = "webcal://p01-caldav.icloud.example/published/2/secret-token"

MULTI_DAY_CALENDAR = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Test//EN\r\n"
    "BEGIN:VEVENT\r\nUID:trip@test\r\nDTSTART;VALUE=DATE:20261129\r\n"
    "DTEND;VALUE=DATE:20261202\r\nSUMMARY:Ski trip\r\nEND:VEVENT\r\n"
    "BEGIN:VEVENT\r\nUID:party@test\r\nDTSTART:20261129T200000Z\r\n"
    "DTEND:20261130T020000Z\r\nSUMMARY:Party\r\nEND:VEVENT\r\n"
    "END:VCALENDAR\r\n"
)


def create_calendar_client(
    handler, retry_policy, url: str = ICS_URL, label: CalendarLabel = CalendarLabel.SCHOOL
) -> CalendarClient:
    settings = CalendarClientSettings(ics_url=url, label=label, retry_policy=retry_policy)
    return CalendarClient(create_http_client(handler), settings)


def serve_fixture(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, content=read_fixture("schedule.ics"))


def test_fetch_events_returns_all_day_first_then_timed_events(no_wait_retry_policy):
    events = create_calendar_client(serve_fixture, no_wait_retry_policy).fetch_events(TEST_DAY)

    assert [event.title for event in events] == ["Study day", "IT Integration", "Networks"]
    assert events[0].is_all_day
    assert (events[0].start, events[0].end) == (local_time(0), local_time(0, day=date(2026, 12, 1)))
    assert events[0].location == ""


def test_fetch_events_expands_recurring_events(no_wait_retry_policy):
    events = create_calendar_client(serve_fixture, no_wait_retry_policy).fetch_events(TEST_DAY)

    recurring = events[1]
    assert (recurring.start, recurring.end) == (local_time(8, 45), local_time(11, 45))
    assert recurring.location == "Room A.101"
    assert not recurring.is_all_day


def test_fetch_events_tags_every_event_with_its_calendar(no_wait_retry_policy):
    client = create_calendar_client(
        serve_fixture, no_wait_retry_policy, label=CalendarLabel.PRIVATE
    )

    events = client.fetch_events(TEST_DAY)

    assert {event.calendar for event in events} == {CalendarLabel.PRIVATE}


def test_fetch_events_includes_multi_day_events(no_wait_retry_policy):
    client = create_calendar_client(
        lambda _request: httpx.Response(200, text=MULTI_DAY_CALENDAR), no_wait_retry_policy
    )

    events = client.fetch_events(TEST_DAY)

    assert [event.title for event in events] == ["Ski trip", "Party"]
    assert events[0].is_all_day
    assert events[0].end == local_time(0, day=date(2026, 12, 2))
    assert events[1].end == local_time(3)


def test_fetch_events_downloads_webcal_links_over_https(no_wait_retry_policy):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return serve_fixture(request)

    create_calendar_client(handler, no_wait_retry_policy, url=WEBCAL_URL).fetch_events(TEST_DAY)

    assert requests[0].url.scheme == "https"
    assert requests[0].url.path == "/published/2/secret-token"


def test_fetch_events_returns_empty_list_on_empty_day(no_wait_retry_policy):
    events = create_calendar_client(serve_fixture, no_wait_retry_policy).fetch_events(
        date(2026, 12, 5)
    )

    assert events == []


def test_fetch_events_rejects_invalid_calendar(no_wait_retry_policy):
    client = create_calendar_client(
        lambda _request: httpx.Response(200, text="<html>login</html>"), no_wait_retry_policy
    )

    with pytest.raises(PayloadValidationError, match="School calendar"):
        client.fetch_events(TEST_DAY)


@pytest.mark.parametrize("url", [ICS_URL, WEBCAL_URL])
def test_link_is_not_in_error_message(url, no_wait_retry_policy):
    client = create_calendar_client(
        lambda _request: httpx.Response(404),
        no_wait_retry_policy,
        url=url,
        label=CalendarLabel.SCHOOL_EXTRA,
    )

    with pytest.raises(ExternalServiceError) as error:
        client.fetch_events(TEST_DAY)
    assert "token" not in str(error.value)
    assert "School extra calendar" in str(error.value)


def test_link_is_not_in_settings_repr():
    settings = CalendarClientSettings(ics_url=ICS_URL, label=CalendarLabel.SCHOOL)

    assert "private-token" not in repr(settings)


@pytest.mark.parametrize(
    ("summary", "expected_title"),
    [
        (
            "V5R360 AI Driven Android Development, Dirk Hostens, 01 College, info: 3SD",
            "AI Driven Android Development",
        ),
        ("Study day, campus closed", "Study day, campus closed"),
        ("Dentist", "Dentist"),
    ],
)
def test_clean_title_keeps_course_name(summary, expected_title):
    assert clean_title(summary) == expected_title


def test_to_https_url_leaves_https_links_unchanged():
    assert to_https_url(ICS_URL) == ICS_URL
    assert to_https_url("WEBCAL://host/feed") == "https://host/feed"
