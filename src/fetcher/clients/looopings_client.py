"""Looopings RSS adapter: returns the latest theme park articles with their editors' pick flag."""

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

import feedparser
import httpx

from src.shared.errors import PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.news import NewsItem

logger = logging.getLogger(__name__)

LOOOPINGS_FEED_URL = "https://www.looopings.nl/rss/"
LOOOPINGS_SOURCE = "Looopings"
OPERATION = "Looopings RSS"
REQUIRED_ENTRY_FIELDS = ("title", "link", "published_parsed")
EDITORIAL_TIP_FIELD = "looopings_editorialtip"
EDITORIAL_TIP_VALUE = "1"


@dataclass(frozen=True)
class LooopingsClientSettings:
    feed_url: str = LOOOPINGS_FEED_URL
    retry_policy: RetryPolicy = RetryPolicy()


class LooopingsClient:
    def __init__(self, http_client: httpx.Client, settings: LooopingsClientSettings) -> None:
        self._http_client = http_client
        self._settings = settings

    def fetch_headlines(self) -> list[NewsItem]:
        response = send_with_retry(
            lambda: self._http_client.get(self._settings.feed_url),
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


def _is_editorial_tip(entry: feedparser.FeedParserDict) -> bool:
    return str(entry.get(EDITORIAL_TIP_FIELD, "")).strip() == EDITORIAL_TIP_VALUE


def _to_news_item(entry: feedparser.FeedParserDict) -> NewsItem:
    return NewsItem(
        title=entry.title,
        source=LOOOPINGS_SOURCE,
        link=entry.link,
        published=datetime(*entry.published_parsed[:6], tzinfo=timezone.utc),
        is_editorial_tip=_is_editorial_tip(entry),
    )
