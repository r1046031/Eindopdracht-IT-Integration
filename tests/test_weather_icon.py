import pytest

from src.shared.advice.weather_icon import weather_emoji


@pytest.mark.parametrize(
    ("condition_code", "is_day", "expected"),
    [
        (1000, True, "☀️"),
        (1000, False, "🌙"),
        (1003, True, "⛅"),
        (1003, False, "☁️"),
        (1009, True, "☁️"),
        (1135, True, "🌫️"),
        (1183, True, "🌦️"),
        (1183, False, "🌧️"),
        (1195, True, "🌧️"),
        (1225, True, "🌨️"),
        (1276, False, "⛈️"),
    ],
)
def test_condition_code_maps_to_emoji(condition_code, is_day, expected):
    assert weather_emoji(condition_code, is_day) == expected


def test_unknown_code_falls_back_to_thermometer():
    assert weather_emoji(9999, True) == "🌡️"
