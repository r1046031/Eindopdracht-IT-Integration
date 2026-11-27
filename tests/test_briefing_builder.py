from dataclasses import dataclass, field
from datetime import date, datetime

from src.fetcher.briefing_builder import BriefingBuilder, BriefingSources
from src.shared.errors import ExternalServiceError
from src.shared.models.commute import TrainConnection
from src.shared.models.schedule import Lesson
from src.shared.models.weather import WeatherForecast
from tests.conftest import (
    TEST_DAY,
    local_time,
    make_day_of_hours,
    make_forecast,
    make_lesson,
    make_train,
)


@dataclass
class FakeWeather:
    failing_locations: set[str] = field(default_factory=set)

    def fetch_forecast(self, location: str, day: date) -> WeatherForecast:
        if location in self.failing_locations:
            raise ExternalServiceError(f"weather {location}", "HTTP 503")
        return make_forecast(location, make_day_of_hours(feels_like_c=12.0))


@dataclass
class FakeSchedule:
    lessons: list[Lesson] = field(default_factory=list)
    is_failing: bool = False

    def fetch_lessons(self, day: date) -> list[Lesson]:
        if self.is_failing:
            raise ExternalServiceError("schedule", "HTTP 404")
        return self.lessons


@dataclass
class FakeTrains:
    connections: list[TrainConnection] = field(default_factory=list)
    requested_arrivals: list[datetime] = field(default_factory=list)

    def fetch_connections_arriving_by(
        self, origin: str, destination: str, arrive_by: datetime
    ) -> list[TrainConnection]:
        self.requested_arrivals.append(arrive_by)
        return self.connections


def build(weather=None, schedule=None, trains=None):
    sources = BriefingSources(
        weather=weather or FakeWeather(),
        schedule=schedule or FakeSchedule(),
        trains=trains or FakeTrains(),
    )
    return BriefingBuilder(sources).build(TEST_DAY)


def test_full_briefing_contains_every_section():
    trains = FakeTrains(connections=[make_train(8, 0)])
    schedule = FakeSchedule(lessons=[make_lesson(8, 45), make_lesson(13, 30, "Networks")])

    briefing = build(schedule=schedule, trains=trains)

    assert [forecast.location for forecast in briefing.forecasts] == ["Brugge", "Kortrijk"]
    assert briefing.clothing is not None
    assert len(briefing.lessons) == 2
    assert trains.requested_arrivals == [local_time(8, 15)]
    assert briefing.commute.trains[0].arrival.scheduled_time == local_time(8, 0)
    assert briefing.warnings == []


def test_day_without_classes_has_no_commute():
    trains = FakeTrains()

    briefing = build(trains=trains)

    assert briefing.lessons == []
    assert briefing.commute is None
    assert trains.requested_arrivals == []


def test_failing_schedule_keeps_weather_and_adds_warning():
    briefing = build(schedule=FakeSchedule(is_failing=True))

    assert briefing.lessons is None
    assert briefing.commute is None
    assert len(briefing.forecasts) == 2
    assert briefing.warnings == ["Schedule is unavailable right now."]


def test_failing_home_weather_falls_back_to_school_forecast():
    briefing = build(weather=FakeWeather(failing_locations={"Brugge"}))

    assert [forecast.location for forecast in briefing.forecasts] == ["Kortrijk"]
    assert briefing.clothing is not None
    assert briefing.warnings == ["Weather for Brugge is unavailable right now."]


def test_all_weather_failing_removes_clothing_advice():
    briefing = build(weather=FakeWeather(failing_locations={"Brugge", "Kortrijk"}))

    assert briefing.forecasts == []
    assert briefing.clothing is None
