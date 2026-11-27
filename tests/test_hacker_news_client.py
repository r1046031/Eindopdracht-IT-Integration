from datetime import datetime, timezone

import httpx
import pytest

from src.fetcher.clients.hacker_news_client import HackerNewsClient, HackerNewsClientSettings
from src.shared.errors import ExternalServiceError, PayloadValidationError
from tests.conftest import create_http_client

SINCE = datetime(2026, 11, 29, 6, 0, tzinfo=timezone.utc)
SAMPLE_RESPONSE = {
    "hits": [
        {
            "objectID": "46001",
            "title": "A new Python release",
            "url": "https://python.example/release",
            "points": 412,
            "num_comments": 120,
            "created_at_i": 1796018400,
        },
        {
            "objectID": "46002",
            "title": "Ask HN: What are you working on?",
            "points": 95,
            "num_comments": 300,
            "created_at_i": 1796022000,
        },
    ]
}


def create_hacker_news_client(handler, retry_policy) -> HackerNewsClient:
    settings = HackerNewsClientSettings(retry_policy=retry_policy)
    return HackerNewsClient(create_http_client(handler), settings)


def test_fetch_stories_filters_on_creation_time(no_wait_retry_policy):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=SAMPLE_RESPONSE)

    create_hacker_news_client(handler, no_wait_retry_policy).fetch_stories_since(SINCE)

    params = requests[0].url.params
    assert params["tags"] == "story"
    assert params["numericFilters"] == f"created_at_i>{int(SINCE.timestamp())}"


def test_fetch_stories_maps_hits_with_url_and_points(no_wait_retry_policy):
    client = create_hacker_news_client(
        lambda _request: httpx.Response(200, json=SAMPLE_RESPONSE), no_wait_retry_policy
    )

    story = client.fetch_stories_since(SINCE)[0]

    assert story.title == "A new Python release"
    assert story.link == "https://python.example/release"
    assert story.points == 412
    assert story.source == "Hacker News"
    assert story.published == datetime.fromtimestamp(1796018400, timezone.utc)


def test_story_without_url_links_to_discussion(no_wait_retry_policy):
    client = create_hacker_news_client(
        lambda _request: httpx.Response(200, json=SAMPLE_RESPONSE), no_wait_retry_policy
    )

    ask_story = client.fetch_stories_since(SINCE)[1]

    assert ask_story.link == "https://news.ycombinator.com/item?id=46002"


def test_fetch_stories_rejects_unexpected_payload(no_wait_retry_policy):
    client = create_hacker_news_client(
        lambda _request: httpx.Response(200, json={"hits": [{"title": "no id"}]}),
        no_wait_retry_policy,
    )

    with pytest.raises(PayloadValidationError, match="Hacker News"):
        client.fetch_stories_since(SINCE)


def test_fetch_stories_retries_server_errors(no_wait_retry_policy):
    responses = iter([httpx.Response(502), httpx.Response(200, json=SAMPLE_RESPONSE)])

    stories = create_hacker_news_client(
        lambda _request: next(responses), no_wait_retry_policy
    ).fetch_stories_since(SINCE)

    assert len(stories) == 2


def test_fetch_stories_does_not_retry_client_errors(no_wait_retry_policy):
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(400)

    with pytest.raises(ExternalServiceError, match="HTTP 400"):
        create_hacker_news_client(handler, no_wait_retry_policy).fetch_stories_since(SINCE)
    assert len(calls) == 1
