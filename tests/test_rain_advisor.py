from src.shared.advice.rain_advisor import find_rain_periods
from tests.conftest import local_time, make_forecast, make_hour


def test_consecutive_rainy_hours_become_one_period():
    hours = [make_hour(hour, chance_of_rain_percent=80 if 14 <= hour <= 16 else 10) for hour in range(24)]

    periods = find_rain_periods(make_forecast("Kortrijk", hours))

    assert len(periods) == 1
    assert periods[0].start == local_time(14)
    assert periods[0].end == local_time(17)
    assert periods[0].max_chance_percent == 80


def test_rain_at_night_is_ignored():
    hours = [make_hour(hour, chance_of_rain_percent=90 if hour < 6 else 0) for hour in range(24)]

    assert find_rain_periods(make_forecast("Brugge", hours)) == []


def test_separate_rain_showers_become_separate_periods():
    hours = [make_hour(hour, chance_of_rain_percent=60 if hour in (8, 12) else 0) for hour in range(24)]

    periods = find_rain_periods(make_forecast("Brugge", hours))

    assert [period.start for period in periods] == [local_time(8), local_time(12)]
