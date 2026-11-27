from datetime import timedelta

from src.sender.formatters.html_email_formatter import (
    HtmlEmailFormatter,
    format_clock_time,
    format_delay,
)
from src.shared.advice.commute_planner import plan_commute
from src.shared.models.advice import ClothingAdvice, OutfitAdvice, RainPeriod
from src.shared.models.briefing import DailyBriefing
from src.shared.models.schedule import Lesson
from tests.conftest import (
    TEST_DAY,
    local_time,
    make_day_of_hours,
    make_forecast,
    make_lesson,
    make_train,
)


def make_briefing(**overrides) -> DailyBriefing:
    first_lesson = make_lesson(8, 45)
    values = {
        "day": TEST_DAY,
        "forecasts": [make_forecast("Brugge", make_day_of_hours(feels_like_c=8.0))],
        "rain_periods": [
            RainPeriod(location="Kortrijk", start=local_time(14), end=local_time(17), max_chance_percent=80)
        ],
        "clothing": ClothingAdvice(
            outside=OutfitAdvice(items=["Interseason jacket", "Rain jacket"], reason="cold"),
            running=OutfitAdvice(items=["Long pants", "Sweater or long-sleeved shirt"], reason="cool"),
        ),
        "lessons": [first_lesson],
        "commute": plan_commute(first_lesson, [make_train(8, 0, delay_minutes=3), make_train(7, 30)]),
        "warnings": [],
    }
    return DailyBriefing(**{**values, **overrides})


def test_full_briefing_shows_every_section():
    html = HtmlEmailFormatter().format(make_briefing())

    assert "Monday 30 November 2026" in html
    assert "<strong>Brugge</strong>" in html
    assert "Kortrijk 14:00–17:00 (up to 80%)" in html
    assert "Interseason jacket · Rain jacket" in html
    assert "Long pants · Sweater or long-sleeved shirt" in html
    assert "IT Integration" in html
    assert "be in Kortrijk by <strong>08:15</strong>" in html
    assert "07:24 → 08:00" in html
    assert "+3 min" in html


def test_day_without_classes_says_so_and_hides_commute():
    html = HtmlEmailFormatter().format(make_briefing(lessons=[], commute=None))

    assert "No classes today" in html
    assert "Commute" not in html


def test_failed_sources_show_warnings():
    briefing = make_briefing(
        lessons=None, commute=None, warnings=["Schedule is unavailable right now."]
    )

    html = HtmlEmailFormatter().format(briefing)

    assert "Schedule is unavailable right now." in html
    assert "The schedule could not be loaded." in html


def test_no_train_in_time_shows_hint():
    lesson = make_lesson(8, 45)
    briefing = make_briefing(lessons=[lesson], commute=plan_commute(lesson, []))

    html = HtmlEmailFormatter().format(briefing)

    assert "No train arrives in time" in html


def test_text_from_sources_is_escaped():
    lesson = Lesson(start=local_time(9), end=local_time(10), course="<script>x</script>")

    html = HtmlEmailFormatter().format(make_briefing(lessons=[lesson], commute=None))

    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_format_helpers():
    assert format_clock_time(local_time(7, 5)) == "07:05"
    assert format_delay(timedelta(0)) == "on time"
    assert format_delay(timedelta(minutes=4)) == "+4 min"


def test_lesson_shows_teacher_and_room_and_train_shows_transfers():
    lesson = Lesson(
        start=local_time(11), end=local_time(13), course="AI", teacher="D. Hostens", room="H 62.01"
    )
    trains = [make_train(9, 45, travel_minutes=48), make_train(10, 1, travel_minutes=63, transfers=1)]

    html = HtmlEmailFormatter().format(
        make_briefing(lessons=[lesson], commute=plan_commute(lesson, trains))
    )

    assert "D. Hostens · H 62.01" in html
    assert "08:57 → 09:45 · IC 945 · platform 5 · direct" in html
    assert "08:58 → 10:01 · IC 1001 · platform 5 · 1 transfer(s)" in html
