"""Start the fetcher every morning at 06:45 Belgian time, so the mail is ready to go at 07:00."""

import logging
from datetime import datetime, timezone

import azure.functions as func

from src.fetcher.briefing_fetcher import run_fetcher
from src.shared.constants.timezone import LOCAL_TIMEZONE
from src.shared.safe_errors import run_safely

logger = logging.getLogger(__name__)

# Azure runs this schedule in UTC: 04:45 is 06:45 in Belgium in summer, 05:45 is that in winter.
SCHEDULE = "0 45 4,5 * * *"
FETCH_HOUR = 6

fetcher_blueprint = func.Blueprint()


@fetcher_blueprint.function_name(name="daily_fetch")
@fetcher_blueprint.timer_trigger(schedule=SCHEDULE, arg_name="timer", run_on_startup=False)
def daily_fetch(timer: func.TimerRequest) -> None:
    run_time = current_utc_time()
    if not is_fetch_hour(run_time):
        logger.info("Skipped, because it is not 06:45 in Belgium")
        return
    run_safely("The fetcher", lambda: run_fetcher(run_time))


def is_fetch_hour(run_time: datetime) -> bool:
    return run_time.astimezone(LOCAL_TIMEZONE).hour == FETCH_HOUR


def current_utc_time() -> datetime:
    return datetime.now(timezone.utc)
