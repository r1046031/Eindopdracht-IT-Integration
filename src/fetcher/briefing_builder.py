"""Gather every source into one DailyBriefing; a failing source only removes its section."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Protocol

from src.shared.advice.calendar_merger import find_commute_event, merge_calendar_feeds
from src.shared.advice.card_availability_checker import check_card_availability
from src.shared.advice.clothing_advisor import advise_clothing
from src.shared.advice.commute_planner import calculate_target_arrival, plan_commute
from src.shared.advice.daylight_calculator import calculate_daylight
from src.shared.advice.disturbance_filter import select_commute_disturbances
from src.shared.advice.hourly_strip import build_hourly_strip
from src.shared.advice.location_comparison import compare_with_home
from src.shared.advice.news_selector import select_theme_park_article, select_top_news
from src.shared.advice.rain_advisor import find_rain_periods
from src.shared.advice.set_release_tracker import collect_set_ids, find_set_notices
from src.shared.advice.weather_alerts import describe_alerts
from src.shared.constants.commute import COMMUTE_STATION_NAMES, HOME_STATION, SCHOOL_STATION
from src.shared.constants.weather import HOME_LOCATION, SCHOOL_LOCATION
from src.shared.errors import BriefingError
from src.shared.models.briefing import DailyBriefing
from src.shared.models.calendar import CalendarDay, CalendarEvent, CalendarLabel
from src.shared.models.card import CardAvailability, CardWatch, PriceGuideEntry
from src.shared.models.cat import CatPicture
from src.shared.models.commute import CommutePlan, TrainConnection, TrainDisturbance
from src.shared.models.news import NewsItem
from src.shared.models.tcg import SetReleaseNotice, TcgSet
from src.shared.models.weather import WeatherForecast
from src.shared.set_snapshot_store import SetSnapshotStore

logger = logging.getLogger(__name__)


class WeatherSource(Protocol):
    def fetch_forecast(self, location: str, day: date) -> WeatherForecast: ...


class CalendarSource(Protocol):
    @property
    def label(self) -> CalendarLabel: ...

    def fetch_events(self, day: date) -> list[CalendarEvent]: ...


class TrainSource(Protocol):
    def fetch_connections_arriving_by(
        self, origin: str, destination: str, arrive_by: datetime
    ) -> list[TrainConnection]: ...

    def fetch_disturbances(self) -> list[TrainDisturbance]: ...


class HeadlineSource(Protocol):
    def fetch_headlines(self) -> list[NewsItem]: ...


class TcgSetSource(Protocol):
    def list_sets(self) -> list[TcgSet]: ...


class PriceGuideSource(Protocol):
    def get_price_guide_entry(self, product_id: int) -> PriceGuideEntry | None: ...


class CatSource(Protocol):
    def fetch_random_picture(self) -> CatPicture: ...


@dataclass(frozen=True)
class BriefingSources:
    weather: WeatherSource
    calendars: list[CalendarSource]
    trains: TrainSource
    belgian_news: HeadlineSource
    tech_news: HeadlineSource
    theme_park_news: HeadlineSource
    tcg_sets: TcgSetSource
    set_snapshots: SetSnapshotStore
    price_guide: PriceGuideSource
    cat: CatSource


def current_utc_time() -> datetime:
    return datetime.now(timezone.utc)


class BriefingBuilder:
    def __init__(
        self,
        sources: BriefingSources,
        card_watch: CardWatch,
        clock: Callable[[], datetime] = current_utc_time,
    ) -> None:
        self._sources = sources
        self._card_watch = card_watch
        self._clock = clock

    def build(self, day: date) -> DailyBriefing:
        warnings: list[str] = []
        now = self._clock()
        home_forecast = self._fetch_home_forecast(day, warnings)
        calendar_day = self._fetch_calendar_day(day)
        commute_event = find_commute_event(calendar_day, day)
        return DailyBriefing(
            day=day,
            forecast=home_forecast,
            weather_alerts=describe_alerts(home_forecast.alerts) if home_forecast else [],
            school_weather_notices=(
                self._compare_school_weather(home_forecast, day) if home_forecast else []
            ),
            hourly_strip=build_hourly_strip(home_forecast) if home_forecast else None,
            rain_periods=find_rain_periods(home_forecast) if home_forecast else [],
            clothing=advise_clothing(home_forecast) if home_forecast else None,
            daylight=calculate_daylight(home_forecast) if home_forecast else None,
            calendar=calendar_day,
            is_commute_needed=commute_event is not None,
            commute=self._plan_commute(commute_event, warnings) if commute_event else None,
            belgian_news=self._fetch_news(self._sources.belgian_news, "Belgian news", now),
            tech_news=self._fetch_news(self._sources.tech_news, "Tech news", now),
            theme_park_news=self._fetch_theme_park_news(now),
            set_notices=self._find_set_notices(day),
            card_availability=self._check_card_availability(),
            cat_of_the_day=self._fetch_cat_of_the_day(),
            warnings=warnings,
        )

    def _fetch_home_forecast(self, day: date, warnings: list[str]) -> WeatherForecast | None:
        forecast = self._fetch_forecast(HOME_LOCATION, day)
        if forecast is None:
            warnings.append(f"Weather for {HOME_LOCATION} is unavailable right now.")
        return forecast

    def _compare_school_weather(self, home_forecast: WeatherForecast, day: date) -> list[str]:
        """School weather is only used for notices, so its failure is logged but not shown."""
        school_forecast = self._fetch_forecast(SCHOOL_LOCATION, day)
        return compare_with_home(home_forecast, school_forecast) if school_forecast else []

    def _fetch_forecast(self, location: str, day: date) -> WeatherForecast | None:
        try:
            return self._sources.weather.fetch_forecast(location, day)
        except BriefingError as error:
            _log_failure(f"Weather for {location}", error)
            return None

    def _fetch_calendar_day(self, day: date) -> CalendarDay:
        events_by_calendar: dict[CalendarLabel, list[CalendarEvent]] = {}
        unavailable_calendars: list[CalendarLabel] = []
        for calendar in self._sources.calendars:
            try:
                events_by_calendar[calendar.label] = calendar.fetch_events(day)
            except BriefingError as error:
                _log_failure(f"{calendar.label.value} calendar", error)
                unavailable_calendars.append(calendar.label)
        return merge_calendar_feeds(events_by_calendar, unavailable_calendars)

    def _plan_commute(
        self, first_lesson: CalendarEvent, warnings: list[str]
    ) -> CommutePlan | None:
        try:
            connections = self._sources.trains.fetch_connections_arriving_by(
                HOME_STATION, SCHOOL_STATION, calculate_target_arrival(first_lesson)
            )
        except BriefingError as error:
            _log_failure("Train connections", error)
            warnings.append("Train connections are unavailable right now.")
            return None
        plan = plan_commute(first_lesson, connections)
        return plan.model_copy(update={"disturbances": self._fetch_commute_disturbances()})

    def _fetch_commute_disturbances(self) -> list[TrainDisturbance]:
        """Disturbances only add context to the train plan, so their failure leaves the plan."""
        try:
            disturbances = self._sources.trains.fetch_disturbances()
        except BriefingError as error:
            logger.warning("Train disturbances unavailable: %s", error)
            return []
        return select_commute_disturbances(disturbances, COMMUTE_STATION_NAMES)

    def _fetch_news(
        self, source: HeadlineSource, section_name: str, now: datetime
    ) -> list[NewsItem] | None:
        try:
            return select_top_news(source.fetch_headlines(), now)
        except BriefingError as error:
            _log_failure(section_name, error)
            return None

    def _fetch_theme_park_news(self, now: datetime) -> list[NewsItem] | None:
        try:
            return select_theme_park_article(self._sources.theme_park_news.fetch_headlines(), now)
        except BriefingError as error:
            _log_failure("Theme park news", error)
            return None

    def _find_set_notices(self, day: date) -> list[SetReleaseNotice] | None:
        """The snapshot is only replaced after a successful set list, so no set is missed."""
        try:
            sets = self._sources.tcg_sets.list_sets()
            seen_set_ids = self._sources.set_snapshots.load_seen_set_ids()
            notices = find_set_notices(seen_set_ids, sets, day)
            self._sources.set_snapshots.save_seen_set_ids(collect_set_ids(sets))
        except (BriefingError, OSError) as error:
            _log_failure("Pokémon sets", error)
            return None
        return notices

    def _check_card_availability(self) -> CardAvailability | None:
        """None means the check failed, which the mail must not show as "not in stock"."""
        try:
            entry = self._sources.price_guide.get_price_guide_entry(self._card_watch.product_id)
        except BriefingError as error:
            _log_failure("Cardmarket check", error)
            return None
        return check_card_availability(self._card_watch, entry)

    def _fetch_cat_of_the_day(self) -> CatPicture | None:
        try:
            return self._sources.cat.fetch_random_picture()
        except BriefingError as error:
            _log_failure("Cat of the day", error)
            return None


def _log_failure(section: str, error: Exception) -> None:
    logger.error("%s unavailable: %s", section, error)
