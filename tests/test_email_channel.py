import logging
import smtplib
import ssl
import traceback
from email import message_from_bytes, policy

import pytest

from src.sender.channels import email_channel
from src.sender.channels.email_channel import EmailChannel
from src.shared.errors import ExternalServiceError
from src.shared.models.email import EmailContent, InlineImage
from src.shared.settings import EmailSettings

SENDER = "dummy-sender@example.com"
PASSWORD = "dummy-app-password"
RECIPIENTS = ["dummy-one@example.com", "dummy-two@example.com"]
LOGO = InlineImage(content_id="logo", media_type="image/webp", data=b"dummy image")
EMAIL = EmailContent(
    subject="News · Monday",
    html='<p>Good morning 🌤️</p><img src="cid:logo">',
    plain_text="Good morning",
    inline_images=(LOGO,),
)
REJECTED_LOGIN = smtplib.SMTPAuthenticationError(535, f"{SENDER} not accepted".encode())


class FakeGmail:
    """Stands in for smtplib.SMTP and records what the channel does."""

    def __init__(self) -> None:
        self.steps: list[str] = []
        self.messages: list[bytes] = []
        self.envelopes: list[tuple[str, list[str]]] = []
        self.failures: dict[str, list[Exception]] = {}
        self.refused: dict = {}

    def __call__(self, host, port, timeout):
        assert (host, port) == ("smtp.gmail.com", 587)
        assert timeout > 0
        self._take_step("connect")
        return self

    def starttls(self, context):
        assert context.verify_mode == ssl.CERT_REQUIRED
        assert context.check_hostname
        self._take_step("starttls")

    def login(self, user, password):
        assert (user, password) == (SENDER, PASSWORD)
        self._take_step("login")

    def send_message(self, message, from_addr, to_addrs):
        self.messages.append(message.as_bytes())
        self.envelopes.append((from_addr, to_addrs))
        self._take_step("send")
        return self.refused

    def quit(self):
        self._take_step("quit")

    def _take_step(self, step: str) -> None:
        self.steps.append(step)
        if self.failures.get(step):
            raise self.failures[step].pop(0)


@pytest.fixture
def gmail(monkeypatch) -> FakeGmail:
    fake = FakeGmail()
    monkeypatch.setattr(email_channel.smtplib, "SMTP", fake)
    return fake


@pytest.fixture
def channel(no_wait_retry_policy) -> EmailChannel:
    settings = EmailSettings(
        gmail_address=SENDER, gmail_app_password=PASSWORD, recipients=RECIPIENTS
    )
    return EmailChannel(settings, no_wait_retry_policy)


def test_mail_is_sent_after_starttls_and_login(gmail, channel):
    channel.send(EMAIL, RECIPIENTS)

    assert gmail.steps == ["connect", "starttls", "login", "send", "quit"]
    assert gmail.envelopes == [(SENDER, RECIPIENTS)]


def test_mail_has_plain_text_html_and_an_inline_logo(gmail, channel):
    channel.send(EMAIL, RECIPIENTS)

    message = message_from_bytes(gmail.messages[0], policy=policy.default)
    plain_part, related_part = message.iter_parts()
    html_part, image_part = related_part.iter_parts()
    assert message["Subject"] == EMAIL.subject
    assert message.get_content_type() == "multipart/alternative"
    assert plain_part.get_content().strip() == EMAIL.plain_text
    assert related_part.get_content_type() == "multipart/related"
    assert html_part.get_content().strip() == EMAIL.html
    assert image_part.get_content_type() == "image/webp"
    assert image_part["Content-ID"] == "<logo>"
    assert image_part.get_content_disposition() == "inline"
    assert image_part.get_content() == LOGO.data


def test_mail_without_images_is_sent(gmail, channel):
    channel.send(EMAIL.model_copy(update={"inline_images": ()}), RECIPIENTS)

    message = message_from_bytes(gmail.messages[0], policy=policy.default)
    assert [part.get_content_type() for part in message.iter_parts()] == ["text/plain", "text/html"]


