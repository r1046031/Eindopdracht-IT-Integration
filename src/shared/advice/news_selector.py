"""Pick the top headlines and the theme park article of the last 24 hours."""

from collections.abc import Iterable
from datetime import datetime, timedelta

from src.shared.models.news import NewsItem

NEWS_WINDOW = timedelta(hours=24)
TOP_NEWS_COUNT = 3
SOURCE_SEPARATOR = " - "


def select_top_news(items: list[NewsItem], now: datetime) -> list[NewsItem]:
    """Recent items in their feed order; the feeds already put the top headlines first."""
    recent_items = [item for item in items if _is_recent(item, now)]
    return [_without_source_suffix(item) for item in recent_items[:TOP_NEWS_COUNT]]


def select_theme_park_article(items: list[NewsItem], now: datetime) -> list[NewsItem]:
    """The newest recent editors' pick, else the newest recent item; empty when none is recent.

    The feed has no popularity data, so the editors' pick stands in for the most-read article.
    """
    recent_items = _newest_first(item for item in items if _is_recent(item, now))
    editorial_tips = [item for item in recent_items if item.is_editorial_tip]
    candidates = editorial_tips or recent_items
    return candidates[:1]


def _is_recent(item: NewsItem, now: datetime) -> bool:
    return now - item.published <= NEWS_WINDOW


def _newest_first(items: Iterable[NewsItem]) -> list[NewsItem]:
    return sorted(items, key=lambda item: item.published, reverse=True)


def _without_source_suffix(item: NewsItem) -> NewsItem:
    """Google News titles end with " - <source>", which the briefing shows separately."""
    suffix = f"{SOURCE_SEPARATOR}{item.source}"
    if not item.source or not item.title.endswith(suffix):
        return item
    return item.model_copy(update={"title": item.title.removesuffix(suffix).strip()})
