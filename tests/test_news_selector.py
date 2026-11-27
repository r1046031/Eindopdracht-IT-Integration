from datetime import datetime, timedelta, timezone

from src.shared.advice.news_selector import select_top_news
from src.shared.models.news import NewsItem

NOW = datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc)


def make_item(
    title: str, hours_ago: float, source: str = "HLN", points: int | None = None
) -> NewsItem:
    return NewsItem(
        title=title,
        source=source,
        link=f"https://news.example/{title}",
        published=NOW - timedelta(hours=hours_ago),
        points=points,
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


def test_ranks_by_points_when_present():
    items = [
        make_item("low", 1, "Hacker News", points=40),
        make_item("top", 3, "Hacker News", points=900),
        make_item("mid", 2, "Hacker News", points=300),
        make_item("tiny", 2, "Hacker News", points=5),
    ]

    titles = [item.title for item in select_top_news(items, NOW)]

    assert titles == ["top", "mid", "low"]


def test_strips_source_suffix_from_title():
    item = make_item("Staking bij De Lijn - HLN", 1, source="HLN")

    assert select_top_news([item], NOW)[0].title == "Staking bij De Lijn"


def test_keeps_title_when_suffix_is_another_source():
    item = make_item("Vooruit - CD&V onderhandelen", 1, source="VRT NWS")

    assert select_top_news([item], NOW)[0].title == "Vooruit - CD&V onderhandelen"
