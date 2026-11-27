"""Build today's briefing and write it to an HTML file for previewing.

Usage: python -m src.preview_briefing [--date YYYY-MM-DD]
"""

import argparse
import logging
from datetime import date, datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv

from src.fetcher.briefing_builder import BriefingBuilder, BriefingSources
from src.fetcher.clients.nmbs_client import NmbsClient, NmbsClientSettings
from src.fetcher.clients.schedule_client import ScheduleClient, ScheduleClientSettings
from src.fetcher.clients.weather_client import WeatherClient, WeatherClientSettings
from src.sender.formatters.html_email_formatter import HtmlEmailFormatter
from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.settings import Settings

OUTPUT_DIRECTORY = Path("output")
USER_AGENT = "daily-briefing/0.1 (school project)"
HTTP_TIMEOUT = httpx.Timeout(10.0, connect=5.0)


def main() -> None:
    _configure_logging()
    day = _parse_day()
    load_dotenv()
    settings = Settings.from_environment()

    with httpx.Client(
        timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT}, follow_redirects=True
    ) as http_client:
        builder = BriefingBuilder(_create_sources(http_client, settings))
        briefing = builder.build(day)

    output_path = _write_html(HtmlEmailFormatter().format(briefing), day)
    print(f"Briefing written to {output_path.resolve()}")


def _configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    # httpx logs full request URLs at INFO level, and those carry the API key and ICS link.
    logging.getLogger("httpx").setLevel(logging.WARNING)


def _parse_day() -> date:
    parser = argparse.ArgumentParser(description="Write the daily briefing to an HTML file.")
    parser.add_argument("--date", type=date.fromisoformat, help="day to build (default: today)")
    arguments = parser.parse_args()
    return arguments.date or datetime.now(LOCAL_TIMEZONE).date()


def _create_sources(http_client: httpx.Client, settings: Settings) -> BriefingSources:
    return BriefingSources(
        weather=WeatherClient(http_client, WeatherClientSettings(api_key=settings.weatherapi_key)),
        schedule=ScheduleClient(
            http_client, ScheduleClientSettings(ics_url=settings.schedule_ics_url)
        ),
        trains=NmbsClient(http_client, NmbsClientSettings()),
    )


def _write_html(html: str, day: date) -> Path:
    OUTPUT_DIRECTORY.mkdir(exist_ok=True)
    output_path = OUTPUT_DIRECTORY / f"briefing-{day.isoformat()}.html"
    output_path.write_text(html, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    main()
