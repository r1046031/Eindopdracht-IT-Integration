from datetime import datetime, timezone

import httpx
import pytest

from src.fetcher.clients.tweakers_client import TweakersClient, TweakersClientSettings
from src.shared.errors import ExternalServiceError, PayloadValidationError
from tests.conftest import create_http_client

SAMPLE_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Tweakers Nieuws</title>
<item>
  <title>Jolla wil tablet met Sailfish OS uitbrengen</title>
  <link>https://tweakers.net/nieuws/255866/jolla-wil-tablet.html</link>
  <pubDate>Mon, 30 Nov 2026 06:30:00 +0100</pubDate>
</item>
<item>
  <title>Nieuwe GPU aangekondigd</title>
  <link>https://tweakers.net/nieuws/255865/nieuwe-gpu.html</link>
  <pubDate>Sun, 29 Nov 2026 19:00:00 +0100</pubDate>
</item>
<item>
  <title>Item without a date</title>
  <link>https://tweakers.net/nieuws/255864/no-date.html</link>
</item>
<item>
  <title>Post on social media</title>
  <link>https://x.com/someone/status/123</link>
  <pubDate>Mon, 30 Nov 2026 07:00:00 +0100</pubDate>
</item>
</channel></rss>
"""


def create_tweakers_client(handler, retry_policy) -> TweakersClient:
    settings = TweakersClientSettings(retry_policy=retry_policy)
    return TweakersClient(create_http_client(handler), settings)


def serve_sample_feed(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, text=SAMPLE_FEED)


def test_fetch_headlines_requests_tweakers_news_feed(no_wait_retry_policy):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return serve_sample_feed(request)

    create_tweakers_client(handler, no_wait_retry_policy).fetch_headlines()

    assert str(requests[0].url) == "https://tweakers.net/feeds/nieuws.xml"


def test_fetch_headlines_maps_items_in_feed_order(no_wait_retry_policy):
    headlines = create_tweakers_client(serve_sample_feed, no_wait_retry_policy).fetch_headlines()

    assert [item.title for item in headlines] == [
        "Jolla wil tablet met Sailfish OS uitbrengen",
        "Nieuwe GPU aangekondigd",
    ]
    assert headlines[0].source == "Tweakers"
    assert headlines[0].link == "https://tweakers.net/nieuws/255866/jolla-wil-tablet.html"
    assert headlines[0].published == datetime(2026, 11, 30, 5, 30, tzinfo=timezone.utc)


def test_fetch_headlines_skips_items_without_date(no_wait_retry_policy):
    headlines = create_tweakers_client(serve_sample_feed, no_wait_retry_policy).fetch_headlines()

    assert "Item without a date" not in [item.title for item in headlines]


def test_fetch_headlines_only_keeps_tweakers_links(no_wait_retry_policy):
    headlines = create_tweakers_client(serve_sample_feed, no_wait_retry_policy).fetch_headlines()

    assert all(item.link.startswith("https://tweakers.net/") for item in headlines)


def test_fetch_headlines_rejects_malformed_feed(no_wait_retry_policy):
    client = create_tweakers_client(
        lambda _request: httpx.Response(200, text="<html><body>Cookie wall"),
        no_wait_retry_policy,
    )

    with pytest.raises(PayloadValidationError, match="Tweakers"):
        client.fetch_headlines()


def test_fetch_headlines_returns_empty_list_for_empty_feed(no_wait_retry_policy):
    empty_feed = '<?xml version="1.0"?><rss version="2.0"><channel><title>x</title></channel></rss>'
    client = create_tweakers_client(
        lambda _request: httpx.Response(200, text=empty_feed), no_wait_retry_policy
    )

    assert client.fetch_headlines() == []


def test_fetch_headlines_raises_on_http_error(no_wait_retry_policy):
    client = create_tweakers_client(lambda _request: httpx.Response(503), no_wait_retry_policy)

    with pytest.raises(ExternalServiceError, match="HTTP 503"):
        client.fetch_headlines()
