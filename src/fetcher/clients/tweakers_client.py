"""Tweakers news RSS adapter: returns the latest tech headlines, newest first."""

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlparse

import feedparser
import httpx

from src.shared.errors import PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.news import NewsItem

logger = logging.getLogger(__name__)

TWEAKERS_NEWS_FEED_URL = "https://tweakers.net/feeds/nieuws.xml"
TWEAKERS_SOURCE = "Tweakers"
TWEAKERS_HOST = "tweakers.net"
OPERATION = "Tweakers news RSS"
REQUIRED_ENTRY_FIELDS = ("title", "link", "published_parsed")


@dataclass(frozen=True)
class TweakersClientSettings:
    feed_url: str = TWEAKERS_NEWS_FEED_URL
    retry_policy: RetryPolicy = RetryPolicy()


class TweakersClient:
    def __init__(self, http_client: httpx.Client, settings: TweakersClientSettings) -> None:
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
        usable_entries = [entry for entry in feed.entries if _is_usable(entry)]
        skipped_count = len(feed.entries) - len(usable_entries)
        if skipped_count:
            logger.warning(
                "%s: skipped %d incomplete or off-site item(s)", OPERATION, skipped_count
            )
        return [_to_news_item(entry) for entry in usable_entries]


def _is_usable(entry: feedparser.FeedParserDict) -> bool:
    return _is_complete(entry) and _links_to_tweakers(entry.link)


def _is_complete(entry: feedparser.FeedParserDict) -> bool:
    return all(entry.get(field_name) for field_name in REQUIRED_ENTRY_FIELDS)


def _links_to_tweakers(link: str) -> bool:
    """Only Tweakers' own articles are kept, so no item can point to social media."""
    host = urlparse(link).hostname or ""
    return host == TWEAKERS_HOST or host.endswith(f".{TWEAKERS_HOST}")


def _to_news_item(entry: feedparser.FeedParserDict) -> NewsItem:
    return NewsItem(
        title=entry.title,
        source=TWEAKERS_SOURCE,
        link=entry.link,
        published=datetime(*entry.published_parsed[:6], tzinfo=timezone.utc),
    )
