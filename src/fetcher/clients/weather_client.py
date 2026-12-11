"""WeatherAPI adapter: returns one day's forecast for a location."""

from dataclasses import dataclass, field
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import httpx
from pydantic import BaseModel, Field, ValidationError

from src.shared.errors import PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.weather import HourlyWeather, WeatherAlert, WeatherForecast

WEATHERAPI_BASE_URL = "https://api.weatherapi.com/v1"
WEATHERAPI_TIME_FORMAT = "%Y-%m-%d %H:%M"
WEATHERAPI_CLOCK_FORMAT = "%I:%M %p"


@dataclass(frozen=True)
class WeatherClientSettings:
    api_key: str = field(repr=False)
    base_url: str = WEATHERAPI_BASE_URL
    retry_policy: RetryPolicy = RetryPolicy()


class WeatherClient:
    def __init__(self, http_client: httpx.Client, settings: WeatherClientSettings) -> None:
        self._http_client = http_client
        self._settings = settings

    def fetch_forecast(self, location: str, day: date) -> WeatherForecast:
        operation = f"WeatherAPI forecast for {location}"
        response = send_with_retry(
            lambda: self._http_client.get(
                f"{self._settings.base_url}/forecast.json",
                params={
                    "key": self._settings.api_key,
                    "q": location,
                    "dt": day.isoformat(),
                    "days": 1,
                    "alerts": "yes",
                    "aqi": "no",
                },
            ),
            operation,
            self._settings.retry_policy,
        )
        try:
            payload = _ForecastResponse.model_validate_json(response.content)
            return _to_forecast(location, payload)
        except ValidationError as error:
            raise PayloadValidationError(operation, str(error)) from error
        except ValueError as error:
            raise PayloadValidationError(operation, f"unreadable time value: {error}") from error


class _Condition(BaseModel):
    text: str
    code: int


class _Hour(BaseModel):
    time: str
    temp_c: float
    feelslike_c: float
    wind_kph: float
    cloud: int
    chance_of_rain: int
    precip_mm: float
    is_day: bool
    condition: _Condition


class _Day(BaseModel):
    mintemp_c: float
    maxtemp_c: float
    daily_chance_of_rain: int
    daily_chance_of_snow: int
    totalprecip_mm: float
    condition: _Condition


class _Astro(BaseModel):
    sunrise: str
    sunset: str


class _ForecastDay(BaseModel):
    date: date
    day: _Day
    astro: _Astro
    hour: list[_Hour] = Field(min_length=1)


class _Forecast(BaseModel):
    forecastday: list[_ForecastDay] = Field(min_length=1)


class _Location(BaseModel):
    tz_id: str


class _Alert(BaseModel):
    headline: str = ""
    event: str = ""
    severity: str = ""
    desc: str = ""


class _Alerts(BaseModel):
    alert: list[_Alert] = []


class _ForecastResponse(BaseModel):
    location: _Location
    forecast: _Forecast
    alerts: _Alerts = _Alerts()


def _to_forecast(location: str, payload: _ForecastResponse) -> WeatherForecast:
    timezone = ZoneInfo(payload.location.tz_id)
    forecast_day = payload.forecast.forecastday[0]
    return WeatherForecast(
        location=location,
        day=forecast_day.date,
        condition=forecast_day.day.condition.text,
        min_temperature_c=forecast_day.day.mintemp_c,
        max_temperature_c=forecast_day.day.maxtemp_c,
        chance_of_rain_percent=forecast_day.day.daily_chance_of_rain,
        chance_of_snow_percent=forecast_day.day.daily_chance_of_snow,
        total_precipitation_mm=forecast_day.day.totalprecip_mm,
        sunrise=parse_clock_time(forecast_day.astro.sunrise),
        sunset=parse_clock_time(forecast_day.astro.sunset),
        hours=[_to_hourly_weather(hour, timezone) for hour in forecast_day.hour],
        alerts=[
            WeatherAlert(
                headline=alert.headline,
                event=alert.event,
                severity=alert.severity,
                description=alert.desc,
            )
            for alert in payload.alerts.alert
        ],
    )


def parse_clock_time(clock_time: str) -> time:
    """Turn WeatherAPI's 12-hour "07:42 AM" into a 24-hour time."""
    return datetime.strptime(clock_time.strip(), WEATHERAPI_CLOCK_FORMAT).time()


def _to_hourly_weather(hour: _Hour, timezone: ZoneInfo) -> HourlyWeather:
    return HourlyWeather(
        time=datetime.strptime(hour.time, WEATHERAPI_TIME_FORMAT).replace(tzinfo=timezone),
        temperature_c=hour.temp_c,
        feels_like_c=hour.feelslike_c,
        wind_kph=hour.wind_kph,
        cloud_percent=hour.cloud,
        chance_of_rain_percent=hour.chance_of_rain,
        precipitation_mm=hour.precip_mm,
        condition=hour.condition.text,
        condition_code=hour.condition.code,
        is_day=hour.is_day,
    )
