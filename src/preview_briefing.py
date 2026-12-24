"""Build today's briefing and write it to an HTML file for previewing.

When the briefing cannot be made, the file holds the fallback e-mail instead.

Usage: python -m src.preview_briefing [--date YYYY-MM-DD]
"""

import argparse
import base64
import logging
from datetime import date, datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv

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
from src.sender.formatters.fallback_email_formatter import BriefingStep, FallbackEmailFormatter
from src.sender.formatters.html_email_formatter import HtmlEmailFormatter
from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.models.briefing import DailyBriefing
from src.shared.models.calendar import CalendarLabel
from src.shared.models.email import EmailContent
from src.shared.redacting_formatter import RedactingFormatter
from src.shared.set_snapshot_store import JsonFileSetSnapshotStore
from src.shared.settings import Settings

logger = logging.getLogger(__name__)

LOG_FORMAT = "%(levelname)s %(name)s: %(message)s"
OUTPUT_DIRECTORY = Path("output")
SET_SNAPSHOT_PATH = OUTPUT_DIRECTORY / "state" / "tcg_sets.json"
USER_AGENT = "daily-briefing/0.1 (school project)"
HTTP_TIMEOUT = httpx.Timeout(10.0, connect=5.0)


def main() -> None:
    _configure_logging()
    day = _parse_day()
    load_dotenv()
    output_path = _write_html(embed_images(make_email(day)), day)
    print(f"Briefing written to {output_path.resolve()}")


def make_email(day: date) -> EmailContent:
    """The briefing mail, or the fallback e-mail when any step fails unexpectedly."""
    current_step = BriefingStep.READING_SETTINGS
    try:
        settings = Settings.from_environment()
        _hide_secrets_in_logs(settings.list_secrets())
        current_step = BriefingStep.GATHERING_DATA
        briefing = _gather_briefing(settings, day)
        current_step = BriefingStep.CREATING_EMAIL
        return HtmlEmailFormatter().format(briefing)
    except Exception as error:
        logger.exception("The briefing failed while %s", current_step.value)
        return FallbackEmailFormatter().format(day, error, current_step)


def embed_images(email: EmailContent) -> str:
    """The mail's HTML with its images inside, so the preview file works on its own."""
    html = email.html
    for image in email.inline_images:
        encoded = base64.b64encode(image.data).decode("ascii")
        html = html.replace(f"cid:{image.content_id}", f"data:{image.media_type};base64,{encoded}")
    return html


def _gather_briefing(settings: Settings, day: date) -> DailyBriefing:
    with httpx.Client(
        timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}, follow_redirects=True
    ) as http_client:
        return BriefingBuilder(_create_sources(http_client, settings), LOTAD_WATCH).build(day)


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
    # httpx logs full request URLs at INFO level, and those carry the API key and calendar links.
    logging.getLogger("httpx").setLevel(logging.WARNING)


def _hide_secrets_in_logs(secrets: list[str]) -> None:
    for handler in logging.getLogger().handlers:
        handler.setFormatter(RedactingFormatter(LOG_FORMAT, secrets))


def _parse_day() -> date:
    parser = argparse.ArgumentParser(description="Write the daily briefing to an HTML file.")
    parser.add_argument("--date", type=date.fromisoformat, help="day to build (default: today)")
    arguments = parser.parse_args()
    return arguments.date or datetime.now(LOCAL_TIMEZONE).date()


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


def _write_html(html: str, day: date) -> Path:
    OUTPUT_DIRECTORY.mkdir(exist_ok=True)
    output_path = OUTPUT_DIRECTORY / f"briefing-{day.isoformat()}.html"
    output_path.write_text(html, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    main()
