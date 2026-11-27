"""Cardmarket price guide adapter: returns one product's entry from the daily Pokémon file.

The website blocks scripts, so the public price guide download (about 16 MB, refreshed
once a day) is the only clean route. Only the requested entry is kept; the rest is dropped.
"""

import json
from dataclasses import dataclass
from typing import Any

import httpx
from pydantic import BaseModel, Field, ValidationError

from src.shared.errors import PayloadValidationError
from src.shared.http_retry import RetryPolicy, send_with_retry
from src.shared.models.card import CardWatch, PriceGuideEntry

CARDMARKET_POKEMON_PRICE_GUIDE_URL = (
    "https://downloads.s3.cardmarket.com/productCatalog/priceGuide/price_guide_6.json"
)
OPERATION = "Cardmarket price guide download"

CARDMARKET_WATCH_PRODUCT_ID = 871525
CARDMARKET_WATCH_NAME = "Lotad (WCD05 DX 63)"
CARDMARKET_WATCH_URL = (
    "https://www.cardmarket.com/en/Pokemon/Products/Singles/WCD-2005/Lotad-WCD05DX-63"
)
LOTAD_WATCH = CardWatch(
    product_id=CARDMARKET_WATCH_PRODUCT_ID,
    name=CARDMARKET_WATCH_NAME,
    link=CARDMARKET_WATCH_URL,
)


@dataclass(frozen=True)
class CardmarketClientSettings:
    price_guide_url: str = CARDMARKET_POKEMON_PRICE_GUIDE_URL
    retry_policy: RetryPolicy = RetryPolicy()


class CardmarketClient:
    def __init__(self, http_client: httpx.Client, settings: CardmarketClientSettings) -> None:
        self._http_client = http_client
        self._settings = settings

    def get_price_guide_entry(self, product_id: int) -> PriceGuideEntry | None:
        """The product's entry, or None when the file does not list the product."""
        response = send_with_retry(
            lambda: self._http_client.get(self._settings.price_guide_url),
            OPERATION,
            self._settings.retry_policy,
        )
        raw_entry = _find_raw_entry(_read_price_guides(response.content), product_id)
        if raw_entry is None:
            return None
        try:
            entry = _PriceGuideItem.model_validate(raw_entry)
        except ValidationError as error:
            raise PayloadValidationError(OPERATION, str(error)) from error
        return PriceGuideEntry(product_id=entry.product_id, lowest_price_eur=entry.low)


class _PriceGuideItem(BaseModel):
    product_id: int = Field(alias="idProduct")
    low: float | None = None


def _read_price_guides(content: bytes) -> list[Any]:
    try:
        price_guides = json.loads(content).get("priceGuides")
    except (ValueError, AttributeError) as error:
        raise PayloadValidationError(OPERATION, "the response is not a JSON object") from error
    if not isinstance(price_guides, list):
        raise PayloadValidationError(OPERATION, "the response has no priceGuides list")
    return price_guides


def _find_raw_entry(price_guides: list[Any], product_id: int) -> dict[str, Any] | None:
    return next(
        (
            item
            for item in price_guides
            if isinstance(item, dict) and item.get("idProduct") == product_id
        ),
        None,
    )
