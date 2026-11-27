from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict


class CalendarLabel(str, Enum):
    """Which feed an event came from. Only the school timetable drives the commute."""

    SCHOOL = "School"
    SCHOOL_EXTRA = "School extra"
    PRIVATE = "Private"


class CalendarEvent(BaseModel):
    """One event of the day. All-day events start and end at local midnight."""

    model_config = ConfigDict(frozen=True)

    start: datetime
    end: datetime
    title: str
    location: str = ""
    is_all_day: bool = False
    calendar: CalendarLabel


class CalendarDay(BaseModel):
    """Today's events from every feed that loaded, plus the feeds that did not."""

    model_config = ConfigDict(frozen=True)

    events: list[CalendarEvent]
    unavailable_calendars: list[CalendarLabel]
