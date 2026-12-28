import httpx
import pytest

from src.shared.errors import ExternalServiceError, ServiceUnreachableError
from src.shared.http_retry import send_with_retry

SECRET_URL = "https://calendar.example/dummy-secret"


@pytest.mark.parametrize(
    "error",
    [
        httpx.TooManyRedirects(f"Exceeded redirects for {SECRET_URL}"),
        httpx.DecodingError(f"Unreadable response from {SECRET_URL}"),
        httpx.InvalidURL(f"Invalid URL {SECRET_URL}"),
    ],
)
def test_permanent_request_failure_is_not_retried_and_hides_the_url(error, no_wait_retry_policy):
    calls: list[int] = []

    def send_request() -> httpx.Response:
        calls.append(1)
        raise error

    with pytest.raises(ExternalServiceError) as raised:
        send_with_retry(send_request, "School calendar download", no_wait_retry_policy)

    assert len(calls) == 1
    assert raised.value.public_reason == f"{type(error).__name__} after 1 attempt"
    assert "dummy-secret" not in str(raised.value)


def test_timeouts_are_retried_before_failing(no_wait_retry_policy):
    calls: list[int] = []

    def send_request() -> httpx.Response:
        calls.append(1)
        raise httpx.ConnectTimeout("timed out")

    with pytest.raises(ServiceUnreachableError) as raised:
        send_with_retry(send_request, "Weather", no_wait_retry_policy)

    assert len(calls) == 3
    assert raised.value.public_reason == "ConnectTimeout after 3 attempts"


def test_an_error_status_is_an_answer_so_the_service_is_not_unreachable(no_wait_retry_policy):
    with pytest.raises(ExternalServiceError) as raised:
        send_with_retry(lambda: httpx.Response(503), "Weather", no_wait_retry_policy)

    assert not isinstance(raised.value, ServiceUnreachableError)
    assert raised.value.public_reason == "HTTP 503 after 3 attempts"
