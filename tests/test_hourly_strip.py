from datetime import time

from src.shared.advice.hourly_strip import build_hourly_strip
from tests.conftest import make_day_of_hours, make_forecast, make_hour


def test_strip_covers_eight_to_twenty_two_inclusive():
    forecast = make_forecast("Brugge", make_day_of_hours(feels_like_c=6.0))

    strip = build_hourly_strip(forecast)

    assert strip.location == "Brugge"
    assert [slot.time for slot in strip.slots] == [time(hour) for hour in range(8, 23)]


def test_hours_outside_the_window_are_left_out():
    hours = [make_hour(7), make_hour(8), make_hour(22), make_hour(23)]

    strip = build_hourly_strip(make_forecast("Brugge", hours))

    assert [slot.time for slot in strip.slots] == [time(8), time(22)]


def test_slot_shows_temperature_and_weather_emoji():
    sunny_hour = make_hour(12, feels_like_c=4.0)

    strip = build_hourly_strip(make_forecast("Brugge", [sunny_hour]))

    assert strip.slots[0].temperature_c == 4.0
    assert strip.slots[0].emoji == "☀️"


def test_slots_are_sorted_by_time():
    forecast = make_forecast("Brugge", [make_hour(15), make_hour(9)])

    strip = build_hourly_strip(forecast)

    assert [slot.time for slot in strip.slots] == [time(9), time(15)]


def test_forecast_without_hours_in_the_window_has_no_strip():
    forecast = make_forecast("Brugge", [make_hour(6)])

    assert build_hourly_strip(forecast) is None
