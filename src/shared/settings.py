"""Secret settings, loaded from environment variables only."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field

from src.shared.errors import MissingSettingError

WEATHERAPI_KEY_VARIABLE = "WEATHERAPI_KEY"
SCHEDULE_ICS_URL_VARIABLE = "SCHEDULE_ICS_URL"


@dataclass(frozen=True)
class Settings:
    weatherapi_key: str = field(repr=False)
    schedule_ics_url: str = field(repr=False)

    @classmethod
    def from_environment(cls, environment: Mapping[str, str] = os.environ) -> "Settings":
        return cls(
            weatherapi_key=_read_required(environment, WEATHERAPI_KEY_VARIABLE),
            schedule_ics_url=_read_required(environment, SCHEDULE_ICS_URL_VARIABLE),
        )


def _read_required(environment: Mapping[str, str], variable_name: str) -> str:
    value = environment.get(variable_name, "").strip()
    if not value:
        raise MissingSettingError(variable_name)
    return value
