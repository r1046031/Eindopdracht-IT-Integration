import re

from src.sender.formatters.fallback_email_formatter import (
    FALLBACK_LINKS,
    STYLES,
    FallbackEmailFormatter,
)
from src.shared.models.email import EmailContent
from src.shared.models.message import BriefingFailure, BriefingStep
from tests.conftest import TEST_DAY


def make_email(reason: str = "KeyError") -> EmailContent:
    failure = BriefingFailure(step=BriefingStep.GATHERING_DATA, reason=reason)
    return FallbackEmailFormatter().format(TEST_DAY, failure)


def render() -> str:
    return make_email().html


def test_fallback_says_what_failed_and_when():
    html = render()

    assert "Monday 30 November 2026" in html
    assert "Today's briefing could not be made." in html
    assert "Got this error: KeyError while gathering the data." in html
    assert "The details are in the logs." in html


def test_fallback_shows_the_newsletter_name():
    email = make_email()

    assert "<title>Lotad's News Letter · Monday 30 November 2026</title>" in email.html
    assert "<h1>Lotad's News Letter</h1>" in email.html
    assert email.plain_text.startswith("Lotad's News Letter · Monday 30 November 2026")


def test_fallback_escapes_the_reason():
    assert "&lt;b&gt; while" in make_email(reason="<b>").html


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


def test_fallback_subject_and_plain_text_say_what_happened():
    email = make_email()

    assert email.subject == "Lotad's News Letter · Monday 30 November 2026 could not be made"
    assert "Got this error: KeyError while gathering the data." in email.plain_text
    assert all(link in email.plain_text for _, link in FALLBACK_LINKS)
