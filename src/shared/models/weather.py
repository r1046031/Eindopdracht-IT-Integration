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
    total_precipitation_mm: float
    sunrise: time
    sunset: time
    hours: list[HourlyWeather]
    alerts: list[WeatherAlert]


class HourlyTemperature(BaseModel):
    """One row of the hourly table: the temperature per location at one hour."""

    model_config = ConfigDict(frozen=True)

    time: time
    temperatures_c: dict[str, float]


class Daylight(BaseModel):
    model_config = ConfigDict(frozen=True)

    location: str
    sunrise: time
    sunset: time
    day_length: timedelta
