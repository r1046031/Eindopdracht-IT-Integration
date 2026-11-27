"""Collect the hourly temperature and weather icon per location for the morning strip."""

from src.shared.advice.weather_icon import weather_emoji
from src.shared.constants.weather import HOURLY_STRIP_END, HOURLY_STRIP_START
from src.shared.models.weather import HourlyStrip, HourlyWeather, HourSlot, WeatherForecast


def build_hourly_strips(forecasts: list[WeatherForecast]) -> list[HourlyStrip]:
    """One strip per location, 08:00 to 22:00 in time order; a location without those hours is left out."""
    strips = [_build_strip(forecast) for forecast in forecasts]
    return [strip for strip in strips if strip.slots]


def _build_strip(forecast: WeatherForecast) -> HourlyStrip:
    hours_in_window = sorted(
        (hour for hour in forecast.hours if HOURLY_STRIP_START <= hour.time.time() <= HOURLY_STRIP_END),
        key=lambda hour: hour.time,
    )
    return HourlyStrip(location=forecast.location, slots=[_to_slot(hour) for hour in hours_in_window])


def _to_slot(hour: HourlyWeather) -> HourSlot:
    return HourSlot(
        time=hour.time.time(),
        temperature_c=hour.temperature_c,
        emoji=weather_emoji(hour.condition_code, hour.is_day),
    )
