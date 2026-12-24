"""Secret settings, loaded from environment variables only.

The three calendar links are read-only capability URLs, so they are kept out of repr().
The e-mail credentials are separate, because making a briefing does not need them.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from src.shared.errors import MissingSettingError

WEATHERAPI_KEY_VARIABLE = "WEATHERAPI_KEY"
SCHEDULE_ICS_URL_VARIABLE = "SCHEDULE_ICS_URL"
SCHOOL_EXTRA_CALENDAR_URL_VARIABLE = "APPLE_SCHOOL_EXTRA_CALENDAR"
PRIVATE_CALENDAR_URL_VARIABLE = "APPLE_CALENDAR_PRIVATE"
GMAIL_ADDRESS_VARIABLE = "GMAIL_ADDRESS"
GMAIL_APP_PASSWORD_VARIABLE = "GMAIL_APP_PASSWORD"


@dataclass(frozen=True)
class Settings:
    weatherapi_key: str = field(repr=False)
    schedule_ics_url: str = field(repr=False)
    school_extra_calendar_url: str = field(repr=False)
    private_calendar_url: str = field(repr=False)

    @classmethod
    def from_environment(cls, environment: Mapping[str, str] = os.environ) -> "Settings":
        return cls(
            weatherapi_key=_read_required(environment, WEATHERAPI_KEY_VARIABLE),
            schedule_ics_url=_read_required(environment, SCHEDULE_ICS_URL_VARIABLE),
            school_extra_calendar_url=_read_required(
                environment, SCHOOL_EXTRA_CALENDAR_URL_VARIABLE
            ),
            private_calendar_url=_read_required(environment, PRIVATE_CALENDAR_URL_VARIABLE),
        )

    def list_secrets(self) -> list[str]:
        """Every value that must never reach the logs or an e-mail."""
        return [
            self.weatherapi_key,
            self.schedule_ics_url,
            self.school_extra_calendar_url,
            self.private_calendar_url,
        ]


@dataclass(frozen=True)
class EmailSettings:
    gmail_address: str = field(repr=False)
    gmail_app_password: str = field(repr=False)

    @classmethod
    def from_environment(cls, environment: Mapping[str, str] = os.environ) -> "EmailSettings":
        app_password = _read_required(environment, GMAIL_APP_PASSWORD_VARIABLE)
        return cls(
            gmail_address=_read_required(environment, GMAIL_ADDRESS_VARIABLE),
            # Google shows the password in groups, and copying it can add (non-breaking) spaces.
            gmail_app_password="".join(app_password.split()),
        )

    def list_secrets(self) -> list[str]:
        """Every value that must never reach the logs or an e-mail."""
        return [self.gmail_address, self.gmail_app_password]


def _read_required(environment: Mapping[str, str], variable_name: str) -> str:
    value = environment.get(variable_name, "").strip()
    if not value:
        raise MissingSettingError(variable_name)
    return value
