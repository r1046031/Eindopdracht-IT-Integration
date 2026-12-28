from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

import pytest

from src.fetcher.briefing_builder import BriefingBuilder, BriefingSources
from src.fetcher.clients.cardmarket_client import LOTAD_WATCH
from src.shared.errors import BriefingError, ExternalServiceError
from src.shared.models.api_status import ApiHealth, ApiStatus
from src.shared.models.calendar import CalendarEvent, CalendarLabel
from src.shared.models.card import PriceGuideEntry
from src.shared.models.cat import CatPicture
from src.shared.models.commute import DisturbanceKind, TrainConnection, TrainDisturbance
from src.shared.models.news import NewsItem
from src.shared.models.source import SourceName
from src.shared.models.tcg import TcgSet
from src.shared.models.weather import WeatherAlert, WeatherForecast
from tests.conftest import (
    TEST_DAY,
    local_time,
    make_day_of_hours,
    make_forecast,
    make_school_event,
    make_train,
)

NOW = datetime(2026, 11, 30, 5, 30, tzinfo=timezone.utc)
CAT = CatPicture(url="https://cdn2.thecatapi.com/images/dsc.jpg", width=581, height=720)


@dataclass
class FakeWeather:
    failing_locations: set[str] = field(default_factory=set)
    forecasts: dict[str, WeatherForecast] = field(default_factory=dict)
    requested_locations: list[str] = field(default_factory=list)

    def fetch_forecast(self, location: str, day: date) -> WeatherForecast:
        self.requested_locations.append(location)
        if location in self.failing_locations:
            raise ExternalServiceError(f"weather {location}", "HTTP 503")
        return self.forecasts.get(location, make_forecast(location, make_day_of_hours(feels_like_c=12.0)))


@dataclass
class FakeCalendar:
    label: CalendarLabel
    events: list[CalendarEvent] = field(default_factory=list)
    is_failing: bool = False

    def fetch_events(self, day: date) -> list[CalendarEvent]:
        if self.is_failing:
            raise ExternalServiceError(f"{self.label.value} calendar download", "HTTP 404")
        return self.events


@dataclass
class FakeTrains:
    connections: list[TrainConnection] = field(default_factory=list)
    disturbances: list[TrainDisturbance] = field(default_factory=list)
    is_disturbance_feed_failing: bool = False
    requested_arrivals: list[datetime] = field(default_factory=list)

    def fetch_connections_arriving_by(
        self, origin: str, destination: str, arrive_by: datetime
    ) -> list[TrainConnection]:
        self.requested_arrivals.append(arrive_by)
        return self.connections

    def fetch_disturbances(self) -> list[TrainDisturbance]:
        if self.is_disturbance_feed_failing:
            raise ExternalServiceError("iRail disturbances", "HTTP 503")
        return self.disturbances


@dataclass
class FakeHeadlines:
    items: list[NewsItem] = field(default_factory=list)
    is_failing: bool = False

    def fetch_headlines(self) -> list[NewsItem]:
        if self.is_failing:
            raise ExternalServiceError("Google News", "HTTP 503")
        return self.items


@dataclass
class FakeMealPlanner:
    health: ApiHealth = ApiHealth.LIVE

    def check_status(self) -> ApiStatus:
        return ApiStatus(health=self.health, checked_at=NOW)


@dataclass
class FakeTcgSets:
    sets: list[TcgSet] = field(default_factory=list)
    is_failing: bool = False

    def list_sets(self) -> list[TcgSet]:
        if self.is_failing:
            raise ExternalServiceError("TCGdex", "HTTP 500")
        return self.sets


@dataclass
class FakeSnapshots:
    seen_set_ids: frozenset[str] | None = None
    saved: list[frozenset[str]] = field(default_factory=list)

    def load_seen_set_ids(self) -> frozenset[str] | None:
        return self.seen_set_ids

    def save_seen_set_ids(self, set_ids: frozenset[str]) -> None:
        self.saved.append(set_ids)


@dataclass
class FakePriceGuide:
    lowest_price_eur: float | None = None
    is_failing: bool = False

    def get_price_guide_entry(self, product_id: int) -> PriceGuideEntry | None:
        if self.is_failing:
            raise ExternalServiceError("Cardmarket price guide download", "HTTP 503")
        return PriceGuideEntry(product_id=product_id, lowest_price_eur=self.lowest_price_eur)


