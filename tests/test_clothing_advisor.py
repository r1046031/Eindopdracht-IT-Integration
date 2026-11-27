import pytest

from src.shared.advice.clothing_advisor import (
    advise_clothing,
    advise_outside_outfit,
    advise_running_outfit,
)
from tests.conftest import make_day_of_hours, make_forecast, make_hour


@pytest.mark.parametrize(
    ("feels_like_c", "expected_items"),
    [
        (15.1, ["T-shirt", "Shorts"]),
        (15.0, ["Long pants", "Long-sleeved shirt"]),
        (10.0, ["Long pants", "Long-sleeved shirt"]),
        (9.9, ["Long pants", "Sweater or long-sleeved shirt"]),
        (5.0, ["Long pants", "Sweater or long-sleeved shirt"]),
    ],
)
def test_running_outfit_follows_temperature_bands(feels_like_c, expected_items):
    hours = make_day_of_hours(feels_like_c=feels_like_c)

    advice = advise_running_outfit(hours)

    assert advice.items == expected_items


def test_running_outfit_below_five_degrees_adds_thermal_layers_and_beanie():
    advice = advise_running_outfit(make_day_of_hours(feels_like_c=4.9))

    assert advice.items[0] == "Long pants"
    assert "thermal shirt" in advice.items[1]
    assert advice.items[2] == "Beanie (optional)"


@pytest.mark.parametrize(
    ("wind_kph", "cloud_percent"),
    [(20.0, 10), (5.0, 70)],
)
def test_mild_running_outfit_adds_sweater_when_windy_or_cloudy(wind_kph, cloud_percent):
    hours = make_day_of_hours(feels_like_c=12.0, wind_kph=wind_kph, cloud_percent=cloud_percent)

    advice = advise_running_outfit(hours)

    assert advice.items == ["Long pants", "Long-sleeved shirt", "Running sweater"]


@pytest.mark.parametrize(
    ("feels_like_c", "wind_kph", "expected_jacket"),
    [
        (20.1, 5.0, "No jacket needed"),
        (20.0, 5.0, "Summer jacket (or none)"),
        (15.0, 5.0, "Interseason jacket"),
        (7.0, 5.0, "Interseason jacket"),
        (7.0, 25.0, "Winter jacket (it is windy)"),
        (4.0, 5.0, "Winter jacket, beanie and gloves optional"),
    ],
)
def test_outside_outfit_picks_jacket_for_coldest_hour(feels_like_c, wind_kph, expected_jacket):
    hours = [make_hour(8, feels_like_c=feels_like_c, wind_kph=wind_kph), make_hour(14, 25.0)]

    advice = advise_outside_outfit(hours)

    assert advice.items == [expected_jacket]


def test_outside_outfit_adds_rain_jacket_when_rain_is_likely():
    hours = [make_hour(8, feels_like_c=12.0, chance_of_rain_percent=50, precipitation_mm=0.5)]

    advice = advise_outside_outfit(hours)

    assert advice.items == ["Interseason jacket", "Rain jacket"]


def test_outside_outfit_adds_rain_trousers_for_heavy_rain():
    hours = [
        make_hour(8, feels_like_c=12.0, chance_of_rain_percent=80, precipitation_mm=1.5),
        make_hour(9, feels_like_c=12.0, chance_of_rain_percent=80, precipitation_mm=1.5),
    ]

    advice = advise_outside_outfit(hours)

    assert advice.items == ["Interseason jacket", "Rain jacket", "Rain trousers for the bike"]


def test_advise_clothing_ignores_cold_night_hours():
    hours = [make_hour(hour, feels_like_c=-5.0 if hour < 7 else 18.0) for hour in range(24)]
    home = make_forecast("Brugge", hours)

    advice = advise_clothing(home, [home])

    assert advice.running.items == ["T-shirt", "Shorts"]
    assert advice.outside.items == ["Summer jacket (or none)"]
