"""Hacker News adapter (Algolia search API): returns the stories posted since a moment."""

from dataclasses import dataclass
from datetime import datetime, timezone

import httpx
from pydantic import BaseModel, ValidationError

from src.shared.errors import PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.news import NewsItem

HACKER_NEWS_SEARCH_URL = "https://hn.algolia.com/api/v1/search"
HACKER_NEWS_ITEM_URL = "https://news.ycombinator.com/item?id={story_id}"
HACKER_NEWS_SOURCE = "Hacker News"
OPERATION = "Hacker News search"
# More hits than the briefing shows, so sorting by points in Python never misses a top story.
STORY_HIT_COUNT = 20


@dataclass(frozen=True)
class HackerNewsClientSettings:
    search_url: str = HACKER_NEWS_SEARCH_URL
    retry_policy: RetryPolicy = RetryPolicy()


class HackerNewsClient:
    def __init__(self, http_client: httpx.Client, settings: HackerNewsClientSettings) -> None:
        self._http_client = http_client
        self._settings = settings

    def fetch_stories_since(self, since: datetime) -> list[NewsItem]:
        response = send_with_retry(
            lambda: self._http_client.get(
                self._settings.search_url,
                params={
                    "tags": "story",
                    "numericFilters": f"created_at_i>{int(since.timestamp())}",
                    "hitsPerPage": STORY_HIT_COUNT,
                },
            ),
            OPERATION,
            self._settings.retry_policy,
        )
        try:
            payload = _SearchResponse.model_validate_json(response.content)
        except ValidationError as error:
            raise PayloadValidationError(OPERATION, str(error)) from error
        return [_to_news_item(hit) for hit in payload.hits]


class _Hit(BaseModel):
    objectID: str
    title: str
    url: str | None = None
    points: int = 0
    created_at_i: int


class _SearchResponse(BaseModel):
    hits: list[_Hit]


def _to_news_item(hit: _Hit) -> NewsItem:
    """Ask HN posts have no url, so they link to their discussion page."""
    return NewsItem(
        title=hit.title,
        source=HACKER_NEWS_SOURCE,
        link=hit.url or HACKER_NEWS_ITEM_URL.format(story_id=hit.objectID),
        published=datetime.fromtimestamp(hit.created_at_i, timezone.utc),
        points=hit.points,
    )
