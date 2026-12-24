"""Make the briefing mail on this computer: gather every source and format it.

When the briefing cannot be made, the result is the fallback e-mail instead.
"""

import logging
from datetime import date
from pathlib import Path

from src.fetcher.briefing_gatherer import gather_briefing
from src.sender.formatters.fallback_email_formatter import FallbackEmailFormatter
from src.sender.formatters.html_email_formatter import HtmlEmailFormatter
from src.shared.errors import describe_for_reader
from src.shared.log_setup import hide_secrets_in_logs
from src.shared.models.email import EmailContent
from src.shared.models.message import BriefingFailure, BriefingStep
from src.shared.set_snapshot_store import JsonFileSetSnapshotStore
from src.shared.settings import Settings

logger = logging.getLogger(__name__)

SET_SNAPSHOT_PATH = Path("output") / "state" / "tcg_sets.json"


def make_email(day: date) -> EmailContent:
    """The briefing mail, or the fallback e-mail when any step fails unexpectedly."""
    current_step = BriefingStep.READING_SETTINGS
    try:
        settings = Settings.from_environment()
        hide_secrets_in_logs(settings.list_secrets())
        current_step = BriefingStep.GATHERING_DATA
        briefing = gather_briefing(settings, day, JsonFileSetSnapshotStore(SET_SNAPSHOT_PATH))
        current_step = BriefingStep.CREATING_EMAIL
        return HtmlEmailFormatter().format(briefing)
    except Exception as error:
        logger.exception("The briefing failed while %s", current_step.value)
        failure = BriefingFailure(step=current_step, reason=describe_for_reader(error))
        return FallbackEmailFormatter().format(day, failure)
