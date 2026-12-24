"""Send a finished mail through Gmail SMTP.

SMTP errors can quote addresses, so only their type or status code is logged or passed on.
"""

import logging
import smtplib
import ssl
from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from src.shared.constants.email import NEWSLETTER_NAME
from src.shared.errors import ExternalServiceError
from src.shared.http_retry import RetryPolicy, wait_before_retry
from src.shared.models.email import EmailContent
from src.shared.settings import EmailSettings

logger = logging.getLogger(__name__)

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_TIMEOUT_SECONDS = 30.0
SMTP_PERMANENT_ERROR = 500
MESSAGE_ID_DOMAIN = "gmail.com"
OPERATION = "Sending the e-mail"


@dataclass(frozen=True)
class DeliveryFailure:
    reason: str
    is_temporary: bool


class EmailChannel:
    def __init__(self, settings: EmailSettings, retry_policy: RetryPolicy = RetryPolicy()) -> None:
        self._settings = settings
        self._retry_policy = retry_policy

    def send(self, email: EmailContent, recipients: Sequence[str]) -> None:
        """Send one mail to all recipients, retrying only temporary problems.

        Every attempt sends the same message, Message-ID included.
        """
        if not recipients:
            raise ValueError("A mail needs at least one recipient")
        message = _build_message(email, self._settings.gmail_address)
        attempt = 1
        while failure := self._try_to_deliver(message, recipients):
            if not failure.is_temporary or attempt >= self._retry_policy.max_attempts:
                raise ExternalServiceError(OPERATION, failure.reason, attempt)
            wait_before_retry(OPERATION, failure.reason, attempt, self._retry_policy)
            attempt += 1

    def _try_to_deliver(
        self, message: EmailMessage, recipients: Sequence[str]
    ) -> DeliveryFailure | None:
        """Return the failure instead of raising it, so no later error can quote the original."""
        try:
            refused_recipients = self._deliver(message, recipients)
        except OSError as error:  # Also covers every SMTPException.
            return _describe_failure(error)
        if refused_recipients:
            # The others did get the mail, so trying again would send it to them twice.
            logger.error(
                "Gmail refused %d of %d recipients", len(refused_recipients), len(recipients)
            )
        return None

    def _deliver(self, message: EmailMessage, recipients: Sequence[str]) -> dict:
        """Hand the message to Gmail and return the recipients it refused."""
        connection = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=SMTP_TIMEOUT_SECONDS)
        try:
            connection.starttls(context=ssl.create_default_context())
            connection.login(self._settings.gmail_address, self._settings.gmail_app_password)
            return connection.send_message(
                message, from_addr=self._settings.gmail_address, to_addrs=list(recipients)
            )
        finally:
            # A failing goodbye must not look like a failed mail, because that would resend it.
            with suppress(OSError):
                connection.quit()


def _build_message(email: EmailContent, sender_address: str) -> EmailMessage:
    """The mail is addressed to the sender itself, so recipients never see each other."""
    message = EmailMessage()
    message["Subject"] = email.subject
    message["From"] = formataddr((NEWSLETTER_NAME, sender_address))
    message["To"] = sender_address
    message["Message-ID"] = make_msgid(domain=MESSAGE_ID_DOMAIN)
    message.set_content(email.plain_text)
    message.add_alternative(email.html, subtype="html")
    html_part = message.get_body(("html",))
    for image in email.inline_images:
        maintype, subtype = image.media_type.split("/")
        html_part.add_related(
            image.data,
            maintype=maintype,
            subtype=subtype,
            cid=f"<{image.content_id}>",
            disposition="inline",
            filename=f"{image.content_id}.{subtype}",
        )
    return message


def _describe_failure(error: OSError) -> DeliveryFailure:
    if isinstance(error, smtplib.SMTPRecipientsRefused):
        codes = [code for code, _ in error.recipients.values()]
        return DeliveryFailure("every recipient was refused", max(codes) < SMTP_PERMANENT_ERROR)
    if isinstance(error, smtplib.SMTPResponseException):
        is_temporary = error.smtp_code < SMTP_PERMANENT_ERROR
        is_login_rejected = isinstance(error, smtplib.SMTPAuthenticationError) and not is_temporary
        reason = "the login was rejected" if is_login_rejected else f"SMTP {error.smtp_code}"
        return DeliveryFailure(reason, is_temporary)
    is_permanent = isinstance(error, (smtplib.SMTPNotSupportedError, ssl.SSLCertVerificationError))
    return DeliveryFailure(type(error).__name__, not is_permanent)
