"""Start the sender when the fetcher's message arrives on the queue."""

import azure.functions as func

from src.sender.briefing_sender import run_sender
from src.shared.safe_errors import run_safely
from src.shared.settings import QUEUE_NAME_VARIABLE, SERVICE_BUS_CONNECTION_STRING_VARIABLE

sender_blueprint = func.Blueprint()


@sender_blueprint.function_name(name="briefing_dispatch")
@sender_blueprint.service_bus_queue_trigger(
    arg_name="message",
    queue_name=f"%{QUEUE_NAME_VARIABLE}%",
    connection=SERVICE_BUS_CONNECTION_STRING_VARIABLE,
)
def briefing_dispatch(message: func.ServiceBusMessage) -> None:
    """An error makes Service Bus deliver the message again."""
    run_safely("The sender", lambda: run_sender(message.get_body().decode("utf-8")))
