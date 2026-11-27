from datetime import time, timedelta

from src.shared.advice.daylight_calculator import calculate_daylight
from tests.conftest import make_day_of_hours, make_forecast


def test_day_length_is_time_from_sunrise_to_sunset():
    forecast = make_forecast("Brugge", make_day_of_hours()).model_copy(
        update={"sunrise": time(8, 24), "sunset": time(16, 41)}
    )

    daylight = calculate_daylight(forecast)

    assert daylight.location == "Brugge"
    assert (daylight.sunrise, daylight.sunset) == (time(8, 24), time(16, 41))
    assert daylight.day_length == timedelta(hours=8, minutes=17)


def test_long_summer_day():
    forecast = make_forecast("Brugge", make_day_of_hours()).model_copy(
        update={"sunrise": time(5, 29), "sunset": time(22, 0)}
    )

    assert calculate_daylight(forecast).day_length == timedelta(hours=16, minutes=31)
