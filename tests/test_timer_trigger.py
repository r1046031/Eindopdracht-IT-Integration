from datetime import datetime, timezone

import pytest

from src.fetcher import timer_trigger
from src.shared.errors import BriefingError

SUMMER = (2026, 7, 1)
WINTER = (2026, 12, 24)
LAST_WINTER_DAY = (2026, 3, 28)
FIRST_SUMMER_DAY = (2026, 3, 29)
FIRST_WINTER_DAY = (2026, 10, 25)


def run_at(monkeypatch, day: tuple[int, int, int], utc_hour: int) -> list[datetime]:
    """Fire the timer at this UTC time and return the runs it started."""
    runs = []
    now = datetime(*day, utc_hour, 45, 2, tzinfo=timezone.utc)
    monkeypatch.setattr(timer_trigger, "current_utc_time", lambda: now)
    monkeypatch.setattr(timer_trigger, "run_fetcher", runs.append)
    timer_trigger.daily_fetch(None)
    return runs


@pytest.mark.parametrize(
    ("day", "expected_utc_hour"),
    [
        (SUMMER, 4),
        (WINTER, 5),
        (LAST_WINTER_DAY, 5),
        (FIRST_SUMMER_DAY, 4),
        (FIRST_WINTER_DAY, 5),
    ],
)
def test_only_the_run_at_a_quarter_to_seven_belgian_time_continues(
    monkeypatch, day, expected_utc_hour
):
    hours_that_ran = [hour for hour in (4, 5) if run_at(monkeypatch, day, hour)]

    assert hours_that_ran == [expected_utc_hour]


def test_failing_run_raises_an_error_without_details(monkeypatch):
    def fail(_run_time):
        raise RuntimeError("dummy-secret")

    run_time = datetime(*WINTER, 5, 45, tzinfo=timezone.utc)
    monkeypatch.setattr(timer_trigger, "current_utc_time", lambda: run_time)
    monkeypatch.setattr(timer_trigger, "run_fetcher", fail)

    with pytest.raises(BriefingError) as raised:
        timer_trigger.daily_fetch(None)

    assert "dummy-secret" not in str(raised.value)


def test_timer_fires_at_both_possible_utc_times():
    [function] = timer_trigger.fetcher_blueprint._function_builders
    trigger = function.build().get_trigger()

    assert trigger.schedule == "0 45 4,5 * * *"
    assert not trigger.run_on_startup
