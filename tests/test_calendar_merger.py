from datetime import date, timedelta

from src.shared.advice.calendar_merger import find_commute_event, merge_calendar_feeds
from src.shared.models.calendar import CalendarEvent, CalendarLabel
from tests.conftest import TEST_DAY, local_time

SCHOOL = CalendarLabel.SCHOOL
SCHOOL_EXTRA = CalendarLabel.SCHOOL_EXTRA
PRIVATE = CalendarLabel.PRIVATE


def make_event(
    hour: int,
    title: str,
    calendar: CalendarLabel = SCHOOL,
    location: str = "",
    day: date = TEST_DAY,
) -> CalendarEvent:
    start = local_time(hour, day=day)
    return CalendarEvent(
        start=start, end=start + timedelta(hours=1), title=title, location=location, calendar=calendar
    )


def make_all_day_event(title: str, calendar: CalendarLabel = SCHOOL) -> CalendarEvent:
    start = local_time(0)
    return CalendarEvent(
        start=start, end=start + timedelta(days=1), title=title, is_all_day=True, calendar=calendar
    )


def test_merges_three_feeds_sorted_with_all_day_events_first():
    feeds = {
        SCHOOL: [make_event(13, "Networks", location="B.204")],
        SCHOOL_EXTRA: [make_event(10, "Guest lecture", SCHOOL_EXTRA), make_all_day_event("Exam week", SCHOOL_EXTRA)],
        PRIVATE: [make_event(18, "Dentist", PRIVATE)],
    }

    calendar_day = merge_calendar_feeds(feeds, [])

    assert [event.title for event in calendar_day.events] == [
        "Exam week",
        "Guest lecture",
        "Networks",
        "Dentist",
    ]
    assert calendar_day.unavailable_calendars == []


def test_same_start_and_title_in_two_feeds_is_shown_once():
    feeds = {
        SCHOOL: [make_event(9, "IT Integration", location="A.101")],
        PRIVATE: [make_event(9, "IT Integration", PRIVATE), make_event(9, "Coffee", PRIVATE)],
    }

    calendar_day = merge_calendar_feeds(feeds, [])

    assert [(event.title, event.calendar) for event in calendar_day.events] == [
        ("Coffee", PRIVATE),
        ("IT Integration", SCHOOL),
    ]


def test_failed_feeds_are_listed_and_others_still_shown():
    calendar_day = merge_calendar_feeds({PRIVATE: [make_event(18, "Dentist", PRIVATE)]}, [SCHOOL, SCHOOL_EXTRA])

    assert [event.title for event in calendar_day.events] == ["Dentist"]
    assert calendar_day.unavailable_calendars == [SCHOOL, SCHOOL_EXTRA]


def test_all_feeds_failing_gives_empty_list():
    calendar_day = merge_calendar_feeds({}, [SCHOOL, SCHOOL_EXTRA, PRIVATE])

    assert calendar_day.events == []
    assert len(calendar_day.unavailable_calendars) == 3


def test_events_without_location_are_kept():
    calendar_day = merge_calendar_feeds({PRIVATE: [make_event(18, "Call mum", PRIVATE)]}, [])

    assert calendar_day.events[0].location == ""


def test_commute_event_is_first_timed_school_event_with_location():
    feeds = {
        SCHOOL: [
            make_event(9, "Self study"),
            make_event(11, "IT Integration", location="A.101"),
            make_event(13, "Networks", location="B.204"),
        ]
    }

    commute_event = find_commute_event(merge_calendar_feeds(feeds, []), TEST_DAY)

    assert commute_event.title == "IT Integration"


def test_earlier_extra_school_or_private_event_does_not_set_commute():
    feeds = {
        SCHOOL: [make_event(13, "Networks", location="B.204")],
        SCHOOL_EXTRA: [make_event(8, "Info session", SCHOOL_EXTRA, location="Aula")],
        PRIVATE: [make_event(7, "Gym", PRIVATE, location="Brugge")],
    }

    commute_event = find_commute_event(merge_calendar_feeds(feeds, []), TEST_DAY)

    assert commute_event.title == "Networks"


def test_no_commute_event_without_school_location():
    feeds = {SCHOOL: [make_event(9, "Online lecture")], PRIVATE: [make_event(8, "Gym", PRIVATE, "Gym")]}

    assert find_commute_event(merge_calendar_feeds(feeds, []), TEST_DAY) is None


def test_no_commute_event_with_only_all_day_events():
    feeds = {SCHOOL: [make_all_day_event("Study day")]}

    assert find_commute_event(merge_calendar_feeds(feeds, []), TEST_DAY) is None


def test_no_commute_event_without_events():
    assert find_commute_event(merge_calendar_feeds({SCHOOL: []}, []), TEST_DAY) is None


def test_school_event_from_previous_day_does_not_set_commute():
    yesterday = TEST_DAY - timedelta(days=1)
    feeds = {SCHOOL: [make_event(23, "Night lab", location="Lab", day=yesterday)]}

    assert find_commute_event(merge_calendar_feeds(feeds, []), TEST_DAY) is None
