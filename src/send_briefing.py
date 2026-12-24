"""Build today's briefing and send it by e-mail.

When the briefing cannot be made, the fallback e-mail is sent instead. For now the only
recipient is the Gmail account itself.

Usage: python -m src.send_briefing [--date YYYY-MM-DD]
"""

import logging
import sys
from datetime import date

from dotenv import load_dotenv

from src.briefing_email import make_email
from src.command_line import parse_day
from src.sender.channels.email_channel import EmailChannel
from src.shared.errors import BriefingError
from src.shared.log_setup import configure_logging, hide_secrets_in_logs
from src.shared.settings import EmailSettings

logger = logging.getLogger(__name__)


def main() -> None:
    configure_logging()
    day = parse_day("Send the daily briefing by e-mail.")
    load_dotenv()
    if not send_briefing(day):
        sys.exit(1)
    print("Briefing sent")


def send_briefing(day: date) -> bool:
    """Send the mail and tell whether that worked; the reason of a failure is in the logs."""
    try:
        settings = EmailSettings.from_environment()
        hide_secrets_in_logs(settings.list_secrets())
        EmailChannel(settings).send(make_email(day), [settings.gmail_address])
    except BriefingError as error:
        logger.error("The briefing was not sent: %s", error)
        return False
    except Exception:
        # Logged here, because a traceback printed by Python itself is not redacted.
        logger.exception("The briefing was not sent")
        return False
    return True


if __name__ == "__main__":
    main()
