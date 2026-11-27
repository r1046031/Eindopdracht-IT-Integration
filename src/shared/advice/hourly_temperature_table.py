"""Collect the temperature per hour and location for the morning table."""

from datetime import time

from src.shared.constants.weather import HOURLY_TEMPERATURE_END, HOURLY_TEMPERATURE_START
from src.shared.models.weather import HourlyTemperature, WeatherForecast


def build_hourly_temperature_table(forecasts: list[WeatherForecast]) -> list[HourlyTemperature]:
    """One row per hour from 08:00 to 22:00; a location without that hour has no value."""
    temperatures_by_hour: dict[time, dict[str, float]] = {}
    for forecast in forecasts:
        for hour in forecast.hours:
            hour_of_day = hour.time.time()
            if HOURLY_TEMPERATURE_START <= hour_of_day <= HOURLY_TEMPERATURE_END:
                temperatures_by_hour.setdefault(hour_of_day, {})[forecast.location] = hour.temperature_c
    return [
        HourlyTemperature(time=hour_of_day, temperatures_c=temperatures)
        for hour_of_day, temperatures in sorted(temperatures_by_hour.items())
    ]
