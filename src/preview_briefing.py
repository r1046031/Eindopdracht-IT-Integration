"""Build today's briefing and write it to an HTML file for previewing.

When the briefing cannot be made, the file holds the fallback e-mail instead.

Usage: python -m src.preview_briefing [--date YYYY-MM-DD]
"""

import argparse
import base64
from datetime import date, datetime
from pathlib import Path

from dotenv import load_dotenv

from src.briefing_email import make_email
from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.log_setup import configure_logging
from src.shared.models.email import EmailContent

OUTPUT_DIRECTORY = Path("output")


def main() -> None:
    configure_logging()
    day = _parse_day()
    load_dotenv()
    output_path = _write_html(embed_images(make_email(day)), day)
    print(f"Briefing written to {output_path.resolve()}")


def embed_images(email: EmailContent) -> str:
    """The mail's HTML with its images inside, so the preview file works on its own."""
    html = email.html
    for image in email.inline_images:
        encoded = base64.b64encode(image.data).decode("ascii")
        html = html.replace(f"cid:{image.content_id}", f"data:{image.media_type};base64,{encoded}")
    return html


def _parse_day() -> date:
    parser = argparse.ArgumentParser(description="Write the daily briefing to an HTML file.")
    parser.add_argument("--date", type=date.fromisoformat, help="day to build (default: today)")
    arguments = parser.parse_args()
    return arguments.date or datetime.now(LOCAL_TIMEZONE).date()


def _write_html(html: str, day: date) -> Path:
    OUTPUT_DIRECTORY.mkdir(exist_ok=True)
    output_path = OUTPUT_DIRECTORY / f"briefing-{day.isoformat()}.html"
    output_path.write_text(html, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    main()
