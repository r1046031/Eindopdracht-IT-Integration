"""iCal/ICS adapter: returns the events of one day from one calendar feed.

The feed link is a read-only capability URL, so it never appears in logs or errors;
messages name the calendar label instead.
"""

import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

import httpx
import icalendar
import recurring_ical_events

from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.errors import PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.calendar import CalendarEvent, CalendarLabel

WEBCAL_SCHEME = "webcal://"
HTTPS_SCHEME = "https://"
DEFAULT_TITLE = "Untitled event"
SUMMARY_SEPARATOR = ","
ONE_DAY = timedelta(days=1)
# Timetable summaries look like "V5R360 AI Driven Android Development, Teacher, 01 College".
COURSE_CODE_PATTERN = re.compile(r"^(?=[A-Z0-9]*\d)[A-Z0-9]{4,}\s+(?P<name>.+)$")


@dataclass(frozen=True)
class CalendarClientSettings:
    ics_url: str = field(repr=False)
    label: CalendarLabel
    retry_policy: RetryPolicy = RetryPolicy()


class CalendarClient:
    def __init__(self, http_client: httpx.Client, settings: CalendarClientSettings) -> None:
        self._http_client = http_client
        self._settings = settings

    @property
    def label(self) -> CalendarLabel:
        return self._settings.label

    def fetch_events(self, day: date) -> list[CalendarEvent]:
        operation = f"{self.label.value} calendar download"
        response = send_with_retry(
            lambda: self._http_client.get(to_https_url(self._settings.ics_url)),
            operation,
            self._settings.retry_policy,
        )
        calendar = _parse_calendar(response.content, operation)
        day_start = _to_local_midnight(day)
        # between() with the local day works for events crossing midnight; at(date) misses them.
        occurrences = recurring_ical_events.of(calendar).between(day_start, day_start + ONE_DAY)
        events = [self._to_calendar_event(event) for event in occurrences]
        return sorted(events, key=lambda event: event.start)

    def _to_calendar_event(self, event: icalendar.Event) -> CalendarEvent:
        start = event.get("DTSTART").dt
        end = event.get("DTEND", event.get("DTSTART")).dt
        is_all_day = not isinstance(start, datetime)
        return CalendarEvent(
            start=_to_local_midnight(start) if is_all_day else _to_local_time(start),
            end=_all_day_end(start, end) if is_all_day else _to_local_time(end),
            title=clean_title(str(event.get("SUMMARY", DEFAULT_TITLE))),
            location=str(event.get("LOCATION", "")).strip(),
            is_all_day=is_all_day,
            calendar=self.label,
        )


def to_https_url(ics_url: str) -> str:
    """iCloud shares calendars as webcal:// links, which are plain HTTPS underneath."""
    if ics_url.lower().startswith(WEBCAL_SCHEME):
        return HTTPS_SCHEME + ics_url[len(WEBCAL_SCHEME):]
    return ics_url


def clean_title(summary: str) -> str:
    """Keep the course name of "CODE Course, Teacher, ..." summaries; others stay unchanged."""
    first_part = summary.split(SUMMARY_SEPARATOR)[0].strip()
    course = COURSE_CODE_PATTERN.match(first_part)
    return course.group("name") if course else summary.strip()


def _parse_calendar(content: bytes, operation: str) -> icalendar.Calendar:
    try:
        return icalendar.Calendar.from_ical(content)
    except ValueError as error:
        raise PayloadValidationError(operation, "the response is not a valid iCalendar") from error


def _to_local_time(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=LOCAL_TIMEZONE)
    return moment.astimezone(LOCAL_TIMEZONE)


def _to_local_midnight(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=LOCAL_TIMEZONE)


def _all_day_end(start: date, end: date) -> datetime:
    """An all-day DTEND is exclusive; a missing or equal one means a single day."""
    if isinstance(end, datetime) or end <= start:
        return _to_local_midnight(start + ONE_DAY)
    return _to_local_midnight(end)
