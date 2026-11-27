from datetime import time

from src.shared.advice.hourly_temperature_table import build_hourly_temperature_table
from tests.conftest import make_day_of_hours, make_forecast, make_hour


def test_table_covers_eight_to_twenty_two_inclusive():
    forecast = make_forecast("Brugge", make_day_of_hours(feels_like_c=6.0))

    table = build_hourly_temperature_table([forecast])

    assert [row.time for row in table] == [time(hour) for hour in range(8, 23)]


def test_hours_outside_the_window_are_left_out():
    hours = [make_hour(7), make_hour(8), make_hour(22), make_hour(23)]

    table = build_hourly_temperature_table([make_forecast("Brugge", hours)])

    assert [row.time for row in table] == [time(8), time(22)]


def test_locations_are_merged_per_hour():
    brugge = make_forecast("Brugge", [make_hour(9, feels_like_c=4.0)])
    kortrijk = make_forecast("Kortrijk", [make_hour(9, feels_like_c=6.5)])

    table = build_hourly_temperature_table([brugge, kortrijk])

    assert len(table) == 1
    assert table[0].temperatures_c == {"Brugge": 4.0, "Kortrijk": 6.5}


def test_rows_are_sorted_by_time():
    forecast = make_forecast("Brugge", [make_hour(15), make_hour(9)])

    table = build_hourly_temperature_table([forecast])

    assert [row.time for row in table] == [time(9), time(15)]


def test_no_forecasts_give_an_empty_table():
    assert build_hourly_temperature_table([]) == []
