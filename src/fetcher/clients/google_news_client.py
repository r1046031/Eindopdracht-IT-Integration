"""Google News RSS adapter: returns the Belgian front-page headlines in Google's order."""

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

import feedparser
import httpx

from src.shared.errors import PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.news import NewsItem

logger = logging.getLogger(__name__)

GOOGLE_NEWS_BELGIUM_FEED_URL = "https://news.google.com/rss"
GOOGLE_NEWS_BELGIUM_PARAMS = {"hl": "nl", "gl": "BE", "ceid": "BE:nl"}
OPERATION = "Google News Belgium RSS"
REQUIRED_ENTRY_FIELDS = ("title", "link", "published_parsed")


@dataclass(frozen=True)
class GoogleNewsClientSettings:
    feed_url: str = GOOGLE_NEWS_BELGIUM_FEED_URL
    retry_policy: RetryPolicy = RetryPolicy()


class GoogleNewsClient:
    def __init__(self, http_client: httpx.Client, settings: GoogleNewsClientSettings) -> None:
        self._http_client = http_client
        self._settings = settings

    def fetch_headlines(self) -> list[NewsItem]:
        response = send_with_retry(
            lambda: self._http_client.get(
                self._settings.feed_url, params=GOOGLE_NEWS_BELGIUM_PARAMS
            ),
            OPERATION,
            self._settings.retry_policy,
        )
        feed = feedparser.parse(response.content)
        if feed.bozo and not feed.entries:
            raise PayloadValidationError(OPERATION, "the response is not a readable RSS feed")
        complete_entries = [entry for entry in feed.entries if _is_complete(entry)]
        skipped_count = len(feed.entries) - len(complete_entries)
        if skipped_count:
            logger.warning("%s: skipped %d incomplete item(s)", OPERATION, skipped_count)
        return [_to_news_item(entry) for entry in complete_entries]


def _is_complete(entry: feedparser.FeedParserDict) -> bool:
    return all(entry.get(field_name) for field_name in REQUIRED_ENTRY_FIELDS)


def _to_news_item(entry: feedparser.FeedParserDict) -> NewsItem:
    """Titles keep their " - <source>" suffix here; the news selector strips it."""
    source = entry.get("source", {}).get("title", "")
    return NewsItem(
        title=entry.title,
        source=source,
        link=entry.link,
        published=datetime(*entry.published_parsed[:6], tzinfo=timezone.utc),
    )
