"""Gather every source into one DailyBriefing; a failing source only marks its own section."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timezone
from functools import partial
from typing import Protocol, TypeVar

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
from src.shared.errors import BriefingError, describe_for_reader
from src.shared.models.api_status import ApiStatus
from src.shared.models.briefing import DailyBriefing
from src.shared.models.calendar import CalendarDay, CalendarEvent, CalendarLabel
from src.shared.models.card import CardAvailability, CardWatch, PriceGuideEntry
from src.shared.models.cat import CatPicture
from src.shared.models.commute import CommutePlan, TrainConnection, TrainDisturbance
from src.shared.models.news import NewsItem
from src.shared.models.source import CALENDAR_SOURCES, SourceName
from src.shared.models.tcg import SetReleaseNotice, TcgSet
from src.shared.models.weather import WeatherForecast
from src.shared.set_snapshot_store import SetSnapshotStore

logger = logging.getLogger(__name__)

Loaded = TypeVar("Loaded")
Failures = dict[SourceName, str]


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


class ApiStatusSource(Protocol):
    def check_status(self) -> ApiStatus: ...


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
    meal_planner: ApiStatusSource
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
        failures: Failures = {}
        now = self._clock()
        home_forecast = self._fetch_forecast(SourceName.HOME_WEATHER, HOME_LOCATION, day, failures)
        calendar_day = self._fetch_calendar_day(day, failures)
        commute_event = find_commute_event(calendar_day, day)
        return DailyBriefing(
            day=day,
            forecast=home_forecast,
            weather_alerts=describe_alerts(home_forecast.alerts) if home_forecast else [],
            school_weather_notices=(
                self._compare_school_weather(home_forecast, day, failures) if home_forecast else []
            ),
            hourly_strip=build_hourly_strip(home_forecast) if home_forecast else None,
            rain_periods=find_rain_periods(home_forecast) if home_forecast else [],
            clothing=advise_clothing(home_forecast) if home_forecast else None,
            daylight=calculate_daylight(home_forecast) if home_forecast else None,
            calendar=calendar_day,
            is_commute_needed=commute_event is not None,
            commute=self._plan_commute(commute_event, failures) if commute_event else None,
            belgian_news=_load_or_record_failure(
                SourceName.BELGIAN_NEWS,
                lambda: select_top_news(self._sources.belgian_news.fetch_headlines(), now),
                failures,
            ),
            tech_news=_load_or_record_failure(
                SourceName.TECH_NEWS,
                lambda: select_top_news(self._sources.tech_news.fetch_headlines(), now),
                failures,
            ),
            theme_park_news=_load_or_record_failure(
                SourceName.THEME_PARK_NEWS,
                lambda: select_theme_park_article(
                    self._sources.theme_park_news.fetch_headlines(), now
                ),
                failures,
            ),
            meal_planner_status=self._sources.meal_planner.check_status(),
            set_notices=_load_or_record_failure(
                SourceName.POKEMON_SETS, lambda: self._find_set_notices(day), failures
            ),
            card_availability=_load_or_record_failure(
                SourceName.CARD_PRICES, self._check_card_availability, failures
            ),
            cat_of_the_day=_load_or_record_failure(
                SourceName.CAT_OF_THE_DAY, self._sources.cat.fetch_random_picture, failures
            ),
            failures=failures,
        )

    def _compare_school_weather(
        self, home_forecast: WeatherForecast, day: date, failures: Failures
    ) -> list[str]:
        school_forecast = self._fetch_forecast(
            SourceName.SCHOOL_WEATHER, SCHOOL_LOCATION, day, failures
        )
        return compare_with_home(home_forecast, school_forecast) if school_forecast else []

    def _fetch_forecast(
        self, source: SourceName, location: str, day: date, failures: Failures
    ) -> WeatherForecast | None:
        return _load_or_record_failure(
            source, lambda: self._sources.weather.fetch_forecast(location, day), failures
        )

    def _fetch_calendar_day(self, day: date, failures: Failures) -> CalendarDay:
        """One failing feed never hides the events of the others."""
        events_by_calendar: dict[CalendarLabel, list[CalendarEvent]] = {}
        for calendar in self._sources.calendars:
            events = _load_or_record_failure(
                CALENDAR_SOURCES[calendar.label], partial(calendar.fetch_events, day), failures
            )
            if events is not None:
                events_by_calendar[calendar.label] = events
        return merge_calendar_feeds(events_by_calendar)

    def _plan_commute(self, first_lesson: CalendarEvent, failures: Failures) -> CommutePlan | None:
        connections = _load_or_record_failure(
            SourceName.TRAIN_CONNECTIONS,
            lambda: self._sources.trains.fetch_connections_arriving_by(
                HOME_STATION, SCHOOL_STATION, calculate_target_arrival(first_lesson)
            ),
            failures,
        )
        if connections is None:
            return None
        plan = plan_commute(first_lesson, connections)
        return plan.model_copy(update={"disturbances": self._fetch_commute_disturbances(failures)})

    def _fetch_commute_disturbances(self, failures: Failures) -> list[TrainDisturbance]:
        """Disturbances only add context to the train plan, so their failure leaves the plan."""
        disturbances = _load_or_record_failure(
            SourceName.TRAIN_DISTURBANCES, self._sources.trains.fetch_disturbances, failures
        )
        return select_commute_disturbances(disturbances or [], COMMUTE_STATION_NAMES)

    def _find_set_notices(self, day: date) -> list[SetReleaseNotice]:
        """The snapshot is only replaced after a successful set list, so no set is missed."""
        sets = self._sources.tcg_sets.list_sets()
        seen_set_ids = self._sources.set_snapshots.load_seen_set_ids()
        notices = find_set_notices(seen_set_ids, sets, day)
        self._sources.set_snapshots.save_seen_set_ids(collect_set_ids(sets))
        return notices

    def _check_card_availability(self) -> CardAvailability:
        entry = self._sources.price_guide.get_price_guide_entry(self._card_watch.product_id)
        return check_card_availability(self._card_watch, entry)


def _load_or_record_failure(
    source: SourceName, load: Callable[[], Loaded], failures: Failures
) -> Loaded | None:
    """None means the source failed; the mail then shows the reason recorded in failures."""
    try:
        return load()
    except (BriefingError, OSError) as error:
        logger.error("%s could not be loaded: %s", source.value, error)
        failures[source] = describe_for_reader(error)
        return None
