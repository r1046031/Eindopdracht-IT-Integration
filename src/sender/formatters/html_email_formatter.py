"""Render a DailyBriefing as e-mail-safe HTML."""

from datetime import datetime, timedelta
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from src.shared.constants.commute import CYCLING_BUFFER, SCHOOL_STATION
from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.models.briefing import DailyBriefing

TEMPLATES_DIRECTORY = Path(__file__).resolve().parent.parent / "templates"
TEMPLATE_NAME = "daily_briefing.html.j2"
SECONDS_PER_MINUTE = 60


class HtmlEmailFormatter:
    def __init__(self, templates_directory: Path = TEMPLATES_DIRECTORY) -> None:
        self._environment = Environment(
            loader=FileSystemLoader(templates_directory),
            autoescape=select_autoescape(["html", "j2"]),
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self._environment.filters["clock"] = format_clock_time
        self._environment.filters["delay"] = format_delay

    def format(self, briefing: DailyBriefing) -> str:
        template = self._environment.get_template(TEMPLATE_NAME)
        return template.render(
            briefing=briefing,
            school_station=SCHOOL_STATION,
            cycling_buffer_minutes=int(CYCLING_BUFFER.total_seconds() // SECONDS_PER_MINUTE),
        )


def format_clock_time(moment: datetime) -> str:
    return moment.astimezone(LOCAL_TIMEZONE).strftime("%H:%M")


def format_delay(delay: timedelta) -> str:
    minutes = int(delay.total_seconds() // SECONDS_PER_MINUTE)
    return f"+{minutes} min" if minutes > 0 else "on time"
