"""Turn the day's weather into what to wear outside and when running."""

from statistics import mean

from src.shared.constants.weather import (
    CLOUDY_THRESHOLD_PERCENT,
    DAYTIME_END,
    DAYTIME_START,
    HEAVY_RAIN_THRESHOLD_MM,
    RAIN_CHANCE_THRESHOLD_PERCENT,
    WINDY_THRESHOLD_KPH,
)
from src.shared.models.advice import ClothingAdvice, OutfitAdvice
from src.shared.models.weather import HourlyWeather, WeatherForecast

SHORTS_ABOVE_C = 15.0
LONG_SLEEVES_FROM_C = 10.0
THERMAL_BELOW_C = 5.0
NO_JACKET_ABOVE_C = 20.0
SUMMER_JACKET_ABOVE_C = 15.0
INTERSEASON_JACKET_FROM_C = 10.0
WINTER_JACKET_BELOW_C = 5.0


def advise_clothing(home: WeatherForecast, forecasts: list[WeatherForecast]) -> ClothingAdvice:
    """Running advice uses the home forecast; outside advice uses the coldest hour anywhere."""
    return ClothingAdvice(
        outside=advise_outside_outfit(_daytime_hours_of(forecasts)),
        running=advise_running_outfit(_daytime_hours_of([home])),
    )


def advise_running_outfit(hours: list[HourlyWeather]) -> OutfitAdvice:
    feels_like_c = round(mean(hour.feels_like_c for hour in hours), 1)
    is_windy = mean(hour.wind_kph for hour in hours) >= WINDY_THRESHOLD_KPH
    is_cloudy = mean(hour.cloud_percent for hour in hours) >= CLOUDY_THRESHOLD_PERCENT
    reason = f"Average daytime feels-like temperature: {feels_like_c} °C"

    if feels_like_c > SHORTS_ABOVE_C:
        return OutfitAdvice(items=["T-shirt", "Shorts"], reason=reason)
    if feels_like_c >= LONG_SLEEVES_FROM_C:
        return _advise_mild_running_outfit(reason, is_windy, is_cloudy)
    if feels_like_c >= THERMAL_BELOW_C:
        return OutfitAdvice(items=["Long pants", "Sweater or long-sleeved shirt"], reason=reason)
    return OutfitAdvice(
        items=[
            "Long pants",
            "Woollen long sweater, or a thermal shirt with a thin sweater",
            "Beanie (optional)",
        ],
        reason=reason,
    )


def advise_outside_outfit(hours: list[HourlyWeather]) -> OutfitAdvice:
    coldest_feels_like_c = min(hour.feels_like_c for hour in hours)
    is_windy = max(hour.wind_kph for hour in hours) >= WINDY_THRESHOLD_KPH
    items = [_choose_jacket(coldest_feels_like_c, is_windy), *_choose_rain_gear(hours)]
    return OutfitAdvice(
        items=items,
        reason=f"Coldest daytime feels-like temperature: {coldest_feels_like_c} °C",
    )


def _advise_mild_running_outfit(reason: str, is_windy: bool, is_cloudy: bool) -> OutfitAdvice:
    items = ["Long pants", "Long-sleeved shirt"]
    if is_windy or is_cloudy:
        items.append("Running sweater")
        reason += " (windy or cloudy, so add a layer)"
    else:
        reason += " (calm and sunny)"
    return OutfitAdvice(items=items, reason=reason)


def _choose_jacket(feels_like_c: float, is_windy: bool) -> str:
    if feels_like_c > NO_JACKET_ABOVE_C:
        return "No jacket needed"
    if feels_like_c > SUMMER_JACKET_ABOVE_C:
        return "Summer jacket (or none)"
    if feels_like_c >= INTERSEASON_JACKET_FROM_C:
        return "Interseason jacket"
    if feels_like_c >= WINTER_JACKET_BELOW_C:
        return "Winter jacket (it is windy)" if is_windy else "Interseason jacket"
    return "Winter jacket, beanie and gloves optional"


def _choose_rain_gear(hours: list[HourlyWeather]) -> list[str]:
    is_rain_likely = any(
        hour.chance_of_rain_percent >= RAIN_CHANCE_THRESHOLD_PERCENT for hour in hours
    )
    if not is_rain_likely:
        return []
    total_precipitation_mm = sum(hour.precipitation_mm for hour in hours)
    if total_precipitation_mm > HEAVY_RAIN_THRESHOLD_MM:
        return ["Rain jacket", "Rain trousers for the bike"]
    return ["Rain jacket"]


def _daytime_hours_of(forecasts: list[WeatherForecast]) -> list[HourlyWeather]:
    return [
        hour
        for forecast in forecasts
        for hour in forecast.hours
        if DAYTIME_START <= hour.time.time() <= DAYTIME_END
    ]
