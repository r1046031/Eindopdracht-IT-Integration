import re

from src.sender.formatters.fallback_email_formatter import (
    FALLBACK_LINKS,
    STYLES,
    BriefingStep,
    FallbackEmailFormatter,
)
from tests.conftest import TEST_DAY


def render(error: Exception = KeyError("dummy-secret")) -> str:
    return FallbackEmailFormatter().format(TEST_DAY, error, BriefingStep.GATHERING_DATA)


def test_fallback_says_what_failed_and_when():
    html = render()

    assert "Monday 30 November 2026" in html
    assert "Today's briefing could not be made." in html
    assert "Got this error: KeyError while gathering the data." in html
    assert "The details are in the logs." in html


def test_fallback_never_shows_the_error_text():
    assert "dummy-secret" not in render()


def test_fallback_links_to_sites_to_check():
    html = render()

    assert all(f'<a href="{link}">' in html for _, link in FALLBACK_LINKS)


def test_fallback_needs_no_other_files():
    html = render()

    assert "<img" not in html
    assert "<link" not in html


def test_fallback_supports_dark_mode_without_green_backgrounds_or_capitals():
    backgrounds = set(re.findall(r"background-color: (#\w+)", STYLES))

    assert "prefers-color-scheme: dark" in STYLES
    assert backgrounds == {"#eef2f5", "#ffffff", "#0f1418", "#1a2127"}
    assert "uppercase" not in STYLES
