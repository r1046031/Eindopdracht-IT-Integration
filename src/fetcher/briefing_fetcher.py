"""One run of the fetcher: gather the briefing, store it, and tell the sender about it."""

import logging
from datetime import datetime

from azure.servicebus import ServiceBusClient
from azure.storage.blob import ContainerClient

from src.fetcher.briefing_gatherer import gather_briefing
from src.fetcher.message_publisher import MessagePublisher
from src.shared.blob_storage import BlobStorage
from src.shared.constants.schedule import DELIVERY_TIME
from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.errors import describe_for_reader
from src.shared.log_setup import hide_secrets_in_logs
from src.shared.models.message import BriefingFailure, BriefingMessage, BriefingStep
from src.shared.payload_store import PayloadStore
from src.shared.set_snapshot_store import BlobSetSnapshotStore
from src.shared.settings import AzureSettings, Settings

logger = logging.getLogger(__name__)


def run_fetcher(run_time: datetime) -> None:
    azure_settings = AzureSettings.from_environment()
    hide_secrets_in_logs(azure_settings.list_secrets())
    with (
        ContainerClient.from_connection_string(
            azure_settings.storage_connection_string, azure_settings.container_name
        ) as container,
        ServiceBusClient.from_connection_string(
            azure_settings.service_bus_connection_string
        ) as service_bus,
    ):
        message = make_message(BlobStorage(container), run_time)
        deliver_at = datetime.combine(message.day, DELIVERY_TIME, LOCAL_TIMEZONE)
        MessagePublisher(service_bus, azure_settings.queue_name).publish(message, deliver_at)
    logger.info("The message is on the queue, for the mail of %s", deliver_at)


def make_message(storage: BlobStorage, run_time: datetime) -> BriefingMessage:
    """Store today's briefing and refer to it, or say which step failed."""
    day = run_time.astimezone(LOCAL_TIMEZONE).date()
    current_step = BriefingStep.READING_SETTINGS
    try:
        settings = Settings.from_environment()
        hide_secrets_in_logs(settings.list_secrets())
        current_step = BriefingStep.GATHERING_DATA
        briefing = gather_briefing(settings, day, BlobSetSnapshotStore(storage))
        current_step = BriefingStep.SAVING_BRIEFING
        briefing_key = PayloadStore(storage).save_briefing(briefing, run_time)
    except Exception as error:
        logger.exception("The briefing failed while %s", current_step.value)
        failure = BriefingFailure(step=current_step, reason=describe_for_reader(error))
        return BriefingMessage(day=day, run_time=run_time, failure=failure)
    return BriefingMessage(day=day, run_time=run_time, briefing_key=briefing_key)
