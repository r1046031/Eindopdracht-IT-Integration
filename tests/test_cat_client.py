import httpx
import pytest

from src.fetcher.clients.cat_client import CatClient, CatClientSettings
from src.shared.errors import ExternalServiceError, PayloadValidationError
from src.shared.models.cat import CatPicture
from tests.conftest import create_http_client

SAMPLE_RESPONSE = [
    {"id": "dsc", "url": "https://cdn2.thecatapi.com/images/dsc.jpg", "width": 581, "height": 720}
]


def create_cat_client(handler, retry_policy) -> CatClient:
    return CatClient(create_http_client(handler), CatClientSettings(retry_policy=retry_policy))


def test_fetch_random_picture_maps_first_image(no_wait_retry_policy):
    client = create_cat_client(
        lambda _request: httpx.Response(200, json=SAMPLE_RESPONSE), no_wait_retry_policy
    )

    picture = client.fetch_random_picture()

    assert picture == CatPicture(
        url="https://cdn2.thecatapi.com/images/dsc.jpg", width=581, height=720
    )


def test_fetch_random_picture_rejects_empty_list(no_wait_retry_policy):
    client = create_cat_client(lambda _request: httpx.Response(200, json=[]), no_wait_retry_policy)

    with pytest.raises(PayloadValidationError, match="no cat images"):
        client.fetch_random_picture()


def test_fetch_random_picture_rejects_unexpected_payload(no_wait_retry_policy):
    client = create_cat_client(
        lambda _request: httpx.Response(200, json=[{"id": "no url"}]), no_wait_retry_policy
    )

    with pytest.raises(PayloadValidationError, match="Cat picture search"):
        client.fetch_random_picture()


def test_fetch_random_picture_retries_server_errors(no_wait_retry_policy):
    responses = iter([httpx.Response(503), httpx.Response(200, json=SAMPLE_RESPONSE)])

    picture = create_cat_client(
        lambda _request: next(responses), no_wait_retry_policy
    ).fetch_random_picture()

    assert picture.width == 581


def test_fetch_random_picture_does_not_retry_client_errors(no_wait_retry_policy):
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(400)

    with pytest.raises(ExternalServiceError, match="HTTP 400"):
        create_cat_client(handler, no_wait_retry_policy).fetch_random_picture()
    assert len(calls) == 1
