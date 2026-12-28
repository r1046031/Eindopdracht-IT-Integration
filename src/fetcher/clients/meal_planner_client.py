"""My Meal Planner adapter: checks whether the API of the other school task is live."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone

import httpx
from pydantic import BaseModel, ValidationError

from src.shared.errors import ExternalServiceError, ServiceUnreachableError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.api_status import ApiHealth, ApiStatus

HEALTH_URL = "https://ilonadefevere.com/api/health"
HEALTHY_STATUS = "UP"
OPERATION = "My Meal Planner health check"

logger = logging.getLogger(__name__)


def current_utc_time() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class MealPlannerClientSettings:
    health_url: str = HEALTH_URL
    retry_policy: RetryPolicy = RetryPolicy()


class MealPlannerClient:
    def __init__(
        self,
        http_client: httpx.Client,
        settings: MealPlannerClientSettings,
        clock: Callable[[], datetime] = current_utc_time,
    ) -> None:
        self._http_client = http_client
        self._settings = settings
        self._clock = clock

    def check_status(self) -> ApiStatus:
        """An API that is down is a result to show, so a failed request is never raised."""
        return ApiStatus(health=self._check_health(), checked_at=self._clock())

    def _check_health(self) -> ApiHealth:
        try:
            response = send_with_retry(
                lambda: self._http_client.get(self._settings.health_url),
                OPERATION,
                self._settings.retry_policy,
            )
        except ServiceUnreachableError as error:
            logger.warning("%s", error)
            return ApiHealth.NOT_REACHABLE
        except ExternalServiceError as error:
            logger.warning("%s", error)
            return ApiHealth.HAVING_PROBLEMS
        return _read_health(response)


class _HealthResponse(BaseModel):
    status: str


def _read_health(response: httpx.Response) -> ApiHealth:
    try:
        status = _HealthResponse.model_validate_json(response.content).status
    except ValidationError as error:
        logger.warning("%s returned an unexpected payload: %s", OPERATION, error)
        return ApiHealth.HAVING_PROBLEMS
    if status != HEALTHY_STATUS:
        logger.warning("%s returned status %r", OPERATION, status)
        return ApiHealth.HAVING_PROBLEMS
    return ApiHealth.LIVE
