from datetime import time

import httpx
import pytest

from src.fetcher.clients.weather_client import (
    WeatherClient,
    WeatherClientSettings,
    parse_clock_time,
)
from src.shared.errors import ExternalServiceError, PayloadValidationError
from tests.conftest import TEST_DAY, create_http_client, local_time, read_fixture


def create_weather_client(handler, retry_policy) -> WeatherClient:
    settings = WeatherClientSettings(api_key="test-key", retry_policy=retry_policy)
    return WeatherClient(create_http_client(handler), settings)


def test_fetch_forecast_maps_day_hours_and_alerts(no_wait_retry_policy):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=read_fixture("weatherapi_forecast.json"))

    forecast = create_weather_client(handler, no_wait_retry_policy).fetch_forecast(
        "Brugge", TEST_DAY
    )

    assert requests[0].url.path == "/v1/forecast.json"
    assert requests[0].url.params["q"] == "Brugge"
    assert requests[0].url.params["dt"] == "2026-11-30"
    assert forecast.location == "Brugge"
    assert forecast.min_temperature_c == 3.1
    assert forecast.chance_of_rain_percent == 75
    assert forecast.chance_of_snow_percent == 10
    assert forecast.hours[1].time == local_time(15)
    assert forecast.hours[1].feels_like_c == 7.2
    assert forecast.hours[1].condition_code == 1183
    assert forecast.hours[1].is_day is True
    assert forecast.hours[0].is_day is False
    assert forecast.alerts[0].headline == "Yellow wind warning"
    assert forecast.alerts[0].event == "Moderate wind warning"


def test_fetch_forecast_retries_server_errors(no_wait_retry_policy):
    responses = iter(
        [httpx.Response(503), httpx.Response(200, content=read_fixture("weatherapi_forecast.json"))]
    )

    forecast = create_weather_client(lambda _request: next(responses), no_wait_retry_policy).fetch_forecast(
        "Brugge", TEST_DAY
    )

    assert forecast.max_temperature_c == 9.4


def test_fetch_forecast_does_not_retry_client_errors(no_wait_retry_policy):
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(401)

    with pytest.raises(ExternalServiceError, match="HTTP 401"):
        create_weather_client(handler, no_wait_retry_policy).fetch_forecast("Brugge", TEST_DAY)
    assert len(calls) == 1


def test_fetch_forecast_gives_up_after_repeated_timeouts(no_wait_retry_policy):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timed out", request=request)

    with pytest.raises(ExternalServiceError, match="3 attempt"):
        create_weather_client(handler, no_wait_retry_policy).fetch_forecast("Brugge", TEST_DAY)


def test_fetch_forecast_rejects_unexpected_payload(no_wait_retry_policy):
    client = create_weather_client(
        lambda _request: httpx.Response(200, json={"unexpected": True}), no_wait_retry_policy
    )

    with pytest.raises(PayloadValidationError):
        client.fetch_forecast("Brugge", TEST_DAY)


def test_api_key_is_not_in_error_message(no_wait_retry_policy):
    client = create_weather_client(lambda _request: httpx.Response(403), no_wait_retry_policy)

    with pytest.raises(ExternalServiceError) as error:
        client.fetch_forecast("Brugge", TEST_DAY)
    assert "test-key" not in str(error.value)


def test_fetch_forecast_reads_sunrise_and_sunset_in_24_hour_time(no_wait_retry_policy):
    client = create_weather_client(
        lambda _request: httpx.Response(200, content=read_fixture("weatherapi_forecast.json")),
        no_wait_retry_policy,
    )

    forecast = client.fetch_forecast("Brugge", TEST_DAY)

    assert (forecast.sunrise, forecast.sunset) == (time(8, 24), time(16, 41))


@pytest.mark.parametrize(
    ("clock_time", "expected"),
    [
        ("07:42 AM", time(7, 42)),
        ("04:41 PM", time(16, 41)),
        ("12:05 AM", time(0, 5)),
        ("12:30 PM", time(12, 30)),
    ],
)
def test_parse_clock_time_converts_to_24_hours(clock_time, expected):
    assert parse_clock_time(clock_time) == expected


def test_fetch_forecast_rejects_unreadable_sunrise(no_wait_retry_policy):
    payload = read_fixture("weatherapi_forecast.json").replace(b"08:24 AM", b"No sunrise")
    client = create_weather_client(
        lambda _request: httpx.Response(200, content=payload), no_wait_retry_policy
    )

    with pytest.raises(PayloadValidationError, match="unreadable time"):
        client.fetch_forecast("Brugge", TEST_DAY)
