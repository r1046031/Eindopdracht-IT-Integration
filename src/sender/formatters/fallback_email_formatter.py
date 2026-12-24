"""Render a simple e-mail that says the briefing could not be made.

It needs no template, stylesheet or image file, so it still works when those are the problem.
"""

from datetime import date
from enum import Enum
from html import escape

from src.shared.constants.email import DAY_FORMAT, NEWSLETTER_NAME
from src.shared.models.email import EmailContent

FALLBACK_LINKS = (
    ("🚆 Trains on NMBS", "https://www.belgiantrain.be/nl"),
    ("🌤️ Weather on KMI", "https://www.meteo.be/nl/brugge"),
    ("💻 News on Tweakers", "https://tweakers.net/"),
)
STYLES = """
:root { color-scheme: light dark; supported-color-schemes: light dark; }
body {
  margin: 0; padding: 24px 12px; background-color: #eef2f5; color: #213029;
  font-family: "Trebuchet MS", "Segoe UI", Helvetica, Arial, sans-serif;
}
.card {
  max-width: 520px; margin: 0 auto; padding: 32px 40px;
  border-radius: 24px; background-color: #ffffff;
}
h1 { margin: 0 0 4px; color: #2d6a2a; font-size: 30px; }
p, li { font-size: 16px; line-height: 1.55; }
a { color: #2f6f9f; }
.error { color: #c2412d; }
@media (prefers-color-scheme: dark) {
  body { background-color: #0f1418; color: #eef2f5; }
  .card { background-color: #1a2127; }
  h1 { color: #a9e09d; }
  a { color: #9cd0f7; }
  .error { color: #ff9c8a; }
}
"""


class BriefingStep(str, Enum):
    """The step that was running when the briefing failed."""

    READING_SETTINGS = "reading the settings"
    GATHERING_DATA = "gathering the data"
    CREATING_EMAIL = "creating the e-mail"


class FallbackEmailFormatter:
    def format(self, day: date, error: Exception, failed_step: BriefingStep) -> EmailContent:
        """Name only the error type, because the error text can contain secrets."""
        reason = f"{type(error).__name__} while {failed_step.value}"
        return EmailContent(
            subject=f"{NEWSLETTER_NAME} · {day.strftime(DAY_FORMAT)} could not be made",
            html=_render_html(day, reason),
            plain_text=_render_plain_text(day, reason),
        )


def _render_html(day: date, reason: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta name="supported-color-schemes" content="light dark">
<title>{NEWSLETTER_NAME} · {day:{DAY_FORMAT}}</title>
<style>{STYLES}</style>
</head>
<body>
<main class="card">
<h1>{NEWSLETTER_NAME}</h1>
<p>📅 {day:{DAY_FORMAT}}</p>
<p><strong>Today's briefing could not be made.</strong></p>
<p class="error">Got this error: {escape(reason)}.</p>
<p>The details are in the logs. You can check these yourself for now:</p>
<ul>
{_render_links()}
</ul>
</main>
</body>
</html>
"""


def _render_plain_text(day: date, reason: str) -> str:
    links = "\n".join(f"{label}: {link}" for label, link in FALLBACK_LINKS)
    return (
        f"{NEWSLETTER_NAME} · {day.strftime(DAY_FORMAT)}\n\n"
        f"Today's briefing could not be made. Got this error: {reason}.\n\n"
        f"The details are in the logs. You can check these yourself for now:\n{links}\n"
    )


def _render_links() -> str:
    return "\n".join(
        f'<li><a href="{escape(link)}">{escape(label)}</a></li>' for label, link in FALLBACK_LINKS
    )