@dataclass
class FakeCat:
    is_failing: bool = False

    def fetch_random_picture(self) -> CatPicture:
        if self.is_failing:
            raise ExternalServiceError("Cat picture search", "HTTP 503")
        return CAT


def make_calendars(school=None, extra=None, private=None, failing=()) -> list[FakeCalendar]:
    events = {
        CalendarLabel.SCHOOL: school or [],
        CalendarLabel.SCHOOL_EXTRA: extra or [],
        CalendarLabel.PRIVATE: private or [],
    }
    return [
        FakeCalendar(label=label, events=label_events, is_failing=label in failing)
        for label, label_events in events.items()
    ]


def make_news(title: str, hours_ago: float) -> NewsItem:
    return NewsItem(
        title=title,
        source="HLN",
        link="https://news.example",
        published=NOW - timedelta(hours=hours_ago),
    )


def make_disturbance(title: str) -> TrainDisturbance:
    return TrainDisturbance(
        title=title,
        description="",
        kind=DisturbanceKind.DISTURBANCE,
        published_at=local_time(6),
        link="https://www.belgiantrain.be/en/travel-info/current-traffic",
    )


def make_private_event(hour: int, title: str, location: str = "") -> CalendarEvent:
    start = local_time(hour)
    return CalendarEvent(
        start=start,
        end=start + timedelta(hours=1),
        title=title,
        location=location,
        calendar=CalendarLabel.PRIVATE,
    )


def build(**overrides):
    values = {
        "weather": FakeWeather(),
        "calendars": make_calendars(),
        "trains": FakeTrains(),
        "belgian_news": FakeHeadlines(),
        "tech_news": FakeHeadlines(),
        "theme_park_news": FakeHeadlines(),
        "meal_planner": FakeMealPlanner(),
        "tcg_sets": FakeTcgSets(),
        "set_snapshots": FakeSnapshots(),
        "price_guide": FakePriceGuide(),
        "cat": FakeCat(),
    }
    sources = BriefingSources(**{**values, **overrides})
    return BriefingBuilder(sources, LOTAD_WATCH, clock=lambda: NOW).build(TEST_DAY)


def test_full_briefing_contains_every_section():
    trains = FakeTrains(connections=[make_train(8, 0)])
    calendars = make_calendars(
        school=[make_school_event(8, 45), make_school_event(13, 30, "Networks")],
        private=[make_private_event(19, "Dinner")],
    )

    briefing = build(calendars=calendars, trains=trains)

    assert briefing.forecast.location == "Brugge"
    assert briefing.hourly_strip.location == "Brugge"
    assert len(briefing.hourly_strip.slots) == 15
    assert briefing.school_weather_notices == []
    assert briefing.clothing is not None
    assert briefing.daylight.location == "Brugge"
    assert [event.title for event in briefing.calendar.events] == [
        "IT Integration",
        "Networks",
        "Dinner",
    ]
    assert trains.requested_arrivals == [local_time(8, 15)]
    assert briefing.commute.trains[0].arrival.scheduled_time == local_time(8, 0)
    assert briefing.is_commute_needed
    assert briefing.failures == {}


def test_day_without_school_events_has_no_commute():
    trains = FakeTrains()
    calendars = make_calendars(private=[make_private_event(7, "Gym", location="Brugge")])

    briefing = build(calendars=calendars, trains=trains)

    assert not briefing.is_commute_needed
    assert briefing.commute is None
    assert trains.requested_arrivals == []


def test_school_event_without_location_needs_no_commute():
    calendars = make_calendars(school=[make_school_event(9, location="")])

    briefing = build(calendars=calendars)

    assert not briefing.is_commute_needed
    assert len(briefing.calendar.events) == 1


def test_failing_calendar_keeps_other_calendars_and_weather():
    calendars = make_calendars(
        school=[make_school_event(9)],
        private=[make_private_event(19, "Dinner")],
        failing={CalendarLabel.SCHOOL_EXTRA},
    )

    briefing = build(calendars=calendars)

    assert [event.title for event in briefing.calendar.events] == ["IT Integration", "Dinner"]
    assert briefing.forecast is not None
    assert briefing.failures == {SourceName.SCHOOL_EXTRA_CALENDAR: "HTTP 404 after 1 attempt"}


