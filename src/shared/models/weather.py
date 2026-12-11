from datetime import date, datetime, time, timedelta

from pydantic import BaseModel, ConfigDict


class HourlyWeather(BaseModel):
    model_config = ConfigDict(frozen=True)

    time: datetime
    temperature_c: float
    feels_like_c: float
    wind_kph: float
    cloud_percent: int
    chance_of_rain_percent: int
    precipitation_mm: float
    condition: str
    condition_code: int
    is_day: bool


class WeatherAlert(BaseModel):
    model_config = ConfigDict(frozen=True)

    headline: str
    event: str
    severity: str
    description: str


class WeatherForecast(BaseModel):
    model_config = ConfigDict(frozen=True)

    location: str
    day: date
    condition: str
    min_temperature_c: float
    max_temperature_c: float
    chance_of_rain_percent: int
    chance_of_snow_percent: int
    total_precipitation_mm: float
    sunrise: time
    sunset: time
    hours: list[HourlyWeather]
    alerts: list[WeatherAlert]


class HourSlot(BaseModel):
    """One column of the hourly strip."""

    model_config = ConfigDict(frozen=True)

    time: time
    temperature_c: float
    emoji: str


class HourlyStrip(BaseModel):
    """The hours of one location, shown as a sideways-scrolling strip."""

    model_config = ConfigDict(frozen=True)

    location: str
    slots: list[HourSlot]


class Daylight(BaseModel):
    model_config = ConfigDict(frozen=True)

    location: str
    sunrise: time
    sunset: time
    day_length: timedelta
