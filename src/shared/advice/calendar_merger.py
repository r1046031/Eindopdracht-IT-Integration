"""Combine the calendar feeds into one list and find the event that sets the commute."""

from collections.abc import Mapping
from datetime import date

from src.shared.models.calendar import CalendarDay, CalendarEvent, CalendarLabel

COMMUTE_CALENDAR = CalendarLabel.SCHOOL


def merge_calendar_feeds(
    events_by_calendar: Mapping[CalendarLabel, list[CalendarEvent]],
    unavailable_calendars: list[CalendarLabel],
) -> CalendarDay:
    """All-day events first, then by start. An event seen twice keeps its first feed's copy."""
    unique_events: dict[tuple, CalendarEvent] = {}
    for events in events_by_calendar.values():
        for event in events:
            unique_events.setdefault(_duplicate_key(event), event)
    return CalendarDay(
        events=sorted(unique_events.values(), key=_display_order),
        unavailable_calendars=unavailable_calendars,
    )


def find_commute_event(calendar_day: CalendarDay, day: date) -> CalendarEvent | None:
    """The first timed school timetable event of the day that has a location, if any."""
    return next(
        (event for event in calendar_day.events if _is_commute_candidate(event, day)), None
    )


def _duplicate_key(event: CalendarEvent) -> tuple:
    return event.start, event.title.strip()


def _display_order(event: CalendarEvent) -> tuple:
    return not event.is_all_day, event.start, event.title


def _is_commute_candidate(event: CalendarEvent, day: date) -> bool:
    return (
        event.calendar == COMMUTE_CALENDAR
        and not event.is_all_day
        and bool(event.location)
        and event.start.date() == day
    )
