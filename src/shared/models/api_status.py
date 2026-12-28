from enum import Enum

from pydantic import AwareDatetime, BaseModel, ConfigDict


class ApiHealth(str, Enum):
    """How an API is doing, worded so it completes the sentence "The API is ..."."""

    LIVE = "live"
    HAVING_PROBLEMS = "having problems"
    NOT_REACHABLE = "not reachable"


class ApiStatus(BaseModel):
    """The health of an API at the moment it was checked."""

    model_config = ConfigDict(frozen=True)

    health: ApiHealth
    checked_at: AwareDatetime
