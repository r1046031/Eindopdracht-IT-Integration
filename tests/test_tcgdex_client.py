import json
from datetime import date

import httpx
import pytest

from src.fetcher.clients.tcgdex_client import TcgdexClient, TcgdexClientSettings
from src.shared.errors import ExternalServiceError, PayloadValidationError
from tests.conftest import create_http_client

SAMPLE_RESPONSE = {
    "data": {
        "sets": [
            {"id": "base1", "name": "Base Set", "releaseDate": "1999-01-09"},
            {"id": "me06", "name": "Delta Reign", "releaseDate": "2026-11-06"},
            {"id": "me07", "name": "Future Set", "releaseDate": None},
        ]
    }
}


def create_tcgdex_client(handler, retry_policy) -> TcgdexClient:
    return TcgdexClient(create_http_client(handler), TcgdexClientSettings(retry_policy=retry_policy))


def test_list_sets_posts_graphql_query_in_english(no_wait_retry_policy):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=SAMPLE_RESPONSE)

    create_tcgdex_client(handler, no_wait_retry_policy).list_sets()

    assert requests[0].method == "POST"
    assert requests[0].url.params["lang"] == "en"
    assert "releaseDate" in json.loads(requests[0].content)["query"]


def test_list_sets_maps_sets_with_release_dates(no_wait_retry_policy):
    client = create_tcgdex_client(
        lambda _request: httpx.Response(200, json=SAMPLE_RESPONSE), no_wait_retry_policy
    )

    sets = client.list_sets()

    assert [tcg_set.id for tcg_set in sets] == ["base1", "me06", "me07"]
    assert sets[1].name == "Delta Reign"
    assert sets[1].release_date == date(2026, 11, 6)
    assert sets[2].release_date is None


def test_graphql_errors_in_ok_response_are_a_failure(no_wait_retry_policy):
    error_response = {"errors": [{"message": 'Cannot query field "nope"'}], "data": None}
    client = create_tcgdex_client(
        lambda _request: httpx.Response(200, json=error_response), no_wait_retry_policy
    )

    with pytest.raises(ExternalServiceError, match="GraphQL error: Cannot query") as raised:
        client.list_sets()
    assert raised.value.public_reason == "GraphQL error after 1 attempt"


def test_list_sets_rejects_unexpected_payload(no_wait_retry_policy):
    client = create_tcgdex_client(
        lambda _request: httpx.Response(200, json={"data": {"sets": [{"id": 1}]}}),
        no_wait_retry_policy,
    )

    with pytest.raises(PayloadValidationError, match="TCGdex"):
        client.list_sets()


def test_list_sets_gives_up_after_repeated_server_errors(no_wait_retry_policy):
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(500)

    with pytest.raises(ExternalServiceError, match="HTTP 500"):
        create_tcgdex_client(handler, no_wait_retry_policy).list_sets()
    assert len(calls) == 3


def test_list_sets_does_not_retry_not_found(no_wait_retry_policy):
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(404)

    with pytest.raises(ExternalServiceError, match="HTTP 404"):
        create_tcgdex_client(handler, no_wait_retry_policy).list_sets()
    assert len(calls) == 1
