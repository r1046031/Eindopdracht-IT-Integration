"""Find the daytime hours in which rain is likely."""

from datetime import timedelta

from src.shared.constants.weather import DAYTIME_END, DAYTIME_START, RAIN_CHANCE_THRESHOLD_PERCENT
from src.shared.models.advice import RainPeriod
from src.shared.models.weather import HourlyWeather, WeatherForecast

ONE_HOUR = timedelta(hours=1)


def find_rain_periods(forecast: WeatherForecast) -> list[RainPeriod]:
    """Group consecutive rainy daytime hours into periods, e.g. 14:00–17:00."""
    periods: list[RainPeriod] = []
    for hour in forecast.hours:
        if not _is_rainy_daytime_hour(hour):
            continue
        hour_end = hour.time + ONE_HOUR
        if periods and periods[-1].end == hour.time:
            previous = periods.pop()
            periods.append(
                previous.model_copy(
                    update={
                        "end": hour_end,
                        "max_chance_percent": max(
                            previous.max_chance_percent, hour.chance_of_rain_percent
                        ),
                    }
                )
            )
        else:
            periods.append(
                RainPeriod(
                    location=forecast.location,
                    start=hour.time,
                    end=hour_end,
                    max_chance_percent=hour.chance_of_rain_percent,
                )
            )
    return periods


def _is_rainy_daytime_hour(hour: HourlyWeather) -> bool:
    is_daytime = DAYTIME_START <= hour.time.time() <= DAYTIME_END
    return is_daytime and hour.chance_of_rain_percent >= RAIN_CHANCE_THRESHOLD_PERCENT
