from datetime import datetime, timedelta, timezone

from src.shared.advice.news_selector import select_theme_park_article, select_top_news
from src.shared.models.news import NewsItem

NOW = datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc)


def make_item(
    title: str, hours_ago: float, source: str = "HLN", is_editorial_tip: bool = False
) -> NewsItem:
    return NewsItem(
        title=title,
        source=source,
        link=f"https://news.example/{title}",
        published=NOW - timedelta(hours=hours_ago),
        is_editorial_tip=is_editorial_tip,
    )


def test_drops_items_older_than_24_hours():
    items = [make_item("fresh", 2), make_item("edge", 24), make_item("stale", 25)]

    titles = [item.title for item in select_top_news(items, NOW)]

    assert titles == ["fresh", "edge"]


def test_keeps_feed_order_and_takes_top_three():
    items = [make_item(f"story {number}", 1) for number in range(5)]

    titles = [item.title for item in select_top_news(items, NOW)]

    assert titles == ["story 0", "story 1", "story 2"]


def test_fewer_than_three_items_is_fine():
    assert [item.title for item in select_top_news([make_item("only", 1)], NOW)] == ["only"]
    assert select_top_news([], NOW) == []


def test_strips_source_suffix_from_title():
    item = make_item("Staking bij De Lijn - HLN", 1, source="HLN")

    assert select_top_news([item], NOW)[0].title == "Staking bij De Lijn"


def test_keeps_title_when_suffix_is_another_source():
    item = make_item("Vooruit - CD&V onderhandelen", 1, source="VRT NWS")

    assert select_top_news([item], NOW)[0].title == "Vooruit - CD&V onderhandelen"


def make_theme_park_item(title: str, hours_ago: float, is_editorial_tip: bool = False) -> NewsItem:
    return make_item(title, hours_ago, source="Looopings", is_editorial_tip=is_editorial_tip)


def select_theme_park_titles(items: list[NewsItem]) -> list[str]:
    return [item.title for item in select_theme_park_article(items, NOW)]


def test_theme_park_article_is_newest_recent_editorial_tip():
    items = [
        make_theme_park_item("newest", 1),
        make_theme_park_item("older tip", 10, is_editorial_tip=True),
        make_theme_park_item("newer tip", 5, is_editorial_tip=True),
    ]

    assert select_theme_park_titles(items) == ["newer tip"]


def test_theme_park_article_falls_back_to_newest_recent_item():
    items = [make_theme_park_item("older", 8), make_theme_park_item("newest", 2)]

    assert select_theme_park_titles(items) == ["newest"]


def test_theme_park_article_ignores_old_editorial_tip():
    items = [
        make_theme_park_item("old tip", 30, is_editorial_tip=True),
        make_theme_park_item("recent", 3),
    ]

    assert select_theme_park_titles(items) == ["recent"]


def test_theme_park_article_is_empty_without_recent_items():
    items = [make_theme_park_item("stale tip", 25, is_editorial_tip=True)]

    assert select_theme_park_titles(items) == []
    assert select_theme_park_titles([]) == []