def test_failing_school_timetable_skips_commute():
    calendars = make_calendars(failing={CalendarLabel.SCHOOL})

    briefing = build(calendars=calendars)

    assert briefing.commute is None
    assert list(briefing.failures) == [SourceName.SCHOOL_CALENDAR]


def test_failing_trains_are_recorded():
    class FailingTrains:
        def fetch_connections_arriving_by(self, origin, destination, arrive_by):
            raise ExternalServiceError("iRail", "HTTP 503")

    calendars = make_calendars(school=[make_school_event(9)])

    briefing = build(calendars=calendars, trains=FailingTrains())

    assert briefing.commute is None
    assert briefing.is_commute_needed
    assert briefing.failures == {SourceName.TRAIN_CONNECTIONS: "HTTP 503 after 1 attempt"}


def test_commute_keeps_only_disturbances_on_the_commute_line():
    trains = FakeTrains(
        connections=[make_train(8, 0)],
        disturbances=[make_disturbance("Signal failure at Kortrijk"), make_disturbance("Gent: delays")],
    )

    briefing = build(calendars=make_calendars(school=[make_school_event(8, 45)]), trains=trains)

    assert [disturbance.title for disturbance in briefing.commute.disturbances] == [
        "Signal failure at Kortrijk"
    ]


def test_failing_disturbance_feed_keeps_commute_plan(caplog):
    trains = FakeTrains(connections=[make_train(8, 0)], is_disturbance_feed_failing=True)

    briefing = build(calendars=make_calendars(school=[make_school_event(8, 45)]), trains=trains)

    assert briefing.commute.trains[0].arrival.scheduled_time == local_time(8, 0)
    assert briefing.commute.disturbances == []
    assert list(briefing.failures) == [SourceName.TRAIN_DISTURBANCES]
    assert "Train disturbances could not be loaded" in caplog.text


def test_failing_home_weather_removes_weather_and_skips_school():
    weather = FakeWeather(failing_locations={"Brugge"})

    briefing = build(weather=weather)

    assert briefing.forecast is None
    assert briefing.hourly_strip is None
    assert briefing.weather_alerts == []
    assert briefing.school_weather_notices == []
    assert briefing.clothing is None
    assert briefing.daylight is None
    assert weather.requested_locations == ["Brugge"]
    assert briefing.failures == {SourceName.HOME_WEATHER: "HTTP 503 after 1 attempt"}


def test_failing_school_weather_only_removes_notices():
    briefing = build(weather=FakeWeather(failing_locations={"Kortrijk"}))

    assert briefing.forecast.location == "Brugge"
    assert briefing.school_weather_notices == []
    assert list(briefing.failures) == [SourceName.SCHOOL_WEATHER]


def test_different_school_weather_adds_notice():
    warm_school = make_forecast("Kortrijk", make_day_of_hours(feels_like_c=16.0))

    briefing = build(weather=FakeWeather(forecasts={"Kortrijk": warm_school}))

    assert briefing.school_weather_notices == ["In Kortrijk it will be 4° warmer (max 16°)."]


def test_home_alerts_are_described():
    alert = WeatherAlert(headline="Kans op wind", event="", severity="Severe", description="")
    home = make_forecast("Brugge", make_day_of_hours()).model_copy(update={"alerts": [alert, alert]})

    briefing = build(weather=FakeWeather(forecasts={"Brugge": home}))

    assert briefing.weather_alerts == ["Code orange: wind"]


def test_news_is_limited_to_last_24_hours_and_top_three():
    headlines = FakeHeadlines(items=[make_news(f"item {number}", number * 6) for number in range(6)])
    tech_headlines = FakeHeadlines(items=[make_news("tech", 1), make_news("old tech", 30)])

    briefing = build(belgian_news=headlines, tech_news=tech_headlines)

    assert [item.title for item in briefing.belgian_news] == ["item 0", "item 1", "item 2"]
    assert [item.title for item in briefing.tech_news] == ["tech"]


def test_failing_belgian_news_only_removes_its_list():
    briefing = build(
        belgian_news=FakeHeadlines(is_failing=True),
        tech_news=FakeHeadlines(items=[make_news("tech", 1)]),
    )

    assert briefing.belgian_news is None
    assert list(briefing.failures) == [SourceName.BELGIAN_NEWS]
    assert len(briefing.tech_news) == 1


