"""Render a DailyBriefing as an e-mail with e-mail-safe HTML."""

from datetime import datetime, time, timedelta
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from src.shared.constants.commute import CYCLING_BUFFER, SCHOOL_STATION
from src.shared.constants.email import DAY_FORMAT, NEWSLETTER_NAME
from src.shared.constants.meal_planner import (
    MEAL_PLANNER_API_URL,
    MEAL_PLANNER_APP_URL,
    MEAL_PLANNER_SECTION_NAME,
)
from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.models.api_status import ApiHealth, ApiStatus
from src.shared.models.briefing import DailyBriefing
from src.shared.models.email import EmailContent, InlineImage
from src.shared.models.source import CALENDAR_SOURCES, SourceName

TEMPLATES_DIRECTORY = Path(__file__).resolve().parent.parent / "templates"
TEMPLATE_NAME = "daily_briefing.html.j2"
ASSETS_DIRECTORY = TEMPLATES_DIRECTORY / "assets"
LOGO_PATH = ASSETS_DIRECTORY / "lotad_good_morning.png"
LOGO_CONTENT_ID = "lotad-logo"
SPRITE_FILE_PATTERN = "*.png"
PNG_MEDIA_TYPE = "image/png"
SECONDS_PER_MINUTE = 60
MINUTES_PER_HOUR = 60
CLOCK_FORMAT = "%H:%M"


class HtmlEmailFormatter:
    def __init__(self, templates_directory: Path = TEMPLATES_DIRECTORY, logo_path: Path = LOGO_PATH) -> None:
        self._logo = InlineImage(
            content_id=LOGO_CONTENT_ID, media_type=PNG_MEDIA_TYPE, data=logo_path.read_bytes()
        )
        self._sprites = load_sprites(ASSETS_DIRECTORY)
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
        html = self._render_html(briefing)
        title = f"{NEWSLETTER_NAME} · {briefing.day.strftime(DAY_FORMAT)}"
        return EmailContent(
            subject=title,
            html=html,
            plain_text=render_plain_text(title, briefing.meal_planner_status),
            inline_images=(self._logo, *select_shown_images(self._sprites, html)),
        )

    def _render_html(self, briefing: DailyBriefing) -> str:
        template = self._environment.get_template(TEMPLATE_NAME)
        return template.render(
            newsletter_name=NEWSLETTER_NAME,
            briefing=briefing,
            logo_content_id=self._logo.content_id,
            school_station=SCHOOL_STATION,
            sources=SourceName,
            is_meal_planner_live=briefing.meal_planner_status.health is ApiHealth.LIVE,
            meal_planner_section_name=MEAL_PLANNER_SECTION_NAME,
            meal_planner_app_url=MEAL_PLANNER_APP_URL,
            meal_planner_api_url=MEAL_PLANNER_API_URL,
            calendar_sources=list(CALENDAR_SOURCES.values()),
            cycling_buffer_minutes=int(CYCLING_BUFFER.total_seconds() // SECONDS_PER_MINUTE),
        )


def render_plain_text(title: str, meal_planner_status: ApiStatus) -> str:
    """Only the API status is written out; the rest of the briefing needs HTML."""
    return (
        f"{title}\n\n"
        "Open this mail in an app that shows HTML to read the briefing.\n\n"
        f"{MEAL_PLANNER_SECTION_NAME}\n"
        f"My Meal Planner API is {meal_planner_status.health.value}.\n"
        f"Checked at {format_clock_time(meal_planner_status.checked_at)}.\n"
        f"App: {MEAL_PLANNER_APP_URL}\n"
        f"API: {MEAL_PLANNER_API_URL}\n"
    )


def load_sprites(directory: Path) -> tuple[InlineImage, ...]:
    """Every sprite except the logo, with its file name without extension as content ID."""
    return tuple(
        InlineImage(content_id=path.stem, media_type=PNG_MEDIA_TYPE, data=path.read_bytes())
        for path in sorted(directory.glob(SPRITE_FILE_PATTERN))
        if path.name != LOGO_PATH.name
    )


def select_shown_images(images: tuple[InlineImage, ...], html: str) -> tuple[InlineImage, ...]:
    """Only the images the HTML refers to, because Gmail lists an unused one as an attachment."""
    return tuple(image for image in images if f'src="cid:{image.content_id}"' in html)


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
