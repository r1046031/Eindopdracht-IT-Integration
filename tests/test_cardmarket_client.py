import httpx
import pytest

from src.fetcher.clients.cardmarket_client import CardmarketClient, CardmarketClientSettings
from src.shared.errors import ExternalServiceError, PayloadValidationError
from tests.conftest import create_http_client

LOTAD_ID = 871525
TRIMMED_PRICE_GUIDE = {
    "version": 1,
    "createdAt": "2026-11-30T02:47:12+0100",
    "priceGuides": [
        {"idProduct": 273619, "avg": 1.2, "low": 0.05, "trend": 0.9},
        {"idProduct": LOTAD_ID, "avg": 20, "low": 17.5, "trend": 18.62},
    ],
}


def create_cardmarket_client(handler, retry_policy) -> CardmarketClient:
    settings = CardmarketClientSettings(retry_policy=retry_policy)
    return CardmarketClient(create_http_client(handler), settings)


def serve(payload: dict):
    return lambda _request: httpx.Response(200, json=payload)


def test_returns_entry_with_lowest_price_when_listed(no_wait_retry_policy):
    client = create_cardmarket_client(serve(TRIMMED_PRICE_GUIDE), no_wait_retry_policy)

    entry = client.get_price_guide_entry(LOTAD_ID)

    assert entry.product_id == LOTAD_ID
    assert entry.lowest_price_eur == 17.5


def test_null_low_means_no_lowest_price(no_wait_retry_policy):
    sold_out = {"priceGuides": [{"idProduct": LOTAD_ID, "avg": 20, "low": None}]}
    client = create_cardmarket_client(serve(sold_out), no_wait_retry_policy)

    entry = client.get_price_guide_entry(LOTAD_ID)

    assert entry.lowest_price_eur is None


def test_returns_none_when_product_is_missing(no_wait_retry_policy):
    client = create_cardmarket_client(serve(TRIMMED_PRICE_GUIDE), no_wait_retry_policy)

    assert client.get_price_guide_entry(999999) is None


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="<html>Access denied</html>"),
        httpx.Response(200, json=["not", "an", "object"]),
        httpx.Response(200, json={"version": 1}),
        httpx.Response(200, json={"priceGuides": [{"idProduct": LOTAD_ID, "low": "cheap"}]}),
    ],
)
def test_rejects_unexpected_payload(response, no_wait_retry_policy):
    client = create_cardmarket_client(lambda _request: response, no_wait_retry_policy)

    with pytest.raises(PayloadValidationError, match="Cardmarket"):
        client.get_price_guide_entry(LOTAD_ID)


def test_raises_after_repeated_server_errors(no_wait_retry_policy):
    client = create_cardmarket_client(lambda _request: httpx.Response(503), no_wait_retry_policy)

    with pytest.raises(ExternalServiceError, match="3 attempt"):
        client.get_price_guide_entry(LOTAD_ID)


def test_does_not_retry_forbidden(no_wait_retry_policy):
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(403)

    with pytest.raises(ExternalServiceError, match="HTTP 403"):
        create_cardmarket_client(handler, no_wait_retry_policy).get_price_guide_entry(LOTAD_ID)
    assert len(calls) == 1
