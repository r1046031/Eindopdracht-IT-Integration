"""Build today's briefing and write it to an HTML file for previewing.

When the briefing cannot be made, the file holds the fallback e-mail instead.

Usage: python -m src.preview_briefing [--date YYYY-MM-DD]
"""

from datetime import date
from pathlib import Path

from dotenv import load_dotenv

from src.briefing_email import make_email
from src.command_line import parse_day
from src.sender.formatters.image_embedder import embed_images
from src.shared.log_setup import configure_logging

OUTPUT_DIRECTORY = Path("output")


def main() -> None:
    configure_logging()
    day = parse_day("Write the daily briefing to an HTML file.")
    load_dotenv()
    output_path = _write_html(embed_images(make_email(day)), day)
    print(f"Briefing written to {output_path.resolve()}")


def _write_html(html: str, day: date) -> Path:
    OUTPUT_DIRECTORY.mkdir(exist_ok=True)
    output_path = OUTPUT_DIRECTORY / f"briefing-{day.isoformat()}.html"
    output_path.write_text(html, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    main()
