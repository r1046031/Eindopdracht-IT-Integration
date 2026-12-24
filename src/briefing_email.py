"""Make the briefing mail: gather every source and format it.

When the briefing cannot be made, the result is the fallback e-mail instead.
"""

import logging
from datetime import date
from pathlib import Path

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
from src.fetcher.clients.nmbs_client import NmbsClient, NmbsClientSettings
from src.fetcher.clients.tcgdex_client import TcgdexClient, TcgdexClientSettings
from src.fetcher.clients.tweakers_client import TweakersClient, TweakersClientSettings
from src.fetcher.clients.weather_client import WeatherClient, WeatherClientSettings
from src.sender.formatters.fallback_email_formatter import FallbackEmailFormatter
from src.sender.formatters.html_email_formatter import HtmlEmailFormatter
from src.shared.errors import describe_for_reader
from src.shared.log_setup import hide_secrets_in_logs
from src.shared.models.briefing import DailyBriefing
from src.shared.models.calendar import CalendarLabel
from src.shared.models.email import EmailContent
from src.shared.models.message import BriefingFailure, BriefingStep
from src.shared.set_snapshot_store import JsonFileSetSnapshotStore
from src.shared.settings import Settings

logger = logging.getLogger(__name__)

SET_SNAPSHOT_PATH = Path("output") / "state" / "tcg_sets.json"
USER_AGENT = "daily-briefing/0.1 (school project)"
HTTP_TIMEOUT = httpx.Timeout(10.0, connect=5.0)


def make_email(day: date) -> EmailContent:
    """The briefing mail, or the fallback e-mail when any step fails unexpectedly."""
    current_step = BriefingStep.READING_SETTINGS
    try:
        settings = Settings.from_environment()
        hide_secrets_in_logs(settings.list_secrets())
        current_step = BriefingStep.GATHERING_DATA
        briefing = _gather_briefing(settings, day)
        current_step = BriefingStep.CREATING_EMAIL
        return HtmlEmailFormatter().format(briefing)
    except Exception as error:
        logger.exception("The briefing failed while %s", current_step.value)
        failure = BriefingFailure(step=current_step, reason=describe_for_reader(error))
        return FallbackEmailFormatter().format(day, failure)


def _gather_briefing(settings: Settings, day: date) -> DailyBriefing:
    with httpx.Client(
        timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}, follow_redirects=True
    ) as http_client:
        return BriefingBuilder(_create_sources(http_client, settings), LOTAD_WATCH).build(day)


def _create_sources(http_client: httpx.Client, settings: Settings) -> BriefingSources:
    return BriefingSources(
        weather=WeatherClient(http_client, WeatherClientSettings(api_key=settings.weatherapi_key)),
        calendars=_create_calendar_clients(http_client, settings),
        trains=NmbsClient(http_client, NmbsClientSettings()),
        belgian_news=GoogleNewsClient(http_client, GoogleNewsClientSettings()),
        tech_news=TweakersClient(http_client, TweakersClientSettings()),
        theme_park_news=LooopingsClient(http_client, LooopingsClientSettings()),
        tcg_sets=TcgdexClient(http_client, TcgdexClientSettings()),
        set_snapshots=JsonFileSetSnapshotStore(SET_SNAPSHOT_PATH),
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