def test_recipients_do_not_see_each_other(gmail, channel):
    channel.send(EMAIL, RECIPIENTS)

    assert not any(recipient.encode() in gmail.messages[0] for recipient in RECIPIENTS)


@pytest.mark.parametrize(
    ("step", "error"),
    [
        ("connect", TimeoutError()),
        ("connect", ConnectionRefusedError()),
        ("connect", smtplib.SMTPConnectError(421, b"try later")),
        ("starttls", smtplib.SMTPServerDisconnected()),
        ("login", smtplib.SMTPAuthenticationError(454, b"try later")),
        ("send", smtplib.SMTPDataError(451, b"try later")),
        ("send", smtplib.SMTPRecipientsRefused({RECIPIENTS[0]: (450, b"try later")})),
    ],
)
def test_temporary_problem_is_retried(gmail, channel, step, error):
    gmail.failures[step] = [error]

    channel.send(EMAIL, RECIPIENTS)

    assert gmail.steps.count("connect") == 2
    assert gmail.steps[-2:] == ["send", "quit"]


def test_every_attempt_sends_the_same_message(gmail, channel):
    gmail.failures["send"] = [smtplib.SMTPServerDisconnected()]

    channel.send(EMAIL, RECIPIENTS)

    first, second = (message_from_bytes(message)["Message-ID"] for message in gmail.messages)
    assert first == second


def test_lasting_connection_problem_fails_after_the_last_attempt(gmail, channel):
    gmail.failures["connect"] = [TimeoutError() for _ in range(3)]

    with pytest.raises(ExternalServiceError) as raised:
        channel.send(EMAIL, RECIPIENTS)

    assert raised.value.public_reason == "TimeoutError after 3 attempts"


@pytest.mark.parametrize(
    ("step", "error", "reason"),
    [
        ("login", REJECTED_LOGIN, "the login was rejected"),
        ("starttls", ssl.SSLCertVerificationError(), "SSLCertVerificationError"),
        ("starttls", smtplib.SMTPNotSupportedError(), "SMTPNotSupportedError"),
        ("send", smtplib.SMTPDataError(550, b"no"), "SMTP 550"),
        (
            "send",
            smtplib.SMTPRecipientsRefused({RECIPIENTS[0]: (550, b"no")}),
            "every recipient was refused",
        ),
    ],
)
def test_permanent_problem_fails_right_away(gmail, channel, step, error, reason):
    gmail.failures[step] = [error]

    with pytest.raises(ExternalServiceError) as raised:
        channel.send(EMAIL, RECIPIENTS)

    assert raised.value.public_reason == f"{reason} after 1 attempt"
    assert gmail.steps.count("connect") == 1


def test_failing_goodbye_does_not_send_the_mail_again(gmail, channel):
    gmail.failures["quit"] = [TimeoutError()]

    channel.send(EMAIL, RECIPIENTS)

    assert len(gmail.messages) == 1


def test_partly_refused_mail_is_logged_and_not_sent_again(gmail, channel, caplog):
    gmail.refused = {RECIPIENTS[0]: (550, b"no")}

    channel.send(EMAIL, RECIPIENTS)

    assert len(gmail.messages) == 1
    assert "refused 1 of 2 recipients" in caplog.text
    assert "dummy" not in caplog.text


@pytest.mark.parametrize(
    ("step", "error"),
    [
        ("login", REJECTED_LOGIN),
        ("send", smtplib.SMTPRecipientsRefused({RECIPIENTS[0]: (450, RECIPIENTS[0].encode())})),
    ],
)
def test_addresses_and_password_stay_out_of_logs_and_errors(gmail, channel, caplog, step, error):
    caplog.set_level(logging.DEBUG)
    gmail.failures[step] = [error] * 3

    with pytest.raises(ExternalServiceError) as raised:
        channel.send(EMAIL, RECIPIENTS)

    raised_text = "".join(traceback.format_exception_only(raised.value))
    assert raised.value.__context__ is None
    assert "dummy" not in raised_text + raised.value.public_reason + caplog.text


def test_mail_without_recipients_is_refused(gmail, channel):
    with pytest.raises(ValueError):
        channel.send(EMAIL, [])

    assert gmail.steps == []
