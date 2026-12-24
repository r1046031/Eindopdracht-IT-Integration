"""Let a Function App run fail without showing secrets.

Azure logs an error that leaves a function itself, without our redacting formatter.
"""

import logging
from collections.abc import Callable

from src.shared.errors import BriefingError

logger = logging.getLogger(__name__)


def run_safely(name: str, run: Callable[[], None]) -> None:
    """Run it, and replace any error by one that is safe for Azure to log."""
    try:
        run()
        return
    except Exception as error:
        logger.exception("%s failed", name)
        error_type = type(error).__name__
    # Raised outside the except block, so the original error is not attached to this one.
    raise BriefingError(f"{name} failed with {error_type}; the details are in the logs above")