def test_failing_tech_news_only_removes_its_list():
    briefing = build(
        belgian_news=FakeHeadlines(items=[make_news("belgian", 1)]),
        tech_news=FakeHeadlines(is_failing=True),
    )

    assert briefing.tech_news is None
    assert list(briefing.failures) == [SourceName.TECH_NEWS]
    assert len(briefing.belgian_news) == 1


def test_theme_park_news_shows_one_recent_editorial_tip():
    tip = make_news("tip", 5).model_copy(update={"is_editorial_tip": True})
    theme_park_headlines = FakeHeadlines(items=[make_news("newest", 1), tip])

    briefing = build(theme_park_news=theme_park_headlines)

    assert [item.title for item in briefing.theme_park_news] == ["tip"]


def test_failing_theme_park_news_only_removes_its_block():
    briefing = build(
        tech_news=FakeHeadlines(items=[make_news("tech", 1)]),
        theme_park_news=FakeHeadlines(is_failing=True),
    )

    assert briefing.theme_park_news is None
    assert list(briefing.failures) == [SourceName.THEME_PARK_NEWS]
    assert len(briefing.tech_news) == 1


def test_set_notices_use_snapshot_and_save_new_one():
    sets = [TcgSet(id="old", name="Old"), TcgSet(id="new", name="New")]
    snapshots = FakeSnapshots(seen_set_ids=frozenset({"old"}))

    briefing = build(tcg_sets=FakeTcgSets(sets=sets), set_snapshots=snapshots)

    assert [notice.tcg_set.id for notice in briefing.set_notices] == ["new"]
    assert snapshots.saved == [frozenset({"old", "new"})]


def test_failing_tcgdex_keeps_snapshot():
    snapshots = FakeSnapshots(seen_set_ids=frozenset({"old"}))

    briefing = build(tcg_sets=FakeTcgSets(is_failing=True), set_snapshots=snapshots)

    assert briefing.set_notices is None
    assert list(briefing.failures) == [SourceName.POKEMON_SETS]
    assert snapshots.saved == []


def test_card_in_stock_is_reported():
    briefing = build(price_guide=FakePriceGuide(lowest_price_eur=17.5))

    assert briefing.card_availability.is_in_stock
    assert briefing.card_availability.lowest_price_eur == 17.5


def test_failing_cardmarket_check_is_not_reported_as_out_of_stock():
    briefing = build(price_guide=FakePriceGuide(is_failing=True))

    assert briefing.card_availability is None
    assert list(briefing.failures) == [SourceName.CARD_PRICES]


@pytest.mark.parametrize("health", list(ApiHealth))
def test_meal_planner_status_never_changes_the_rest_of_the_briefing(health):
    briefing = build(meal_planner=FakeMealPlanner(health))

    assert briefing.meal_planner_status == ApiStatus(health=health, checked_at=NOW)
    assert briefing.failures == {}
    assert briefing.model_copy(update={"meal_planner_status": None}) == build().model_copy(
        update={"meal_planner_status": None}
    )


def test_cat_of_the_day_is_included():
    briefing = build()

    assert briefing.cat_of_the_day == CAT


def test_failing_cat_source_only_removes_the_cat():
    briefing = build(cat=FakeCat(is_failing=True))

    assert briefing.cat_of_the_day is None
    assert briefing.forecast is not None
    assert list(briefing.failures) == [SourceName.CAT_OF_THE_DAY]


def test_unwritable_snapshot_only_removes_the_sets():
    class UnwritableSnapshots(FakeSnapshots):
        def save_seen_set_ids(self, set_ids: frozenset[str]) -> None:
            raise PermissionError("C:/private/path")

    briefing = build(set_snapshots=UnwritableSnapshots())

    assert briefing.failures == {SourceName.POKEMON_SETS: "PermissionError"}


def test_raw_error_text_is_logged_but_never_recorded(caplog):
    class LeakingCat:
        def fetch_random_picture(self) -> CatPicture:
            raise BriefingError("raw response text")

    briefing = build(cat=LeakingCat())

    assert "raw response text" in caplog.text
    assert "raw response text" not in str(briefing.failures)
