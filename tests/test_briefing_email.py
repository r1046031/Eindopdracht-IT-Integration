import logging
from functools import partial

import pytest

from src import briefing_email
from src.fetcher import briefing_gatherer
from src.sender.formatters.html_email_formatter import HtmlEmailFormatter
from src.shared.log_setup import hide_secrets_in_logs
from src.shared.settings import (
    PRIVATE_CALENDAR_URL_VARIABLE,
    SCHEDULE_ICS_URL_VARIABLE,
    SCHOOL_EXTRA_CALENDAR_URL_VARIABLE,
    WEATHERAPI_KEY_VARIABLE,
)
from tests.conftest import TEST_DAY
from tests.test_html_email_formatter import make_briefing

SECRETS = {
    WEATHERAPI_KEY_VARIABLE: "dummy-key",
    SCHEDULE_ICS_URL_VARIABLE: "https://calendar.example/dummy-school",
    SCHOOL_EXTRA_CALENDAR_URL_VARIABLE: "https://calendar.example/dummy-extra",
    PRIVATE_CALENDAR_URL_VARIABLE: "webcal://calendar.example/dummy-private",
}


@pytest.fixture(autouse=True)
def dummy_settings(monkeypatch):
    for variable, value in SECRETS.items():
        monkeypatch.setenv(variable, value)


@pytest.fixture(autouse=True)
def restore_log_formatters():
    handlers = list(logging.getLogger().handlers)
    formatters = [handler.formatter for handler in handlers]
    yield
    for handler, formatter in zip(handlers, formatters):
        handler.setFormatter(formatter)


def use_builder(monkeypatch, build) -> None:
    """Replace the real builder, so no test reaches the network."""

    class FakeBuilder:
        def __init__(self, _sources, _card_watch) -> None:
            pass

        def build(self, day):
            return build()

    monkeypatch.setattr(briefing_gatherer, "BriefingBuilder", FakeBuilder)


def test_working_briefing_gives_the_normal_email(monkeypatch):
    use_builder(monkeypatch, make_briefing)

    html = briefing_email.make_email(TEST_DAY).html

    assert "<!-- Weather -->" in html
    assert "could not be made" not in html


def test_missing_setting_gives_the_fallback_email(monkeypatch):
    monkeypatch.delenv(WEATHERAPI_KEY_VARIABLE)

    html = briefing_email.make_email(TEST_DAY).html

    assert "Got this error: the setting WEATHERAPI_KEY is missing while reading the settings." in html


def test_failing_build_gives_the_fallback_email_without_secrets(monkeypatch, caplog):
    def fail():
        raise RuntimeError(" and ".join(SECRETS.values()))

    use_builder(monkeypatch, fail)

    html = briefing_email.make_email(TEST_DAY).html

    assert "Got this error: RuntimeError while gathering the data." in html
    assert "Traceback" in caplog.text
    assert "RuntimeError: [redacted]" in caplog.text
    assert not any(secret in html + caplog.text for secret in SECRETS.values())


def test_broken_template_gives_the_fallback_email(monkeypatch, tmp_path):
    (tmp_path / "daily_briefing.html.j2").write_text("{% if %}", encoding="utf-8")
    use_builder(monkeypatch, make_briefing)
    monkeypatch.setattr(
        briefing_email,
        "HtmlEmailFormatter",
        partial(HtmlEmailFormatter, templates_directory=tmp_path),
    )

    html = briefing_email.make_email(TEST_DAY).html

    assert "Got this error: TemplateSyntaxError while creating the e-mail." in html


def test_missing_logo_gives_the_fallback_email(monkeypatch, tmp_path):
    use_builder(monkeypatch, make_briefing)
    monkeypatch.setattr(
        briefing_email,
        "HtmlEmailFormatter",
        partial(HtmlEmailFormatter, logo_path=tmp_path / "missing.webp"),
    )

    html = briefing_email.make_email(TEST_DAY).html

    assert "Got this error: FileNotFoundError while creating the e-mail." in html


def test_secrets_hidden_earlier_stay_hidden_when_a_setting_is_missing(monkeypatch, caplog):
    hide_secrets_in_logs(["dummy-app-password"])
    monkeypatch.delenv(WEATHERAPI_KEY_VARIABLE)

    briefing_email.make_email(TEST_DAY)
    logging.getLogger().error("sending with dummy-app-password")

    assert "dummy-app-password" not in caplog.text


def test_secrets_hidden_earlier_stay_hidden_after_reading_the_settings(monkeypatch, caplog):
    hide_secrets_in_logs(["dummy-app-password"])
    use_builder(monkeypatch, make_briefing)

    briefing_email.make_email(TEST_DAY)
    logging.getLogger().error("dummy-app-password and dummy-key")

    assert "[redacted] and [redacted]" in caplog.text
