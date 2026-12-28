"""Connect the briefing builder to the real sources."""

from datetime import date

import httpx

from src.fetcher.briefing_builder import BriefingBuilder, BriefingSources
from src.fetcher.clients.calendar_client import CalendarClient, CalendarClientSettings
from src.fetcher.clients.cardmarket_client import (
    LOTAD_WATCH,
    CardmarketClient,
    CardmarketClientSettings,
)
from src.fetcher.clients.cat_client import CatClient, CatClientSettings
from src.fetcher.clients.google_news_client import GoogleNewsClient, GoogleNewsClientSettings
from src.fetcher.clients.looopings_client import LooopingsClient, LooopingsClientSettings
from src.fetcher.clients.meal_planner_client import MealPlannerClient, MealPlannerClientSettings
from src.fetcher.clients.nmbs_client import NmbsClient, NmbsClientSettings
from src.fetcher.clients.tcgdex_client import TcgdexClient, TcgdexClientSettings
from src.fetcher.clients.tweakers_client import TweakersClient, TweakersClientSettings
from src.fetcher.clients.weather_client import WeatherClient, WeatherClientSettings
from src.shared.models.briefing import DailyBriefing
from src.shared.models.calendar import CalendarLabel
from src.shared.set_snapshot_store import SetSnapshotStore
from src.shared.settings import Settings

USER_AGENT = "daily-briefing/0.1 (school project)"
HTTP_TIMEOUT = httpx.Timeout(10.0, connect=5.0)


def gather_briefing(
    settings: Settings, day: date, set_snapshots: SetSnapshotStore
) -> DailyBriefing:
    with httpx.Client(
        timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}, follow_redirects=True
    ) as http_client:
        sources = _create_sources(http_client, settings, set_snapshots)
        return BriefingBuilder(sources, LOTAD_WATCH).build(day)


def _create_sources(
    http_client: httpx.Client, settings: Settings, set_snapshots: SetSnapshotStore
) -> BriefingSources:
    return BriefingSources(
        weather=WeatherClient(http_client, WeatherClientSettings(api_key=settings.weatherapi_key)),
        calendars=_create_calendar_clients(http_client, settings),
        trains=NmbsClient(http_client, NmbsClientSettings()),
        belgian_news=GoogleNewsClient(http_client, GoogleNewsClientSettings()),
        tech_news=TweakersClient(http_client, TweakersClientSettings()),
        theme_park_news=LooopingsClient(http_client, LooopingsClientSettings()),
        meal_planner=MealPlannerClient(http_client, MealPlannerClientSettings()),
        tcg_sets=TcgdexClient(http_client, TcgdexClientSettings()),
        set_snapshots=set_snapshots,
        price_guide=CardmarketClient(http_client, CardmarketClientSettings()),
        cat=CatClient(http_client, CatClientSettings()),
    )


def _create_calendar_clients(http_client: httpx.Client, settings: Settings) -> list[CalendarClient]:
    """The school timetable comes first, so its copy wins when an event appears twice."""
    feeds = [
        (settings.schedule_ics_url, CalendarLabel.SCHOOL),
        (settings.school_extra_calendar_url, CalendarLabel.SCHOOL_EXTRA),
        (settings.private_calendar_url, CalendarLabel.PRIVATE),
    ]
    return [
        CalendarClient(http_client, CalendarClientSettings(ics_url=ics_url, label=label))
        for ics_url, label in feeds
    ]
