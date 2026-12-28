import httpx
import pytest

from src.fetcher.clients.meal_planner_client import (
    HEALTH_URL,
    MealPlannerClient,
    MealPlannerClientSettings,
)
from src.shared.models.api_status import ApiHealth, ApiStatus
from tests.conftest import create_http_client, local_time

CHECKED_AT = local_time(6, 45)


def check_status(handler, retry_policy) -> ApiStatus:
    client = MealPlannerClient(
        create_http_client(handler),
        MealPlannerClientSettings(retry_policy=retry_policy),
        clock=lambda: CHECKED_AT,
    )
    return client.check_status()


def test_status_up_is_live_at_the_time_of_the_check(no_wait_retry_policy):
    requested_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested_urls.append(str(request.url))
        return httpx.Response(200, json={"status": "UP"})

    status = check_status(handler, no_wait_retry_policy)

    assert status == ApiStatus(health=ApiHealth.LIVE, checked_at=CHECKED_AT)
    assert requested_urls == [HEALTH_URL]


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(503),
        httpx.Response(404),
        httpx.Response(200, json={"status": "DOWN"}),
        httpx.Response(200, json={"message": "no status"}),
        httpx.Response(200, text="<html>Maintenance</html>"),
        httpx.Response(200),
    ],
    ids=["server error", "client error", "status down", "no status", "not json", "empty"],
)
def test_an_unexpected_answer_means_having_problems(response, no_wait_retry_policy):
    status = check_status(lambda _request: response, no_wait_retry_policy)

    assert status == ApiStatus(health=ApiHealth.HAVING_PROBLEMS, checked_at=CHECKED_AT)


@pytest.mark.parametrize("error_type", [httpx.ReadTimeout, httpx.ConnectError])
def test_no_answer_after_every_retry_means_not_reachable(error_type, no_wait_retry_policy):
    calls: list[int] = []

    def handler(_request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise error_type("no answer")

    status = check_status(handler, no_wait_retry_policy)

    assert status == ApiStatus(health=ApiHealth.NOT_REACHABLE, checked_at=CHECKED_AT)
    assert len(calls) == no_wait_retry_policy.max_attempts


def test_an_api_that_answers_after_a_retry_is_live(no_wait_retry_policy):
    responses = iter([httpx.Response(503), httpx.Response(200, json={"status": "UP"})])

    status = check_status(lambda _request: next(responses), no_wait_retry_policy)

    assert status.health is ApiHealth.LIVE
