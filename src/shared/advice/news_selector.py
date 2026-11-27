"""Pick the top headlines of the last 24 hours."""

from datetime import datetime, timedelta

from src.shared.models.news import NewsItem

NEWS_WINDOW = timedelta(hours=24)
TOP_NEWS_COUNT = 3
SOURCE_SEPARATOR = " - "


def select_top_news(items: list[NewsItem], now: datetime) -> list[NewsItem]:
    """Recent items, highest points first; items without points keep their feed order."""
    recent_items = [item for item in items if now - item.published <= NEWS_WINDOW]
    ranked_items = sorted(recent_items, key=lambda item: -(item.points or 0))
    return [_without_source_suffix(item) for item in ranked_items[:TOP_NEWS_COUNT]]


def _without_source_suffix(item: NewsItem) -> NewsItem:
    """Google News titles end with " - <source>", which the briefing shows separately."""
    suffix = f"{SOURCE_SEPARATOR}{item.source}"
    if not item.source or not item.title.endswith(suffix):
        return item
    return item.model_copy(update={"title": item.title.removesuffix(suffix).strip()})
