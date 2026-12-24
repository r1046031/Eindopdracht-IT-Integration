"""One run of the sender: turn the fetcher's message into a mail and send it."""

import logging

from azure.storage.blob import ContainerClient

from src.sender.channels.email_channel import EmailChannel
from src.sender.formatters.fallback_email_formatter import FallbackEmailFormatter
from src.sender.formatters.html_email_formatter import HtmlEmailFormatter
from src.sender.formatters.image_embedder import embed_images
from src.shared.blob_storage import BlobStorage
from src.shared.errors import BriefingError
from src.shared.log_setup import hide_secrets_in_logs
from src.shared.models.email import EmailContent
from src.shared.models.message import BriefingMessage
from src.shared.payload_store import PayloadStore
from src.shared.settings import AzureSettings, EmailSettings

logger = logging.getLogger(__name__)


def run_sender(message_text: str) -> None:
    azure_settings = AzureSettings.from_environment()
    hide_secrets_in_logs(azure_settings.list_secrets())
    email_settings = EmailSettings.from_environment()
    hide_secrets_in_logs(email_settings.list_secrets())
    message = BriefingMessage.model_validate_json(message_text)
    with ContainerClient.from_connection_string(
        azure_settings.storage_connection_string, azure_settings.container_name
    ) as container:
        # For now the only recipient is the Gmail account itself.
        recipients = [email_settings.gmail_address]
        payloads = PayloadStore(BlobStorage(container))
        send_once(message, payloads, EmailChannel(email_settings), recipients)


def send_once(
    message: BriefingMessage, payloads: PayloadStore, channel: EmailChannel, recipients: list[str]
) -> None:
    """Send the mail, unless its stored copy shows that an earlier delivery already did."""
    if payloads.has_email(message.day, message.run_time):
        logger.info("Skipped, because the mail for %s was already sent", message.day)
        return
    email = _make_email(message, payloads)
    channel.send(email, recipients)
    logger.info("The mail for %s is sent", message.day)
    _store_copy(email, message, payloads)


def _make_email(message: BriefingMessage, payloads: PayloadStore) -> EmailContent:
    if message.failure:
        return FallbackEmailFormatter().format(message.day, message.failure)
    return HtmlEmailFormatter().format(payloads.load_briefing(message.briefing_key))


def _store_copy(email: EmailContent, message: BriefingMessage, payloads: PayloadStore) -> None:
    """Only log a failure: raising it would deliver the message again, and send a second mail."""
    try:
        payloads.save_email(embed_images(email), message.day, message.run_time)
    except BriefingError as error:
        logger.error("The mail was sent, but its copy was not stored: %s", error)
