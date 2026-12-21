from datetime import datetime, timezone

import httpx
import pytest

from src.fetcher.clients.looopings_client import LooopingsClient, LooopingsClientSettings
from src.shared.errors import ExternalServiceError, PayloadValidationError
from tests.conftest import create_http_client

SAMPLE_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:looopings="https://www.looopings.nl/rss/">
<channel><title>Looopings</title>
<item>
  <title>Plopsaland laat bezoekers zelf taal van pretparkshow kiezen</title>
  <link>https://www.looopings.nl/weblog/35314/Plopsaland.html</link>
  <pubDate>Mon, 21 Dec 2026 17:52:00 +0100</pubDate>
  <description>Teaser</description>
  <enclosure url="https://www.looopings.nl/img/35314.jpg" type="image/jpeg" length="0"/>
  <looopings:editorialTip>0</looopings:editorialTip>
</item>
<item>
  <title>Jurassic Park in Disneyland Paris?</title>
  <link>https://www.looopings.nl/weblog/35325/Jurassic-Park.html</link>
  <pubDate>Mon, 21 Dec 2026 16:38:00 +0100</pubDate>
  <looopings:editorialTip>1</looopings:editorialTip>
</item>
<item>
  <title>Item without a tip flag</title>
  <link>https://www.looopings.nl/weblog/35300/No-flag.html</link>
  <pubDate>Mon, 21 Dec 2026 10:00:00 +0100</pubDate>
</item>
<item>
  <title>Item without a date</title>
  <link>https://www.looopings.nl/weblog/35299/No-date.html</link>
  <looopings:editorialTip>1</looopings:editorialTip>
</item>
</channel></rss>
"""


def create_looopings_client(handler, retry_policy) -> LooopingsClient:
    settings = LooopingsClientSettings(retry_policy=retry_policy)
    return LooopingsClient(create_http_client(handler), settings)


def serve_sample_feed(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, text=SAMPLE_FEED)


def test_fetch_headlines_requests_looopings_feed_with_trailing_slash(no_wait_retry_policy):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return serve_sample_feed(request)

    create_looopings_client(handler, no_wait_retry_policy).fetch_headlines()

    assert str(requests[0].url) == "https://www.looopings.nl/rss/"


def test_fetch_headlines_maps_items_in_feed_order(no_wait_retry_policy):
    headlines = create_looopings_client(serve_sample_feed, no_wait_retry_policy).fetch_headlines()

    assert [item.title for item in headlines] == [
        "Plopsaland laat bezoekers zelf taal van pretparkshow kiezen",
        "Jurassic Park in Disneyland Paris?",
        "Item without a tip flag",
    ]
    assert headlines[0].source == "Looopings"
    assert headlines[0].link == "https://www.looopings.nl/weblog/35314/Plopsaland.html"
    assert headlines[0].published == datetime(2026, 12, 21, 16, 52, tzinfo=timezone.utc)


def test_fetch_headlines_keeps_editorial_tip_flag(no_wait_retry_policy):
    headlines = create_looopings_client(serve_sample_feed, no_wait_retry_policy).fetch_headlines()

    assert [item.is_editorial_tip for item in headlines] == [False, True, False]


def test_fetch_headlines_skips_items_without_date(no_wait_retry_policy):
    headlines = create_looopings_client(serve_sample_feed, no_wait_retry_policy).fetch_headlines()

    assert "Item without a date" not in [item.title for item in headlines]


def test_fetch_headlines_rejects_malformed_feed(no_wait_retry_policy):
    client = create_looopings_client(
        lambda _request: httpx.Response(200, text="<html><body>Not found"),
        no_wait_retry_policy,
    )

    with pytest.raises(PayloadValidationError, match="Looopings"):
        client.fetch_headlines()


def test_fetch_headlines_returns_empty_list_for_empty_feed(no_wait_retry_policy):
    empty_feed = '<?xml version="1.0"?><rss version="2.0"><channel><title>x</title></channel></rss>'
    client = create_looopings_client(
        lambda _request: httpx.Response(200, text=empty_feed), no_wait_retry_policy
    )

    assert client.fetch_headlines() == []


def test_fetch_headlines_raises_on_http_error(no_wait_retry_policy):
    client = create_looopings_client(lambda _request: httpx.Response(404), no_wait_retry_policy)

    with pytest.raises(ExternalServiceError, match="HTTP 404"):
        client.fetch_headlines()
