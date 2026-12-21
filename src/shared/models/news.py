from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NewsItem(BaseModel):
    """One headline from a news feed."""

    model_config = ConfigDict(frozen=True)

    title: str
    source: str
    link: str
    published: datetime
    is_editorial_tip: bool = False
