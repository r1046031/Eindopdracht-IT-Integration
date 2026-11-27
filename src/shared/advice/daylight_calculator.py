"""Work out how much daylight a forecast day has."""

from datetime import datetime, timedelta

from src.shared.models.weather import Daylight, WeatherForecast


def calculate_daylight(forecast: WeatherForecast) -> Daylight:
    return Daylight(
        location=forecast.location,
        sunrise=forecast.sunrise,
        sunset=forecast.sunset,
        day_length=_time_between(forecast),
    )


def _time_between(forecast: WeatherForecast) -> timedelta:
    sunrise = datetime.combine(forecast.day, forecast.sunrise)
    sunset = datetime.combine(forecast.day, forecast.sunset)
    return max(sunset - sunrise, timedelta(0))
