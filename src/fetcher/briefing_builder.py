"""Gather every source into one DailyBriefing; a failing source only removes its section."""

import logging
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from src.shared.advice.clothing_advisor import advise_clothing
from src.shared.advice.commute_planner import calculate_target_arrival, plan_commute
from src.shared.advice.rain_advisor import find_rain_periods
from src.shared.constants.commute import HOME_STATION, SCHOOL_STATION
from src.shared.constants.weather import HOME_LOCATION, SCHOOL_LOCATION
from src.shared.errors import BriefingError
from src.shared.models.briefing import DailyBriefing
from src.shared.models.commute import CommutePlan, TrainConnection
from src.shared.models.schedule import Lesson
from src.shared.models.weather import WeatherForecast

logger = logging.getLogger(__name__)


class WeatherSource(Protocol):
    def fetch_forecast(self, location: str, day: date) -> WeatherForecast: ...


class ScheduleSource(Protocol):
    def fetch_lessons(self, day: date) -> list[Lesson]: ...


class TrainSource(Protocol):
    def fetch_connections_arriving_by(
        self, origin: str, destination: str, arrive_by: datetime
    ) -> list[TrainConnection]: ...


@dataclass(frozen=True)
class BriefingSources:
    weather: WeatherSource
    schedule: ScheduleSource
    trains: TrainSource


class BriefingBuilder:
    def __init__(self, sources: BriefingSources) -> None:
        self._sources = sources

    def build(self, day: date) -> DailyBriefing:
        warnings: list[str] = []
        forecasts = self._fetch_forecasts(day, warnings)
        lessons = self._fetch_lessons(day, warnings)
        return DailyBriefing(
            day=day,
            forecasts=forecasts,
            rain_periods=[period for forecast in forecasts for period in find_rain_periods(forecast)],
            clothing=advise_clothing(forecasts[0], forecasts) if forecasts else None,
            lessons=lessons,
            commute=self._plan_commute(lessons, warnings) if lessons else None,
            warnings=warnings,
        )

    def _fetch_forecasts(self, day: date, warnings: list[str]) -> list[WeatherForecast]:
        """Home comes first: running advice uses the first forecast, so school is the fallback."""
        forecasts = []
        for location in (HOME_LOCATION, SCHOOL_LOCATION):
            try:
                forecasts.append(self._sources.weather.fetch_forecast(location, day))
            except BriefingError as error:
                _record_failure(warnings, f"Weather for {location}", error)
        return forecasts

    def _fetch_lessons(self, day: date, warnings: list[str]) -> list[Lesson] | None:
        try:
            return self._sources.schedule.fetch_lessons(day)
        except BriefingError as error:
            _record_failure(warnings, "Schedule", error)
            return None

    def _plan_commute(self, lessons: list[Lesson], warnings: list[str]) -> CommutePlan | None:
        first_lesson = lessons[0]
        try:
            connections = self._sources.trains.fetch_connections_arriving_by(
                HOME_STATION, SCHOOL_STATION, calculate_target_arrival(first_lesson)
            )
        except BriefingError as error:
            _record_failure(warnings, "Train connections", error)
            return None
        return plan_commute(first_lesson, connections)


def _record_failure(warnings: list[str], section: str, error: BriefingError) -> None:
    logger.error("%s unavailable: %s", section, error)
    warnings.append(f"{section} is unavailable right now.")
