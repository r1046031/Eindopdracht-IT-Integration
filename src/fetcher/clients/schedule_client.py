"""iCal/ICS adapter: returns the lessons of one day from a timetable export."""

from dataclasses import dataclass, field
from datetime import date, datetime

import httpx
import icalendar
import recurring_ical_events

from src.shared.constants import LOCAL_TIMEZONE
from src.shared.errors import PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.schedule import Lesson

OPERATION = "Schedule ICS download"


@dataclass(frozen=True)
class ScheduleClientSettings:
    ics_url: str = field(repr=False)
    retry_policy: RetryPolicy = RetryPolicy()


class ScheduleClient:
    def __init__(self, http_client: httpx.Client, settings: ScheduleClientSettings) -> None:
        self._http_client = http_client
        self._settings = settings

    def fetch_lessons(self, day: date) -> list[Lesson]:
        response = send_with_retry(
            lambda: self._http_client.get(self._settings.ics_url),
            OPERATION,
            self._settings.retry_policy,
        )
        calendar = _parse_calendar(response.content)
        events = recurring_ical_events.of(calendar).at(day)
        lessons = [_to_lesson(event) for event in events if _is_timed_event(event)]
        return sorted(lessons, key=lambda lesson: lesson.start)


def _parse_calendar(content: bytes) -> icalendar.Calendar:
    try:
        return icalendar.Calendar.from_ical(content)
    except ValueError as error:
        raise PayloadValidationError(OPERATION, "the response is not a valid iCalendar") from error


def _is_timed_event(event: icalendar.Event) -> bool:
    """All-day entries such as holidays have a date instead of a datetime."""
    return isinstance(event.get("DTSTART").dt, datetime)


def _to_lesson(event: icalendar.Event) -> Lesson:
    return Lesson(
        start=_to_local_time(event.get("DTSTART").dt),
        end=_to_local_time(event.get("DTEND", event.get("DTSTART")).dt),
        course=str(event.get("SUMMARY", "Untitled lesson")),
        room=str(event.get("LOCATION", "")),
    )


def _to_local_time(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=LOCAL_TIMEZONE)
    return moment.astimezone(LOCAL_TIMEZONE)
