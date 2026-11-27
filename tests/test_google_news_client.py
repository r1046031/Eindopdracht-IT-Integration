from datetime import datetime, timezone

import httpx
import pytest

from src.fetcher.clients.google_news_client import GoogleNewsClient, GoogleNewsClientSettings
from src.shared.errors import ExternalServiceError, PayloadValidationError
from tests.conftest import create_http_client

SAMPLE_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Voorpaginanieuws - Google Nieuws</title>
<item>
  <title>Nieuwe tramlijn in Gent opent - VRT NWS</title>
  <link>https://news.google.com/rss/articles/abc</link>
  <pubDate>Mon, 30 Nov 2026 05:30:00 GMT</pubDate>
  <source url="https://www.vrt.be">VRT NWS</source>
</item>
<item>
  <title>Staking bij De Lijn - HLN</title>
  <link>https://news.google.com/rss/articles/def</link>
  <pubDate>Sun, 29 Nov 2026 18:00:00 GMT</pubDate>
  <source url="https://www.hln.be">HLN</source>
</item>
<item>
  <title>Item without a date - Nieuwsblad</title>
  <link>https://news.google.com/rss/articles/ghi</link>
</item>
</channel></rss>
"""


def create_google_news_client(handler, retry_policy) -> GoogleNewsClient:
    settings = GoogleNewsClientSettings(retry_policy=retry_policy)
    return GoogleNewsClient(create_http_client(handler), settings)


def test_fetch_headlines_requests_belgian_dutch_feed(no_wait_retry_policy):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, text=SAMPLE_FEED)

    create_google_news_client(handler, no_wait_retry_policy).fetch_headlines()

    params = requests[0].url.params
    assert (params["hl"], params["gl"], params["ceid"]) == ("nl", "BE", "BE:nl")


def test_fetch_headlines_maps_items_in_feed_order(no_wait_retry_policy):
    client = create_google_news_client(
        lambda _request: httpx.Response(200, text=SAMPLE_FEED), no_wait_retry_policy
    )

    headlines = client.fetch_headlines()

    assert [item.source for item in headlines] == ["VRT NWS", "HLN"]
    assert headlines[0].title == "Nieuwe tramlijn in Gent opent - VRT NWS"
    assert headlines[0].link == "https://news.google.com/rss/articles/abc"
    assert headlines[0].published == datetime(2026, 11, 30, 5, 30, tzinfo=timezone.utc)
    assert headlines[0].points is None


def test_fetch_headlines_skips_items_without_date(no_wait_retry_policy):
    client = create_google_news_client(
        lambda _request: httpx.Response(200, text=SAMPLE_FEED), no_wait_retry_policy
    )

    titles = [item.title for item in client.fetch_headlines()]

    assert "Item without a date - Nieuwsblad" not in titles


def test_fetch_headlines_rejects_malformed_feed(no_wait_retry_policy):
    client = create_google_news_client(
        lambda _request: httpx.Response(200, text="<html><body>Consent page"),
        no_wait_retry_policy,
    )

    with pytest.raises(PayloadValidationError, match="Google News"):
        client.fetch_headlines()


def test_fetch_headlines_returns_empty_list_for_empty_feed(no_wait_retry_policy):
    empty_feed = '<?xml version="1.0"?><rss version="2.0"><channel><title>x</title></channel></rss>'
    client = create_google_news_client(
        lambda _request: httpx.Response(200, text=empty_feed), no_wait_retry_policy
    )

    assert client.fetch_headlines() == []


def test_fetch_headlines_raises_on_http_error(no_wait_retry_policy):
    client = create_google_news_client(lambda _request: httpx.Response(503), no_wait_retry_policy)

    with pytest.raises(ExternalServiceError, match="HTTP 503"):
        client.fetch_headlines()
