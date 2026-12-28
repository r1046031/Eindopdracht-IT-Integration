"""Render a DailyBriefing as an e-mail with e-mail-safe HTML."""

from datetime import datetime, time, timedelta
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from src.shared.constants.commute import CYCLING_BUFFER, SCHOOL_STATION
from src.shared.constants.email import DAY_FORMAT, NEWSLETTER_NAME
from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.models.briefing import DailyBriefing
from src.shared.models.email import EmailContent, InlineImage
from src.shared.models.source import CALENDAR_SOURCES, SourceName

TEMPLATES_DIRECTORY = Path(__file__).resolve().parent.parent / "templates"
TEMPLATE_NAME = "daily_briefing.html.j2"
LOGO_PATH = TEMPLATES_DIRECTORY / "assets" / "lotad_good_morning.webp"
LOGO_MEDIA_TYPE = "image/webp"
LOGO_CONTENT_ID = "lotad-logo"
SECONDS_PER_MINUTE = 60
MINUTES_PER_HOUR = 60
CLOCK_FORMAT = "%H:%M"


class HtmlEmailFormatter:
    def __init__(self, templates_directory: Path = TEMPLATES_DIRECTORY, logo_path: Path = LOGO_PATH) -> None:
        self._logo = InlineImage(
            content_id=LOGO_CONTENT_ID, media_type=LOGO_MEDIA_TYPE, data=logo_path.read_bytes()
        )
        self._environment = Environment(
            loader=FileSystemLoader(templates_directory),
            autoescape=select_autoescape(["html", "j2"]),
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self._environment.filters["clock"] = format_clock_time
        self._environment.filters["time_of_day"] = format_time_of_day
        self._environment.filters["delay"] = format_delay
        self._environment.filters["day_length"] = format_day_length
        self._environment.filters["countdown"] = format_release_countdown
        self._environment.filters["euro"] = format_euro

    def format(self, briefing: DailyBriefing) -> EmailContent:
        title = f"{NEWSLETTER_NAME} · {briefing.day.strftime(DAY_FORMAT)}"
        return EmailContent(
            subject=title,
            html=self._render_html(briefing),
            plain_text=f"{title}\n\nOpen this mail in an app that shows HTML to read the briefing.\n",
            inline_images=(self._logo,),
        )

    def _render_html(self, briefing: DailyBriefing) -> str:
        template = self._environment.get_template(TEMPLATE_NAME)
        return template.render(
            newsletter_name=NEWSLETTER_NAME,
            briefing=briefing,
            logo_content_id=self._logo.content_id,
            school_station=SCHOOL_STATION,
            sources=SourceName,
            calendar_sources=list(CALENDAR_SOURCES.values()),
            cycling_buffer_minutes=int(CYCLING_BUFFER.total_seconds() // SECONDS_PER_MINUTE),
        )


def format_clock_time(moment: datetime) -> str:
    return moment.astimezone(LOCAL_TIMEZONE).strftime(CLOCK_FORMAT)


def format_time_of_day(moment: time) -> str:
    return moment.strftime(CLOCK_FORMAT)


def format_delay(delay: timedelta) -> str:
    minutes = int(delay.total_seconds() // SECONDS_PER_MINUTE)
    return f"+{minutes} min" if minutes > 0 else "On time"


def format_day_length(day_length: timedelta) -> str:
    hours, minutes = divmod(int(day_length.total_seconds() // SECONDS_PER_MINUTE), MINUTES_PER_HOUR)
    return f"{hours} h {minutes} min"


def format_release_countdown(days_until_release: int) -> str:
    if days_until_release == 0:
        return "today"
    if days_until_release == 1:
        return "tomorrow"
    return f"in {days_until_release} days"


def format_euro(amount_eur: float) -> str:
    return f"€{amount_eur:.2f}"
