"""Mention another location's weather only where it differs noticeably from home."""

from src.shared.constants.weather import (
    PRECIPITATION_CHANCE_DIFFERENCE_THRESHOLD_PERCENT,
    TEMPERATURE_DIFFERENCE_THRESHOLD_C,
)
from src.shared.models.weather import WeatherForecast


def compare_with_home(home: WeatherForecast, other: WeatherForecast) -> list[str]:
    """Notices for a different max temperature, or a higher chance of rain or snow, at `other`."""
    notices = [
        _compare_max_temperature(home, other),
        _compare_chance(other.location, "rain", home.chance_of_rain_percent, other.chance_of_rain_percent),
        _compare_chance(other.location, "snow", home.chance_of_snow_percent, other.chance_of_snow_percent),
    ]
    return [notice for notice in notices if notice]


def _compare_max_temperature(home: WeatherForecast, other: WeatherForecast) -> str | None:
    difference_c = other.max_temperature_c - home.max_temperature_c
    if abs(difference_c) < TEMPERATURE_DIFFERENCE_THRESHOLD_C:
        return None
    direction = "warmer" if difference_c > 0 else "colder"
    return (
        f"In {other.location} it will be {round(abs(difference_c))}° {direction} "
        f"(max {round(other.max_temperature_c)}°)."
    )


def _compare_chance(location: str, precipitation: str, home_percent: int, other_percent: int) -> str | None:
    difference_percent = other_percent - home_percent
    if difference_percent < PRECIPITATION_CHANCE_DIFFERENCE_THRESHOLD_PERCENT:
        return None
    return (
        f"In {location} the chance of {precipitation} is {difference_percent}% higher "
        f"({other_percent}%)."
    )
