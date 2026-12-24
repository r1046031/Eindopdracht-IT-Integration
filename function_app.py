"""Where Azure starts: both Function Apps get this same code, and each runs only its own trigger."""

import azure.functions as func

from src.fetcher.timer_trigger import fetcher_blueprint
from src.sender.queue_trigger import sender_blueprint
from src.shared.log_setup import configure_logging
from src.shared.settings import FunctionAppRole, read_function_app_role

BLUEPRINTS = {
    FunctionAppRole.FETCHER: fetcher_blueprint,
    FunctionAppRole.SENDER: sender_blueprint,
}

configure_logging()
app = func.FunctionApp()
app.register_functions(BLUEPRINTS[read_function_app_role()])
