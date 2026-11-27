"""TheCatAPI adapter: returns one random cat picture for the briefing."""

from dataclasses import dataclass

import httpx
from pydantic import BaseModel, RootModel, ValidationError

from src.shared.errors import PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.cat import CatPicture

CAT_SEARCH_URL = "https://api.thecatapi.com/v1/images/search"
OPERATION = "Cat picture search"


@dataclass(frozen=True)
class CatClientSettings:
    search_url: str = CAT_SEARCH_URL
    retry_policy: RetryPolicy = RetryPolicy()


class CatClient:
    def __init__(self, http_client: httpx.Client, settings: CatClientSettings) -> None:
        self._http_client = http_client
        self._settings = settings

    def fetch_random_picture(self) -> CatPicture:
        response = send_with_retry(
            lambda: self._http_client.get(self._settings.search_url),
            OPERATION,
            self._settings.retry_policy,
        )
        try:
            images = _SearchResponse.model_validate_json(response.content).root
        except ValidationError as error:
            raise PayloadValidationError(OPERATION, str(error)) from error
        if not images:
            raise PayloadValidationError(OPERATION, "no cat images returned")
        image = images[0]
        return CatPicture(url=image.url, width=image.width, height=image.height)


class _Image(BaseModel):
    url: str
    width: int
    height: int


class _SearchResponse(RootModel[list[_Image]]):
    pass
