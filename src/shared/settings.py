"""Secret settings, loaded from environment variables only.

The three calendar links are read-only capability URLs, so they are kept out of repr().
The e-mail credentials and the Azure settings are separate, because making a briefing does not
need them.
"""

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import Enum

from src.shared.errors import InvalidSettingError, MissingSettingError

WEATHERAPI_KEY_VARIABLE = "WEATHERAPI_KEY"
SCHEDULE_ICS_URL_VARIABLE = "SCHEDULE_ICS_URL"
SCHOOL_EXTRA_CALENDAR_URL_VARIABLE = "APPLE_SCHOOL_EXTRA_CALENDAR"
PRIVATE_CALENDAR_URL_VARIABLE = "APPLE_CALENDAR_PRIVATE"
GMAIL_ADDRESS_VARIABLE = "GMAIL_ADDRESS"
GMAIL_APP_PASSWORD_VARIABLE = "GMAIL_APP_PASSWORD"
BRIEFING_RECIPIENTS_VARIABLE = "BRIEFING_RECIPIENTS"
STORAGE_CONNECTION_STRING_VARIABLE = "PAYLOAD_STORAGE_CONNECTION_STRING"
CONTAINER_NAME_VARIABLE = "PAYLOAD_CONTAINER_NAME"
SERVICE_BUS_CONNECTION_STRING_VARIABLE = "SERVICE_BUS_CONNECTION_STRING"
QUEUE_NAME_VARIABLE = "SERVICE_BUS_QUEUE_NAME"
FUNCTION_APP_ROLE_VARIABLE = "FUNCTION_APP_ROLE"

# The parts of an Azure connection string that give access on their own.
CONNECTION_STRING_KEY_NAMES = ("AccountKey", "SharedAccessKey")

RECIPIENT_SEPARATOR = ","
# Only catches typing mistakes, such as a missing domain or a wrong separator.
EMAIL_ADDRESS_PATTERN = re.compile(r"[^@\s,;<>]+@[^@\s,;<>.]+(\.[^@\s,;<>.]+)+")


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
    recipients: list[str] = field(repr=False)

    @classmethod
    def from_environment(cls, environment: Mapping[str, str] = os.environ) -> "EmailSettings":
        app_password = _read_required(environment, GMAIL_APP_PASSWORD_VARIABLE)
        return cls(
            gmail_address=_read_required(environment, GMAIL_ADDRESS_VARIABLE),
            # Google shows the password in groups, and copying it can add (non-breaking) spaces.
            gmail_app_password="".join(app_password.split()),
            recipients=_read_recipients(environment),
        )

    def list_secrets(self) -> list[str]:
        """Every value that must never reach the logs or an e-mail."""
        return [self.gmail_address, self.gmail_app_password, *self.recipients]


@dataclass(frozen=True)
class AzureSettings:
    storage_connection_string: str = field(repr=False)
    container_name: str
    service_bus_connection_string: str = field(repr=False)
    queue_name: str

    @classmethod
    def from_environment(cls, environment: Mapping[str, str] = os.environ) -> "AzureSettings":
        return cls(
            storage_connection_string=_read_required(
                environment, STORAGE_CONNECTION_STRING_VARIABLE
            ),
            container_name=_read_required(environment, CONTAINER_NAME_VARIABLE),
            service_bus_connection_string=_read_required(
                environment, SERVICE_BUS_CONNECTION_STRING_VARIABLE
            ),
            queue_name=_read_required(environment, QUEUE_NAME_VARIABLE),
        )

    def list_secrets(self) -> list[str]:
        """Both connection strings, and their keys, because an error can quote only a key."""
        connection_strings = [self.storage_connection_string, self.service_bus_connection_string]
        keys = [key for text in connection_strings for key in _find_access_keys(text)]
        return connection_strings + keys


class FunctionAppRole(str, Enum):
    """Which of the two Function Apps this code is running in."""

    FETCHER = "fetcher"
    SENDER = "sender"


def read_function_app_role(environment: Mapping[str, str] = os.environ) -> FunctionAppRole:
    value = _read_required(environment, FUNCTION_APP_ROLE_VARIABLE)
    try:
        return FunctionAppRole(value)
    except ValueError:
        allowed_values = " or ".join(role.value for role in FunctionAppRole)
        raise InvalidSettingError(FUNCTION_APP_ROLE_VARIABLE, allowed_values) from None


def _find_access_keys(connection_string: str) -> list[str]:
    """The key values in a connection string, which looks like "Name=value;Name=value"."""
    parts = [part.partition("=") for part in connection_string.split(";")]
    return [value for name, _, value in parts if name in CONNECTION_STRING_KEY_NAMES and value]


def _read_recipients(environment: Mapping[str, str]) -> list[str]:
    """The addresses in their written order, each only once, whatever its upper and lower case."""
    value = _read_required(environment, BRIEFING_RECIPIENTS_VARIABLE)
    addresses = [part.strip() for part in value.split(RECIPIENT_SEPARATOR) if part.strip()]
    if not addresses:
        raise MissingSettingError(BRIEFING_RECIPIENTS_VARIABLE)
    if not all(EMAIL_ADDRESS_PATTERN.fullmatch(address) for address in addresses):
        raise InvalidSettingError(
            BRIEFING_RECIPIENTS_VARIABLE, "one or more e-mail addresses, separated by commas"
        )
    unique_addresses: dict[str, str] = {}
    for address in addresses:
        unique_addresses.setdefault(address.lower(), address)
    return list(unique_addresses.values())


def _read_required(environment: Mapping[str, str], variable_name: str) -> str:
    value = environment.get(variable_name, "").strip()
    if not value:
        raise MissingSettingError(variable_name)
    return value
