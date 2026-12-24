from datetime import date
from enum import Enum

from pydantic import AwareDatetime, BaseModel, ConfigDict, model_validator


class BriefingStep(str, Enum):
    """The step that was running when the briefing failed."""

    READING_SETTINGS = "reading the settings"
    GATHERING_DATA = "gathering the data"
    SAVING_BRIEFING = "saving the briefing"
    CREATING_EMAIL = "creating the e-mail"


class BriefingFailure(BaseModel):
    """Why there is no briefing, in wording that is safe to show in the mail."""

    model_config = ConfigDict(frozen=True)

    step: BriefingStep
    reason: str


class BriefingMessage(BaseModel):
    """What the fetcher tells the sender: where the briefing is stored, or why there is none.

    It never holds the briefing itself, because that contains calendar data.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    day: date
    run_time: AwareDatetime
    briefing_key: str | None = None
    failure: BriefingFailure | None = None

    @model_validator(mode="after")
    def _has_either_a_briefing_or_a_failure(self) -> "BriefingMessage":
        if (self.briefing_key is None) == (self.failure is None):
            raise ValueError("a message needs either a briefing key or a failure")
        return self
