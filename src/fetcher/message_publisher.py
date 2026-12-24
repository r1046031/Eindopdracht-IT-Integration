"""Tell the sender, through the Service Bus queue, that a run is finished."""

from datetime import datetime, timezone

from azure.servicebus import ServiceBusClient, ServiceBusMessage

from src.shared.azure_errors import translate_azure_errors
from src.shared.blob_storage import JSON_MEDIA_TYPE
from src.shared.models.message import BriefingMessage

OPERATION = "Putting the message on the queue"


class MessagePublisher:
    def __init__(self, client: ServiceBusClient, queue_name: str) -> None:
        self._client = client
        self._queue_name = queue_name

    def publish(self, message: BriefingMessage, deliver_at: datetime) -> None:
        """The queue holds the message back until deliver_at, unless that is over."""
        queue_message = ServiceBusMessage(
            message.model_dump_json(),
            content_type=JSON_MEDIA_TYPE,
            scheduled_enqueue_time_utc=deliver_at.astimezone(timezone.utc),
        )
        with translate_azure_errors(OPERATION):
            with self._client.get_queue_sender(self._queue_name) as queue_sender:
                queue_sender.send_messages(queue_message)
