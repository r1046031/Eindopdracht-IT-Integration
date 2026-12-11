from collections.abc import Callable
from datetime import date, datetime, time, timedelta
from pathlib import Path

import httpx
import pytest

from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.http_retry import RetryPolicy
from src.shared.models.calendar import CalendarEvent, CalendarLabel
from src.shared.models.commute import TrainConnection, TrainStop
from src.shared.models.weather import HourlyWeather, WeatherForecast

FIXTURES_DIRECTORY = Path(__file__).parent / "fixtures"
TEST_DAY = date(2026, 11, 30)

Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture
def no_wait_retry_policy() -> RetryPolicy:
    return RetryPolicy(max_attempts=3, base_delay_seconds=0, sleep=lambda _seconds: None)


def create_http_client(handler: Handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def read_fixture(name: str) -> bytes:
    return (FIXTURES_DIRECTORY / name).read_bytes()


def local_time(hour: int, minute: int = 0, day: date = TEST_DAY) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=LOCAL_TIMEZONE)


def make_hour(
    hour: int,
    feels_like_c: float = 12.0,
    wind_kph: float = 5.0,
    cloud_percent: int = 10,
    chance_of_rain_percent: int = 0,
    precipitation_mm: float = 0.0,
) -> HourlyWeather:
    return HourlyWeather(
        time=local_time(hour),
        temperature_c=feels_like_c,
        feels_like_c=feels_like_c,
        wind_kph=wind_kph,
        cloud_percent=cloud_percent,
        chance_of_rain_percent=chance_of_rain_percent,
        precipitation_mm=precipitation_mm,
        condition="Sunny",
        condition_code=1000,
        is_day=True,
    )


def make_day_of_hours(**hour_values: float) -> list[HourlyWeather]:
    return [make_hour(hour, **hour_values) for hour in range(24)]


def make_forecast(location: str, hours: list[HourlyWeather]) -> WeatherForecast:
    return WeatherForecast(
        location=location,
        day=TEST_DAY,
        condition="Sunny",
        min_temperature_c=min(hour.temperature_c for hour in hours),
        max_temperature_c=max(hour.temperature_c for hour in hours),
        chance_of_rain_percent=max(hour.chance_of_rain_percent for hour in hours),
        chance_of_snow_percent=0,
        total_precipitation_mm=sum(hour.precipitation_mm for hour in hours),
        sunrise=time(8, 24),
        sunset=time(16, 41),
        hours=hours,
        alerts=[],
    )


def make_school_event(
    hour: int, minute: int = 0, title: str = "IT Integration", location: str = "A.101"
) -> CalendarEvent:
    start = local_time(hour, minute)
    return CalendarEvent(
        start=start,
        end=start + timedelta(hours=2),
        title=title,
        location=location,
        calendar=CalendarLabel.SCHOOL,
    )


def make_train(
    arrival_hour: int,
    arrival_minute: int,
    delay_minutes: int = 0,
    is_canceled: bool = False,
    travel_minutes: int = 36,
    transfers: int = 0,
) -> TrainConnection:
    arrival_time = local_time(arrival_hour, arrival_minute)
    delay = timedelta(minutes=delay_minutes)
    return TrainConnection(
        departure=TrainStop(
            station="Brugge",
            scheduled_time=arrival_time - timedelta(minutes=travel_minutes),
            delay=delay,
            platform="5",
            is_canceled=is_canceled,
        ),
        arrival=TrainStop(
            station="Kortrijk", scheduled_time=arrival_time, delay=delay, is_canceled=is_canceled
        ),
        train_name=f"IC {arrival_hour}{arrival_minute:02d}",
        transfers=transfers,
    )
