from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NewsItem(BaseModel):
    """One headline. Points are only known for Hacker News stories."""

    model_config = ConfigDict(frozen=True)

    title: str
    source: str
    link: str
    published: datetime
    points: int | None = None
