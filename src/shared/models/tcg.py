from datetime import date

from pydantic import BaseModel, ConfigDict


class TcgSet(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    release_date: date | None = None


class SetReleaseNotice(BaseModel):
    """A set worth mentioning: newly listed in TCGdex, releasing within a week, or both."""

    model_config = ConfigDict(frozen=True)

    tcg_set: TcgSet
    is_new: bool
    days_until_release: int | None = None
