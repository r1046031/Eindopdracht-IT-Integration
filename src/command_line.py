"""The command-line option the local commands share."""

import argparse
from datetime import date, datetime

from src.shared.constants.timezone import LOCAL_TIMEZONE


def parse_day(description: str) -> date:
    """The day given with --date, or today."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--date", type=date.fromisoformat, help="day to build (default: today)")
    arguments = parser.parse_args()
    return arguments.date or datetime.now(LOCAL_TIMEZONE).date()
