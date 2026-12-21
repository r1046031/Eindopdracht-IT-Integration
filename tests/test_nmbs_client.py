from datetime import timedelta

import httpx
import pytest

from src.fetcher.clients.nmbs_client import NmbsClient, NmbsClientSettings
from src.shared.models.commute import DisturbanceKind
from src.shared.errors import ExternalServiceError, PayloadValidationError
from tests.conftest import create_http_client, local_time, read_fixture


def create_nmbs_client(handler, retry_policy) -> NmbsClient:
    return NmbsClient(create_http_client(handler), NmbsClientSettings(retry_policy=retry_policy))


def test_fetch_connections_sends_arrival_query_and_maps_trains(no_wait_retry_policy):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=read_fixture("irail_connections.json"))

    connections = create_nmbs_client(handler, no_wait_retry_policy).fetch_connections_arriving_by(
        "Brugge", "Kortrijk", local_time(8, 15)
    )

    params = requests[0].url.params
    assert (params["from"], params["to"]) == ("Brugge", "Kortrijk")
    assert (params["date"], params["time"], params["timesel"]) == ("301126", "0815", "arrival")
    assert connections[0].train_name == "IC 1808"
    assert connections[0].departure.scheduled_time == local_time(7, 24)
    assert connections[0].departure.platform == "5"
    assert connections[0].arrival.scheduled_time == local_time(8, 0)
    assert connections[1].arrival.delay == timedelta(minutes=5)
    assert connections[1].arrival.expected_time == local_time(9, 5)


def test_fetch_connections_marks_canceled_trains(no_wait_retry_policy):
    payload = read_fixture("irail_connections.json").replace(b'"canceled": "0"', b'"canceled": "1"', 1)

    connections = create_nmbs_client(
        lambda _request: httpx.Response(200, content=payload), no_wait_retry_policy
    ).fetch_connections_arriving_by("Brugge", "Kortrijk", local_time(8, 15))

    assert connections[0].is_canceled
    assert not connections[1].is_canceled


def test_fetch_connections_returns_empty_list_when_no_connections(no_wait_retry_policy):
    connections = create_nmbs_client(
        lambda _request: httpx.Response(200, json={"connection": []}), no_wait_retry_policy
    ).fetch_connections_arriving_by("Brugge", "Kortrijk", local_time(8, 15))

    assert connections == []


def test_fetch_connections_rejects_unexpected_payload(no_wait_retry_policy):
    client = create_nmbs_client(
        lambda _request: httpx.Response(200, json={"connection": [{"oops": 1}]}),
        no_wait_retry_policy,
    )

    with pytest.raises(PayloadValidationError):
        client.fetch_connections_arriving_by("Brugge", "Kortrijk", local_time(8, 15))


def test_fetch_connections_gives_up_after_repeated_bad_gateway(no_wait_retry_policy):
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(502)

    with pytest.raises(ExternalServiceError, match="HTTP 502"):
        create_nmbs_client(handler, no_wait_retry_policy).fetch_connections_arriving_by(
            "Brugge", "Kortrijk", local_time(8, 15)
        )
    assert len(calls) == 3


def test_fetch_disturbances_sends_feed_query_and_maps_entries(no_wait_retry_policy):
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, content=read_fixture("irail_disturbances.json"))

    disturbances = create_nmbs_client(handler, no_wait_retry_policy).fetch_disturbances()

    assert requests[0].url.path == "/disturbances/"
    assert (requests[0].url.params["format"], requests[0].url.params["lang"]) == ("json", "en")
    assert [disturbance.title for disturbance in disturbances] == [
        "Brugge - Kortrijk: signal failure",
        "Brux./Brus.-Luxemb. - Ottignies",
    ]
    assert disturbances[0].kind == DisturbanceKind.DISTURBANCE
    assert disturbances[0].published_at == local_time(7, 0)
    assert disturbances[0].link == "https://www.belgiantrain.be/en/travel-info/current-traffic"
    assert disturbances[1].kind == DisturbanceKind.PLANNED_WORK


def test_fetch_disturbances_returns_empty_list_when_network_is_quiet(no_wait_retry_policy):
    disturbances = create_nmbs_client(
        lambda _request: httpx.Response(200, json={"disturbance": []}), no_wait_retry_policy
    ).fetch_disturbances()

    assert disturbances == []


def test_fetch_disturbances_rejects_unexpected_payload(no_wait_retry_policy):
    client = create_nmbs_client(
        lambda _request: httpx.Response(200, json={"disturbance": [{"title": "No type"}]}),
        no_wait_retry_policy,
    )

    with pytest.raises(PayloadValidationError):
        client.fetch_disturbances()


def test_fetch_disturbances_retries_after_server_error(no_wait_retry_policy):
    responses = iter(
        [httpx.Response(503), httpx.Response(200, content=read_fixture("irail_disturbances.json"))]
    )

    disturbances = create_nmbs_client(
        lambda _request: next(responses), no_wait_retry_policy
    ).fetch_disturbances()

    assert len(disturbances) == 2
