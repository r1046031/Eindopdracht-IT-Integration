"""TCGdex adapter: returns every Pokémon TCG set with its release date in one GraphQL call.

The REST set list has no release dates, and date filters do not work on sets,
so the client fetches all sets and the caller filters in Python.
"""

from dataclasses import dataclass
from datetime import date

import httpx
from pydantic import BaseModel, Field, ValidationError

from src.shared.errors import ExternalServiceError, PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.tcg import TcgSet

TCGDEX_GRAPHQL_URL = "https://api.tcgdex.net/v2/graphql"
TCGDEX_LANGUAGE = "en"
SETS_QUERY = "{ sets { id name releaseDate } }"
OPERATION = "TCGdex set list"


@dataclass(frozen=True)
class TcgdexClientSettings:
    graphql_url: str = TCGDEX_GRAPHQL_URL
    language: str = TCGDEX_LANGUAGE
    retry_policy: RetryPolicy = RetryPolicy()


class TcgdexClient:
    def __init__(self, http_client: httpx.Client, settings: TcgdexClientSettings) -> None:
        self._http_client = http_client
        self._settings = settings

    def list_sets(self) -> list[TcgSet]:
        response = send_with_retry(
            lambda: self._http_client.post(
                self._settings.graphql_url,
                params={"lang": self._settings.language},
                json={"query": SETS_QUERY},
            ),
            OPERATION,
            self._settings.retry_policy,
        )
        try:
            payload = _GraphQlResponse.model_validate_json(response.content)
        except ValidationError as error:
            raise PayloadValidationError(OPERATION, str(error)) from error
        if payload.errors:
            raise ExternalServiceError(
                OPERATION, "GraphQL error", log_details=payload.errors[0].message
            )
        if payload.data is None:
            raise PayloadValidationError(OPERATION, "the response has no data")
        return [_to_tcg_set(raw_set) for raw_set in payload.data.sets]


class _Set(BaseModel):
    id: str
    name: str
    release_date: date | None = Field(default=None, alias="releaseDate")


class _Data(BaseModel):
    sets: list[_Set]


class _GraphQlError(BaseModel):
    message: str = "unknown error"


class _GraphQlResponse(BaseModel):
    data: _Data | None = None
    errors: list[_GraphQlError] = []


def _to_tcg_set(raw_set: _Set) -> TcgSet:
    return TcgSet(id=raw_set.id, name=raw_set.name, release_date=raw_set.release_date)
