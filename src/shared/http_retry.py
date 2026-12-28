"""One bounded retry policy for every outgoing call, and the HTTP helper that uses it."""

import logging
import random
import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx

from src.shared.errors import ExternalServiceError, ServiceUnreachableError

logger = logging.getLogger(__name__)

HTTP_OK = 200
HTTP_TOO_MANY_REQUESTS = 429
HTTP_SERVER_ERROR = 500


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    base_delay_seconds: float = 1.0
    sleep: Callable[[float], None] = time.sleep


def send_with_retry(
    send_request: Callable[[], httpx.Response],
    operation: str,
    policy: RetryPolicy = RetryPolicy(),
) -> httpx.Response:
    """Send a request, retrying only timeouts, connection errors, 429 and 5xx.

    Every other failed request, such as too many redirects, fails at once.
    No answer on the last attempt raises ServiceUnreachableError.
    Log messages name the operation only, never the URL, because URLs can carry secrets.
    """
    for attempt in range(1, policy.max_attempts + 1):
        is_last_attempt = attempt == policy.max_attempts
        try:
            response = send_request()
        except httpx.TransportError as error:
            reason = type(error).__name__
            if is_last_attempt:
                raise ServiceUnreachableError(operation, reason, attempt) from error
            wait_before_retry(operation, reason, attempt, policy)
            continue
        except (httpx.RequestError, httpx.InvalidURL) as error:
            raise ExternalServiceError(operation, type(error).__name__, attempt) from error

        if response.status_code == HTTP_OK:
            return response
        reason = f"HTTP {response.status_code}"
        if not _is_transient(response.status_code) or is_last_attempt:
            logger.error("%s failed with %s on attempt %d", operation, reason, attempt)
            raise ExternalServiceError(operation, reason, attempt)
        wait_before_retry(operation, reason, attempt, policy, _retry_after_seconds(response))

    raise ExternalServiceError(operation, "no attempts were made", 0)


def _is_transient(status_code: int) -> bool:
    return status_code == HTTP_TOO_MANY_REQUESTS or status_code >= HTTP_SERVER_ERROR


def _retry_after_seconds(response: httpx.Response) -> float | None:
    header_value = response.headers.get("Retry-After", "")
    return float(header_value) if header_value.isdigit() else None


def wait_before_retry(
    operation: str,
    reason: str,
    attempt: int,
    policy: RetryPolicy,
    retry_after_seconds: float | None = None,
) -> None:
    """Log the failed attempt, then wait: as long as the server asks, else a growing delay."""
    backoff_seconds = policy.base_delay_seconds * 2 ** (attempt - 1)
    jitter_seconds = random.uniform(0, policy.base_delay_seconds)
    delay_seconds = retry_after_seconds or backoff_seconds + jitter_seconds
    logger.warning("%s failed with %s on attempt %d, retrying", operation, reason, attempt)
    policy.sleep(delay_seconds)
